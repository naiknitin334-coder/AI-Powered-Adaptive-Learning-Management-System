import { useState, useEffect, useCallback, useRef } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import client from '../api/client';
import Button from '../components/common/Button';
import Input from '../components/common/Input';
import Alert from '../components/common/Alert';
import Badge from '../components/common/Badge';
import LoadingSpinner from '../components/common/LoadingSpinner';
import Modal from '../components/common/Modal';

function formatBytes(bytes) {
  if (!bytes) return '0 B';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  if (bytes < 1024 * 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  return `${(bytes / (1024 * 1024 * 1024)).toFixed(2)} GB`;
}

function renderInlineMarkdown(text) {
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
  return parts.map((part, idx) => {
    if (part.startsWith('**') && part.endsWith('**') && part.length > 4) {
      return (
        <strong key={idx} className="font-semibold text-slate-900">
          {part.slice(2, -2)}
        </strong>
      );
    }
    if (part.startsWith('`') && part.endsWith('`') && part.length > 2) {
      return (
        <code key={idx} className="px-1.5 py-0.5 rounded bg-slate-100 text-indigo-700 text-[0.85em] font-mono">
          {part.slice(1, -1)}
        </code>
      );
    }
    return part;
  });
}

function FormattedNotes({ content, compact = false }) {
  if (!content) return null;
  const lines = content.split(/\r?\n/);
  const blocks = [];
  let listItems = [];
  let listType = null;
  let inCodeBlock = false;
  let codeLines = [];

  const flushList = () => {
    if (!listItems.length) return;
    if (listType === 'ol') {
      blocks.push(
        <ol key={`ol-${blocks.length}`} className="list-decimal pl-5 space-y-1.5 text-slate-700">
          {listItems.map((item, i) => (
            <li key={i} className={compact ? 'text-sm leading-relaxed' : 'text-[15px] leading-relaxed'}>
              {renderInlineMarkdown(item)}
            </li>
          ))}
        </ol>
      );
    } else {
      blocks.push(
        <ul key={`ul-${blocks.length}`} className="list-disc pl-5 space-y-1.5 text-slate-700">
          {listItems.map((item, i) => (
            <li key={i} className={compact ? 'text-sm leading-relaxed' : 'text-[15px] leading-relaxed'}>
              {renderInlineMarkdown(item)}
            </li>
          ))}
        </ul>
      );
    }
    listItems = [];
    listType = null;
  };

  const flushCode = () => {
    if (!codeLines.length) return;
    blocks.push(
      <pre
        key={`code-${blocks.length}`}
        className="bg-slate-900 text-slate-100 rounded-xl p-4 overflow-x-auto text-xs font-mono leading-snug whitespace-pre"
      >
        {codeLines.join('\n')}
      </pre>
    );
    codeLines = [];
  };

  lines.forEach((rawLine, index) => {
    const trimmed = rawLine.trim();

    if (trimmed.startsWith('```')) {
      flushList();
      if (inCodeBlock) {
        flushCode();
        inCodeBlock = false;
      } else {
        inCodeBlock = true;
      }
      return;
    }

    if (inCodeBlock) {
      codeLines.push(rawLine);
      return;
    }

    const line = trimmed;
    if (!line) {
      flushList();
      return;
    }

    if (line.startsWith('#### ')) {
      flushList();
      blocks.push(
        <h5 key={`h5-${index}`} className="text-sm font-bold text-slate-900 pt-1.5">
          {renderInlineMarkdown(line.slice(5))}
        </h5>
      );
      return;
    }

    if (line.startsWith('### ')) {
      flushList();
      blocks.push(
        <h4 key={`h4-${index}`} className="text-base font-bold text-indigo-950 pt-3 border-t border-slate-100 first:border-t-0 first:pt-0">
          {renderInlineMarkdown(line.slice(4))}
        </h4>
      );
      return;
    }

    if (line.startsWith('## ')) {
      flushList();
      blocks.push(
        <h3 key={`h3-${index}`} className="text-lg font-bold text-slate-900 pt-3 border-b border-slate-100 pb-1.5">
          {renderInlineMarkdown(line.slice(3))}
        </h3>
      );
      return;
    }

    if (line.startsWith('# ')) {
      flushList();
      blocks.push(
        <h2 key={`h2-${index}`} className="text-xl font-bold text-slate-900 pt-2">
          {renderInlineMarkdown(line.slice(2))}
        </h2>
      );
      return;
    }

    if (line.startsWith('- ') || line.startsWith('* ')) {
      if (listType === 'ol') flushList();
      listType = 'ul';
      listItems.push(line.slice(2));
      return;
    }

    const orderedMatch = line.match(/^\d+\.\s+(.*)$/);
    if (orderedMatch) {
      if (listType === 'ul') flushList();
      listType = 'ol';
      listItems.push(orderedMatch[1]);
      return;
    }

    if (line.startsWith('> ')) {
      flushList();
      blocks.push(
        <blockquote
          key={`bq-${index}`}
          className="border-l-4 border-indigo-400 bg-indigo-50/60 px-3.5 py-2 rounded-r-lg text-sm text-slate-700 italic"
        >
          {renderInlineMarkdown(line.slice(2))}
        </blockquote>
      );
      return;
    }

    flushList();
    blocks.push(
      <p key={`p-${index}`} className={`${compact ? 'text-sm' : 'text-[15px]'} text-slate-700 leading-relaxed`}>
        {renderInlineMarkdown(line)}
      </p>
    );
  });

  flushList();
  flushCode();

  return <div className={compact ? 'space-y-2' : 'space-y-3'}>{blocks}</div>;
}

const STARTER_PROMPTS = [
  'Summarize the key concepts in simple bullets',
  'Explain the hardest idea in plain English',
  'Give me a real-world example from this topic',
  'Test me with 3 quick practice questions',
];

export default function MaterialDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();

  const [material, setMaterial] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // Left pane: AI explanation / study notes
  const [explanation, setExplanation] = useState('');
  const [explaining, setExplaining] = useState(false);
  const [explainError, setExplainError] = useState('');
  const [explainFallback, setExplainFallback] = useState(false);
  const [leftTab, setLeftTab] = useState('notes'); // 'notes' | 'raw'

  // Right pane: AI Study Chatbot
  const [messages, setMessages] = useState([]);
  const [chatInput, setChatInput] = useState('');
  const [chatLoading, setChatLoading] = useState(false);
  const [chatError, setChatError] = useState('');
  const chatEndRef = useRef(null);

  // Quiz & Delete modals
  const [showQuizModal, setShowQuizModal] = useState(false);
  const [questionCount, setQuestionCount] = useState(10);
  const [difficulty, setDifficulty] = useState('mixed');
  const [quizTitle, setQuizTitle] = useState('');
  const [generating, setGenerating] = useState(false);
  const [genError, setGenError] = useState('');

  const [showDelete, setShowDelete] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const loadExplanation = useCallback(
    async (forceRefresh = false) => {
      setExplaining(true);
      setExplainError('');
      try {
        const res = await client.post(`/materials/${id}/explain/`, {
          refresh: forceRefresh,
        });
        setExplanation(res.data.explanation || '');
        setExplainFallback(Boolean(res.data.used_fallback));
      } catch (err) {
        setExplainError(
          err.response?.data?.detail || 'Could not generate AI study notes right now. Please retry.'
        );
      } finally {
        setExplaining(false);
      }
    },
    [id]
  );

  const fetchMaterial = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const res = await client.get(`/materials/${id}/`);
      setMaterial(res.data);
      setQuizTitle((prev) => prev || `${res.data.title} Practice Quiz`);
      if (res.data.ai_study_notes) {
        setExplanation(res.data.ai_study_notes);
      }
      return res.data;
    } catch (err) {
      setError(err.response?.data?.detail || 'Could not load study material.');
      return null;
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    let active = true;
    (async () => {
      const loaded = await fetchMaterial();
      if (active && loaded?.processing_status === 'processed' && !loaded.ai_study_notes) {
        await loadExplanation(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [fetchMaterial, loadExplanation]);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, chatLoading]);

  const sendChatMessage = async (textToSend) => {
    const trimmed = (textToSend ?? chatInput).trim();
    if (!trimmed || chatLoading) return;

    const historyPayload = messages.slice(-8).map((m) => ({
      role: m.role,
      content: m.content,
    }));

    const userMsg = { role: 'user', content: trimmed };
    setMessages((prev) => [...prev, userMsg]);
    if (textToSend === undefined) setChatInput('');
    setChatError('');
    setChatLoading(true);

    try {
      const res = await client.post(`/materials/${id}/chat/`, {
        message: trimmed,
        history: historyPayload,
      });
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: res.data.reply,
          usedFallback: Boolean(res.data.used_fallback),
        },
      ]);
    } catch (err) {
      setChatError(err.response?.data?.detail || 'Could not get an answer right now. Please try again.');
    } finally {
      setChatLoading(false);
    }
  };

  const handleChatSubmit = (e) => {
    e.preventDefault();
    sendChatMessage();
  };

  const handleDelete = async () => {
    setDeleting(true);
    try {
      await client.delete(`/materials/${id}/`);
      navigate('/materials');
    } catch {
      setError('Failed to delete material.');
      setShowDelete(false);
    } finally {
      setDeleting(false);
    }
  };

  const handleGenerateQuiz = async (e) => {
    e.preventDefault();
    setGenError('');
    const count = Number(questionCount);
    if (Number.isNaN(count) || count < 5 || count > 20) {
      setGenError('Question count must be between 5 and 20.');
      return;
    }

    setGenerating(true);
    try {
      const res = await client.post(`/materials/${id}/generate-quiz/`, {
        question_count: count,
        difficulty,
        title: quizTitle.trim() || undefined,
      });
      setShowQuizModal(false);
      navigate(`/quizzes/${res.data.id}/attempt`, {
        state: {
          usedFallback: res.data.used_fallback,
          aiNotice: res.data.ai_notice,
        },
      });
    } catch (err) {
      setGenError(
        err.response?.data?.detail || 'Failed to generate quiz from this material. Please try again.'
      );
    } finally {
      setGenerating(false);
    }
  };

  if (loading) return <LoadingSpinner size="lg" />;

  if (error && !material) {
    return (
      <div className="space-y-4">
        <Alert variant="error" message={error} />
        <Link to="/materials">
          <Button variant="secondary">← Back to Materials</Button>
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-5">
      {/* Header Bar */}
      <div className="bg-white rounded-2xl border border-slate-200/80 shadow-sm px-5 py-4 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="space-y-1.5 min-w-0">
          <Link
            to="/materials"
            className="inline-flex items-center gap-1.5 text-sm font-medium text-indigo-600 hover:text-indigo-700"
          >
            ← Back to Materials
          </Link>
          <div className="flex items-center gap-2.5 flex-wrap">
            <h1 className="text-xl sm:text-2xl font-bold text-slate-900 truncate">{material.title}</h1>
            <Badge status={material.processing_status}>
              {material.processing_status === 'processed' ? 'Ready' : undefined}
            </Badge>
          </div>
          <p className="text-xs text-slate-500">
            PDF • {formatBytes(material.file_size)}
            {material.page_count > 0 ? ` • ${material.page_count} page${material.page_count === 1 ? '' : 's'}` : ''}
            {` • Uploaded ${new Date(material.created_at).toLocaleDateString()}`}
          </p>
        </div>

        <div className="flex items-center gap-2.5 shrink-0">
          {material.processing_status === 'processed' && (
            <Button onClick={() => setShowQuizModal(true)} className="rounded-xl">
              Generate Quiz
            </Button>
          )}
          <Button variant="outline" size="sm" onClick={() => setShowDelete(true)} className="rounded-xl text-red-600 border-red-200 hover:bg-red-50">
            Delete
          </Button>
        </div>
      </div>

      {error && <Alert variant="error" message={error} onClose={() => setError('')} />}

      {material.processing_status !== 'processed' ? (
        <div className="bg-white rounded-2xl border border-slate-200/80 shadow-sm p-6 space-y-4">
          <Alert
            variant="error"
            message={
              material.error_message ||
              'Text extraction did not succeed for this PDF. Only text-based PDFs can generate study notes or AI chat.'
            }
          />
          <Link to="/materials">
            <Button variant="secondary">Upload Another PDF</Button>
          </Link>
        </div>
      ) : (
        /* Split-screen 60% Left (Study Notes) / 40% Right (AI Study Chatbot) */
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
          {/* Left 60% (7 cols): Detailed AI Explanation / Study Notes */}
          <div className="lg:col-span-7 bg-white rounded-2xl border border-slate-200/80 shadow-sm overflow-hidden">
            <div className="px-5 py-4 border-b border-slate-100 flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-base font-bold text-slate-900">Detailed AI Study Notes</h2>
                <p className="text-xs text-slate-500 mt-0.5">
                  Structured explanation synthesized from your uploaded PDF
                </p>
              </div>

              <div className="flex items-center gap-2">
                <div className="inline-flex rounded-xl bg-slate-100 p-0.5 text-xs font-medium">
                  <button
                    type="button"
                    onClick={() => setLeftTab('notes')}
                    className={`px-3 py-1.5 rounded-lg transition-colors cursor-pointer ${
                      leftTab === 'notes' ? 'bg-white text-indigo-700 shadow-sm font-semibold' : 'text-slate-600 hover:text-slate-900'
                    }`}
                  >
                    AI Notes
                  </button>
                  <button
                    type="button"
                    onClick={() => setLeftTab('raw')}
                    className={`px-3 py-1.5 rounded-lg transition-colors cursor-pointer ${
                      leftTab === 'raw' ? 'bg-white text-indigo-700 shadow-sm font-semibold' : 'text-slate-600 hover:text-slate-900'
                    }`}
                  >
                    Extracted Text
                  </button>
                </div>

                {leftTab === 'notes' && (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => loadExplanation(true)}
                    loading={explaining}
                    className="rounded-xl"
                  >
                    Regenerate
                  </Button>
                )}
              </div>
            </div>

            <div className="p-6 max-h-[680px] overflow-y-auto">
              {leftTab === 'raw' ? (
                <pre className="whitespace-pre-wrap text-xs sm:text-sm text-slate-700 font-sans bg-slate-50 p-4 rounded-xl border border-slate-200 leading-relaxed">
                  {material.text_preview || 'No extracted text preview available.'}
                </pre>
              ) : explaining ? (
                <div className="space-y-4 py-6">
                  <div className="flex items-center gap-3 text-indigo-600">
                    <LoadingSpinner size="sm" />
                    <span className="text-sm font-medium">Generating comprehensive AI study notes from your PDF...</span>
                  </div>
                  <div className="space-y-3 animate-pulse pt-2">
                    <div className="h-5 bg-slate-200 rounded w-1/3" />
                    <div className="h-4 bg-slate-100 rounded w-full" />
                    <div className="h-4 bg-slate-100 rounded w-11/12" />
                    <div className="h-4 bg-slate-100 rounded w-4/5" />
                    <div className="h-5 bg-slate-200 rounded w-2/5 mt-4" />
                    <div className="h-4 bg-slate-100 rounded w-full" />
                    <div className="h-4 bg-slate-100 rounded w-5/6" />
                  </div>
                </div>
              ) : explainError ? (
                <div className="space-y-3">
                  <Alert variant="error" message={explainError} />
                  <Button size="sm" onClick={() => loadExplanation(true)}>
                    Retry Note Generation
                  </Button>
                </div>
              ) : explanation ? (
                <div className="space-y-4">
                  {explainFallback && (
                    <Alert
                      variant="info"
                      message="Notes were generated using local offline extraction because the AI service was temporarily unavailable."
                    />
                  )}
                  <FormattedNotes content={explanation} />
                </div>
              ) : (
                <div className="text-center py-10 space-y-3">
                  <p className="text-sm text-slate-500">Study notes have not been generated yet.</p>
                  <Button size="sm" onClick={() => loadExplanation(false)}>
                    Generate AI Study Notes
                  </Button>
                </div>
              )}
            </div>
          </div>

          {/* Right 40% (5 cols): Interactive AI Study Chatbot */}
          <div className="lg:col-span-5 lg:sticky lg:top-20 bg-white rounded-2xl border border-slate-200/80 shadow-sm flex flex-col h-[600px] lg:h-[752px] overflow-hidden">
            <div className="px-5 py-4 border-b border-slate-100 flex items-center justify-between gap-2 bg-gradient-to-r from-indigo-50/60 to-white">
              <div>
                <h2 className="text-base font-bold text-slate-900">AI Study Chatbot</h2>
                <p className="text-xs text-slate-500 mt-0.5">
                  Chat directly with your study notes &amp; PDF
                </p>
              </div>
              {messages.length > 0 && (
                <button
                  type="button"
                  onClick={() => {
                    setMessages([]);
                    setChatError('');
                  }}
                  className="text-xs font-medium text-slate-500 hover:text-slate-800 px-2.5 py-1 rounded-lg hover:bg-slate-100 cursor-pointer"
                >
                  Clear Chat
                </button>
              )}
            </div>

            {/* Messages Area */}
            <div className="flex-1 overflow-y-auto p-4 space-y-3 bg-slate-50/40">
              {messages.length === 0 ? (
                <div className="h-full flex flex-col justify-center items-center text-center px-3 space-y-4">
                  <div className="w-11 h-11 rounded-2xl bg-indigo-100 text-indigo-600 flex items-center justify-center">
                    <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={1.8}
                        d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z"
                      />
                    </svg>
                  </div>
                  <div className="space-y-1">
                    <p className="text-sm font-semibold text-slate-800">Ask anything about &ldquo;{material.title}&rdquo;</p>
                    <p className="text-xs text-slate-500">
                      Your questions are answered using these generated study notes and PDF content.
                    </p>
                  </div>
                  <div className="w-full space-y-2 pt-1">
                    {STARTER_PROMPTS.map((promptText) => (
                      <button
                        key={promptText}
                        type="button"
                        onClick={() => sendChatMessage(promptText)}
                        disabled={chatLoading}
                        className="w-full text-left text-xs font-medium text-indigo-700 bg-white hover:bg-indigo-50 border border-indigo-100 rounded-xl px-3.5 py-2.5 transition-colors cursor-pointer"
                      >
                        {promptText}
                      </button>
                    ))}
                  </div>
                </div>
              ) : (
                <>
                  {messages.map((msg, idx) => (
                    <div
                      key={idx}
                      className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
                    >
                      <div
                        className={`max-w-[88%] px-3.5 py-2.5 rounded-2xl ${
                          msg.role === 'user'
                            ? 'bg-indigo-600 text-white text-sm rounded-br-sm'
                            : 'bg-white border border-slate-200 text-slate-800 rounded-bl-sm shadow-xs'
                        }`}
                      >
                        {msg.role === 'user' ? (
                          <p className="whitespace-pre-wrap leading-relaxed">{msg.content}</p>
                        ) : (
                          <FormattedNotes content={msg.content} compact />
                        )}
                      </div>
                    </div>
                  ))}
                  {chatLoading && (
                    <div className="flex justify-start">
                      <div className="bg-white border border-slate-200 rounded-2xl rounded-bl-sm px-4 py-2.5 text-xs text-slate-500 flex items-center gap-2">
                        <LoadingSpinner size="sm" />
                        Thinking...
                      </div>
                    </div>
                  )}
                  <div ref={chatEndRef} />
                </>
              )}
            </div>

            {chatError && (
              <div className="px-4 py-2 bg-red-50 border-t border-red-100 text-xs text-red-700 flex items-center justify-between">
                <span>{chatError}</span>
                <button type="button" onClick={() => setChatError('')} className="font-semibold ml-2 cursor-pointer">
                  Dismiss
                </button>
              </div>
            )}

            {/* Chat Input */}
            <form onSubmit={handleChatSubmit} className="p-3.5 border-t border-slate-100 bg-white flex items-center gap-2">
              <input
                type="text"
                value={chatInput}
                onChange={(e) => setChatInput(e.target.value)}
                placeholder="Ask a question about these notes..."
                disabled={chatLoading}
                className="flex-1 rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
              />
              <Button
                type="submit"
                loading={chatLoading}
                disabled={!chatInput.trim()}
                className="rounded-xl px-4 py-2.5"
              >
                Send
              </Button>
            </form>
          </div>
        </div>
      )}

      {/* Generate Quiz Modal */}
      <Modal
        isOpen={showQuizModal}
        onClose={() => !generating && setShowQuizModal(false)}
        title="Generate Practice Quiz"
      >
        <form onSubmit={handleGenerateQuiz} className="space-y-4">
          {genError && <Alert variant="error" message={genError} />}

          <Input
            id="quiz-title"
            label="Quiz Title"
            value={quizTitle}
            onChange={(e) => setQuizTitle(e.target.value)}
            placeholder="Practice Quiz"
          />

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Input
              id="question-count"
              label="Questions (5–20)"
              type="number"
              min={5}
              max={20}
              value={questionCount}
              onChange={(e) => setQuestionCount(e.target.value)}
            />
            <div>
              <label htmlFor="difficulty" className="block text-sm font-medium text-slate-700 mb-1">
                Difficulty
              </label>
              <select
                id="difficulty"
                value={difficulty}
                onChange={(e) => setDifficulty(e.target.value)}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
              >
                <option value="mixed">Mixed (Recommended)</option>
                <option value="easy">Easy</option>
                <option value="medium">Medium</option>
                <option value="hard">Hard</option>
              </select>
            </div>
          </div>

          <div className="flex justify-end gap-3 pt-2">
            <Button
              type="button"
              variant="secondary"
              onClick={() => setShowQuizModal(false)}
              disabled={generating}
            >
              Cancel
            </Button>
            <Button type="submit" loading={generating}>
              {generating ? 'Generating with AI...' : 'Generate & Start Quiz'}
            </Button>
          </div>
        </form>
      </Modal>

      {/* Delete confirmation modal */}
      <Modal isOpen={showDelete} onClose={() => setShowDelete(false)} title="Delete Study Material">
        <p className="text-sm text-slate-600 mb-6">
          Are you sure you want to delete <span className="font-semibold text-slate-900">{material.title}</span>?
        </p>
        <div className="flex justify-end gap-3">
          <Button variant="secondary" onClick={() => setShowDelete(false)} disabled={deleting}>
            Cancel
          </Button>
          <Button variant="danger" onClick={handleDelete} loading={deleting}>
            Delete
          </Button>
        </div>
      </Modal>
    </div>
  );
}
