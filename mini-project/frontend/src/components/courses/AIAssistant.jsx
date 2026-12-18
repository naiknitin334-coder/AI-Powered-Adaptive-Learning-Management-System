import { useState, useEffect } from 'react';
import courseApi from '../../api/courseApi';
import Button from '../common/Button';

const SUGGESTED_PROMPTS = [
  { label: 'Explain in simple English', action: 'explain_simple' },
  { label: 'Give me a real-world example', action: 'real_world_example' },
  { label: 'Summarize this lesson', action: 'summarize' },
  { label: 'Explain step by step', action: 'step_by_step' },
  { label: 'Important concepts?', action: 'important_concepts' },
];

export default function AIAssistant({
  lesson,
  onGenerateTenMcqs,
  onTakeModuleQuiz,
  generatingQuiz = false,
  generatingModuleQuiz = false,
}) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setMessages([
      {
        role: 'assistant',
        text: `Hi! I'm your AI Learning Assistant for "${lesson?.title || 'this lesson'}". Ask any question or pick a quick prompt below.`,
      },
    ]);
  }, [lesson?.id, lesson?.title]);

  const sendPrompt = async ({ action = 'custom', label, customText }) => {
    if (!lesson?.id || loading) return;
    const displayPrompt = label || customText;
    if (!displayPrompt?.trim()) return;

    setMessages((prev) => [...prev, { role: 'user', text: displayPrompt }]);
    if (action === 'custom') setInput('');
    setLoading(true);

    try {
      const res = await courseApi.askLessonAssistant(lesson.id, {
        action,
        message: action === 'custom' ? displayPrompt : '',
      });
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          text: res.data.reply,
          usedFallback: res.data.used_fallback,
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          isError: true,
          text: err.response?.data?.detail || 'Could not reach the AI assistant. Please try again.',
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!input.trim()) return;
    sendPrompt({ action: 'custom', customText: input.trim() });
  };

  return (
    <div className="bg-white rounded-2xl border border-gray-200 shadow-2xs flex flex-col h-full max-h-[780px]">
      <div className="px-4 py-3.5 border-b border-gray-200 bg-gradient-to-r from-indigo-600 to-blue-600 rounded-t-2xl text-white space-y-2.5">
        <div className="flex items-center justify-between gap-2">
          <h3 className="text-sm font-bold">AI Lesson Tutor</h3>
          <span className="text-[11px] bg-white/20 px-2 py-0.5 rounded-full">Lesson Context</span>
        </div>
        <p className="text-xs text-indigo-100 truncate">{lesson?.title}</p>
        {onTakeModuleQuiz && (
          <button
            type="button"
            disabled={generatingModuleQuiz || generatingQuiz || !lesson?.module_id}
            onClick={onTakeModuleQuiz}
            className="w-full py-2 px-3 rounded-xl bg-white text-indigo-700 hover:bg-indigo-50 text-xs font-bold shadow-xs transition-colors cursor-pointer disabled:opacity-60"
          >
            {generatingModuleQuiz ? 'Preparing Module Quiz...' : 'Take Module Quiz →'}
          </button>
        )}
      </div>

      {/* Suggested Prompts */}
      <div className="p-3 border-b border-gray-100 bg-gray-50 flex flex-wrap gap-1.5">
        {SUGGESTED_PROMPTS.map((item) => (
          <button
            key={item.action}
            type="button"
            disabled={loading}
            onClick={() => sendPrompt({ action: item.action, label: item.label })}
            className="text-xs px-2.5 py-1 rounded-full bg-white border border-gray-200 text-gray-700 hover:border-indigo-400 hover:text-indigo-700 transition-colors disabled:opacity-50"
          >
            {item.label}
          </button>
        ))}
        <button
          type="button"
          disabled={generatingQuiz || loading}
          onClick={onGenerateTenMcqs}
          className="text-xs px-2.5 py-1 rounded-full bg-indigo-50 border border-indigo-200 text-indigo-700 font-medium hover:bg-indigo-100 transition-colors disabled:opacity-50"
        >
          {generatingQuiz ? 'Generating 10 MCQs...' : 'Generate 10 MCQs'}
        </button>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-3 min-h-60">
        {messages.map((msg, idx) => (
          <div
            key={idx}
            className={`rounded-xl p-3 text-xs sm:text-sm whitespace-pre-wrap leading-relaxed ${
              msg.role === 'user'
                ? 'bg-indigo-600 text-white ml-6'
                : msg.isError
                ? 'bg-red-50 border border-red-200 text-red-800 mr-4'
                : 'bg-gray-100 text-gray-800 mr-4'
            }`}
          >
            {msg.text}
            {msg.usedFallback && (
              <span className="block mt-2 text-[11px] text-amber-700">
                (Offline fallback mode — set GEMINI_API_KEY for live Gemini tutoring)
              </span>
            )}
          </div>
        ))}
        {loading && (
          <div className="bg-gray-100 text-gray-500 rounded-xl p-3 text-xs mr-8 animate-pulse">
            Thinking about this lesson...
          </div>
        )}
      </div>

      {/* Input */}
      <form onSubmit={handleSubmit} className="p-3 border-t border-gray-200 flex gap-2">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about this lesson..."
          maxLength={1000}
          className="flex-1 text-sm border border-gray-200 rounded-xl px-3 py-2 focus:outline-none focus:ring-2 focus:ring-indigo-500"
        />
        <Button type="submit" size="sm" loading={loading} disabled={!input.trim()}>
          Ask
        </Button>
      </form>
    </div>
  );
}
