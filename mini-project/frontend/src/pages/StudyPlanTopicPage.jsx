import { useState, useEffect, useCallback, useMemo } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import ReactMarkdown from 'react-markdown';
import client from '../api/client';
import Button from '../components/common/Button';
import Alert from '../components/common/Alert';
import LoadingSpinner from '../components/common/LoadingSpinner';
import Toast from '../components/common/Toast';

const MARKDOWN_COMPONENTS = {
  h1: ({ children }) => (
    <h2 className="font-display text-2xl font-bold text-slate-900 pt-2 pb-1">{children}</h2>
  ),
  h2: ({ children }) => (
    <h3 className="font-display text-xl font-bold text-slate-900 pt-3 pb-1 border-b border-slate-100">
      {children}
    </h3>
  ),
  h3: ({ children }) => (
    <h4 className="font-display text-lg font-bold text-indigo-950 pt-3">{children}</h4>
  ),
  h4: ({ children }) => (
    <h5 className="text-base font-bold text-slate-900 pt-2">{children}</h5>
  ),
  p: ({ children }) => (
    <p className="text-[15px] text-slate-700 leading-relaxed">{children}</p>
  ),
  ul: ({ children }) => (
    <ul className="list-disc pl-5 space-y-1.5 text-[15px] text-slate-700 leading-relaxed">
      {children}
    </ul>
  ),
  ol: ({ children }) => (
    <ol className="list-decimal pl-5 space-y-1.5 text-[15px] text-slate-700 leading-relaxed">
      {children}
    </ol>
  ),
  li: ({ children }) => <li className="leading-relaxed">{children}</li>,
  strong: ({ children }) => <strong className="font-semibold text-slate-900">{children}</strong>,
  blockquote: ({ children }) => (
    <blockquote className="border-l-4 border-indigo-400 bg-indigo-50/60 px-4 py-2.5 rounded-r-xl text-sm text-slate-700 italic">
      {children}
    </blockquote>
  ),
  pre: ({ children }) => (
    <pre className="bg-slate-900 text-slate-100 rounded-xl p-4 overflow-x-auto text-xs sm:text-sm font-mono leading-snug my-3">
      {children}
    </pre>
  ),
  code: ({ className, children, ...props }) => {
    const isBlock = Boolean(className) || String(children).includes('\n');
    if (isBlock) {
      return (
        <code className="font-mono text-slate-100" {...props}>
          {children}
        </code>
      );
    }
    return (
      <code className="px-1.5 py-0.5 rounded bg-slate-100 text-indigo-700 font-mono text-[0.85em]" {...props}>
        {children}
      </code>
    );
  },
};

export default function StudyPlanTopicPage() {
  const [searchParams] = useSearchParams();
  const title = (searchParams.get('title') || '').trim();
  const rawTags = searchParams.get('tags') || '';
  const taskId = searchParams.get('taskId');

  const tags = useMemo(
    () =>
      rawTags
        .split(',')
        .map((t) => t.trim())
        .filter(Boolean),
    [rawTags]
  );

  const [explanation, setExplanation] = useState('');
  const [loading, setLoading] = useState(true);
  const [usedFallback, setUsedFallback] = useState(false);
  const [error, setError] = useState('');

  const [taskCompleted, setTaskCompleted] = useState(false);
  const [markingComplete, setMarkingComplete] = useState(false);
  const [toast, setToast] = useState(null);

  const fetchExplanation = useCallback(async () => {
    if (!title) {
      setLoading(false);
      setError('No topic title was provided.');
      return;
    }

    setLoading(true);
    setError('');
    try {
      const res = await client.post('/study-plan/explain/', {
        title,
        tags,
      });
      setExplanation(res.data.explanation || '');
      setUsedFallback(Boolean(res.data.used_fallback));
    } catch (err) {
      console.error('Topic explanation failed:', err.response?.data || err);
      setError(
        err.response?.data?.detail || 'Failed to generate AI explanation for this topic. Please try again.'
      );
    } finally {
      setLoading(false);
    }
  }, [title, tags]);

  useEffect(() => {
    fetchExplanation();
  }, [fetchExplanation]);

  useEffect(() => {
    if (!taskId) return;
    let active = true;
    (async () => {
      try {
        const res = await client.get(`/study-plan/${taskId}/`);
        if (active && res.data?.status === 'completed') {
          setTaskCompleted(true);
        }
      } catch {
        // Ignore if task does not exist or cannot be loaded
      }
    })();
    return () => {
      active = false;
    };
  }, [taskId]);

  const handleMarkComplete = async () => {
    if (!taskId) return;
    const nextStatus = taskCompleted ? 'pending' : 'completed';
    setMarkingComplete(true);
    try {
      await client.patch(`/study-plan/${taskId}/`, { status: nextStatus });
      const nowDone = nextStatus === 'completed';
      setTaskCompleted(nowDone);
      setToast({
        variant: 'success',
        message: nowDone
          ? 'Task marked complete in your Study Plan checklist!'
          : 'Task moved back to pending.',
      });
    } catch (err) {
      console.error('Mark task complete failed:', err.response?.data || err);
      setToast({
        variant: 'error',
        message: 'Could not update task completion status.',
      });
    } finally {
      setMarkingComplete(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Top Header Card */}
      <div className="bg-white rounded-2xl border border-slate-200/80 shadow-xs px-6 py-5 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="space-y-2 min-w-0">
          <Link
            to="/study-plan"
            className="inline-flex items-center gap-1.5 text-sm font-medium text-indigo-600 hover:text-indigo-700"
          >
            ← Back to Study Plan
          </Link>

          <h1 className="font-display text-xl sm:text-2xl font-bold text-slate-900 tracking-tight">
            {title || 'Topic Explanation'}
          </h1>

          {tags.length > 0 && (
            <div className="flex flex-wrap items-center gap-1.5">
              {tags.map((tag) => (
                <span
                  key={tag}
                  className="text-xs font-medium px-2.5 py-0.5 rounded-md bg-slate-100 border border-slate-200 text-slate-600"
                >
                  [{tag}]
                </span>
              ))}
            </div>
          )}
        </div>

        <div className="flex items-center gap-3 shrink-0">
          {taskId && (
            <Button
              onClick={handleMarkComplete}
              loading={markingComplete}
              variant={taskCompleted ? 'secondary' : 'primary'}
              className={`rounded-xl px-4 py-2 font-semibold ${
                taskCompleted
                  ? 'bg-emerald-50 text-emerald-700 border border-emerald-200 hover:bg-emerald-100'
                  : 'bg-indigo-600 hover:bg-indigo-700 text-white'
              }`}
            >
              {taskCompleted ? '✓ Completed' : '✓ Mark Task Complete'}
            </Button>
          )}
        </div>
      </div>

      {/* Main Content Card */}
      <div className="bg-white rounded-2xl border border-slate-200/80 shadow-xs overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between gap-3">
          <div>
            <h2 className="font-display text-base sm:text-lg font-bold text-slate-900">
              AI Topic Explanation &amp; Study Guide
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Structured overview, concepts, worked examples, and ASCII diagrams
            </p>
          </div>
          {!loading && title && (
            <Button
              variant="outline"
              size="sm"
              onClick={fetchExplanation}
              className="rounded-xl bg-white border-slate-300 text-slate-700 hover:bg-slate-50"
            >
              Regenerate
            </Button>
          )}
        </div>

        <div className="p-6 sm:p-8">
          {loading ? (
            <div className="py-12 flex flex-col items-center justify-center text-center space-y-4">
              <LoadingSpinner size="lg" />
              <div className="space-y-1">
                <p className="text-sm font-semibold text-indigo-700">
                  Generating detailed explanation from AI...
                </p>
                <p className="text-xs text-slate-500">
                  Preparing structured notes, examples, and diagrams for {title}
                </p>
              </div>
            </div>
          ) : error ? (
            <div className="space-y-4">
              <Alert variant="error" message={error} />
              <Button size="sm" onClick={fetchExplanation} className="rounded-xl">
                Retry Explanation
              </Button>
            </div>
          ) : (
            <div className="space-y-4 max-w-4xl">
              {usedFallback && (
                <Alert
                  variant="info"
                  message="Shown using local offline study outline because GEMINI_API_KEY is not configured."
                />
              )}
              <div className="space-y-3">
                <ReactMarkdown components={MARKDOWN_COMPONENTS}>{explanation}</ReactMarkdown>
              </div>
            </div>
          )}
        </div>
      </div>

      <Toast toast={toast} onClose={() => setToast(null)} />
    </div>
  );
}
