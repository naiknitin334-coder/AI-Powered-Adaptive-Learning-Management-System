import { useState, useEffect, useCallback } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import client from '../api/client';
import Button from '../components/common/Button';
import Input from '../components/common/Input';
import Alert from '../components/common/Alert';
import Modal from '../components/common/Modal';
import Toast from '../components/common/Toast';
import LoadingSpinner from '../components/common/LoadingSpinner';

function formatRelativeCompletion(isoString) {
  if (!isoString) return 'Completed just now';
  const diffSec = Math.max(0, Math.floor((Date.now() - new Date(isoString).getTime()) / 1000));
  if (diffSec < 60) return 'Completed just now';
  const mins = Math.floor(diffSec / 60);
  if (mins < 60) return `Completed ${mins} min ago`;
  const hrs = Math.floor(mins / 60);
  if (hrs < 24) return `Completed ${hrs} hr${hrs === 1 ? '' : 's'} ago`;
  return `Completed ${new Date(isoString).toLocaleDateString()}`;
}

function CircularProgressRing({ percentage }) {
  const radius = 9;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (Math.min(100, Math.max(0, percentage)) / 100) * circumference;

  return (
    <svg className="w-6 h-6 -rotate-90 shrink-0" viewBox="0 0 24 24" aria-hidden="true">
      <circle cx="12" cy="12" r={radius} stroke="#E2E8F0" strokeWidth="2.5" fill="none" />
      <circle
        cx="12"
        cy="12"
        r={radius}
        stroke="#4F46E5"
        strokeWidth="2.5"
        fill="none"
        strokeDasharray={circumference}
        strokeDashoffset={offset}
        strokeLinecap="round"
      />
    </svg>
  );
}

const MASTERY_STYLES = {
  weak: {
    card: 'bg-amber-50/75 border-amber-200',
    label: 'text-red-600',
    bar: 'bg-red-500',
    track: 'bg-red-100',
    btnText: 'Practice Topic',
    helper: 'Suggested focus for this week',
  },
  improving: {
    card: 'bg-blue-50/70 border-blue-200',
    label: 'text-blue-600',
    bar: 'bg-blue-600',
    track: 'bg-blue-100',
    btnText: 'Practice Topic',
    helper: null,
  },
  mastered: {
    card: 'bg-emerald-50/70 border-emerald-200',
    label: 'text-emerald-700',
    bar: 'bg-emerald-600',
    track: 'bg-emerald-100',
    btnText: 'Review',
    helper: null,
  },
};

export default function StudyPlanPage() {
  const navigate = useNavigate();

  const [allTopics, setAllTopics] = useState([]);
  const [focusPriority, setFocusPriority] = useState(null);
  const [studyStreak, setStudyStreak] = useState(0);
  const [planItems, setPlanItems] = useState([]);

  const [loading, setLoading] = useState(true);
  const [generatingPlan, setGeneratingPlan] = useState(false);
  const [practicingKey, setPracticingKey] = useState(null);
  const [togglingId, setTogglingId] = useState(null);
  const [error, setError] = useState('');
  const [toast, setToast] = useState(null);

  // Add Custom Task modal state
  const [showCustomModal, setShowCustomModal] = useState(false);
  const [customTitle, setCustomTitle] = useState('');
  const [customTopicTag, setCustomTopicTag] = useState('');
  const [customPriority, setCustomPriority] = useState('medium');
  const [customDuration, setCustomDuration] = useState(15);
  const [savingCustom, setSavingCustom] = useState(false);
  const [customError, setCustomError] = useState('');

  const fetchAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [recRes, planRes] = await Promise.all([
        client.get('/recommendations/'),
        client.get('/study-plan/'),
      ]);
      setAllTopics(recRes.data.all_topics || recRes.data.recommendations || []);
      setFocusPriority(recRes.data.focus_priority || null);
      setStudyStreak(recRes.data.study_streak ?? 0);
      setPlanItems(planRes.data || []);
    } catch {
      setError('Failed to load personalized recommendations and study plan.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchAll();
  }, [fetchAll]);

  const handleGeneratePlan = async (allowSample = false) => {
    setGeneratingPlan(true);
    setError('');
    try {
      const res = await client.post('/study-plan/generate/', { sample: allowSample });
      if (res.data.no_quiz_history && !allowSample) {
        setToast({
          variant: 'info',
          message: 'No quiz history found yet — click "Generate Sample Plan" or take your first quiz.',
        });
      } else {
        setPlanItems(res.data.items || []);
        setToast({
          variant: 'success',
          message: allowSample
            ? 'Generated starter weekly study plan!'
            : `Refreshed weekly plan with ${res.data.generated_count} prioritized tasks!`,
        });
      }
      // Also refresh topic recommendations telemetry
      const recRes = await client.get('/recommendations/');
      setAllTopics(recRes.data.all_topics || recRes.data.recommendations || []);
      setFocusPriority(recRes.data.focus_priority || null);
      setStudyStreak(recRes.data.study_streak ?? 0);
    } catch (err) {
      setError(err.response?.data?.detail || 'Could not refresh study plan.');
    } finally {
      setGeneratingPlan(false);
    }
  };

  const toggleItemStatus = async (item) => {
    const nextStatus = item.status === 'completed' ? 'pending' : 'completed';
    setTogglingId(item.id);
    try {
      const res = await client.patch(`/study-plan/${item.id}/`, { status: nextStatus });
      setPlanItems((prev) => prev.map((p) => (p.id === item.id ? res.data : p)));
      if (nextStatus === 'completed') {
        setStudyStreak((s) => Math.max(1, s));
      }
    } catch {
      setError('Failed to update study plan task status.');
    } finally {
      setTogglingId(null);
    }
  };

  const handleDeleteTask = async (itemId) => {
    try {
      await client.delete(`/study-plan/${itemId}/`);
      setPlanItems((prev) => prev.filter((p) => p.id !== itemId));
      setToast({ variant: 'info', message: 'Task removed from checklist.' });
    } catch {
      setError('Could not remove task.');
    }
  };

  const handleCreateCustomTask = async (e) => {
    e.preventDefault();
    setCustomError('');
    if (customTitle.trim().length < 3) {
      setCustomError('Please enter a task title (at least 3 characters).');
      return;
    }

    const parsedTags = customTopicTag
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);

    setSavingCustom(true);
    try {
      const res = await client.post('/study-plan/', {
        title: customTitle.trim(),
        topic: parsedTags[0] || customTitle.trim(),
        tags: parsedTags,
        priority: customPriority,
        estimated_minutes: Number(customDuration),
      });
      setPlanItems((prev) => [res.data, ...prev]);
      setCustomTitle('');
      setCustomTopicTag('');
      setCustomPriority('medium');
      setCustomDuration(15);
      setShowCustomModal(false);
      setToast({ variant: 'success', message: 'Added custom task to your Weekly Action Checklist!' });
    } catch (err) {
      setCustomError(
        err.response?.data?.title?.[0] ||
          err.response?.data?.detail ||
          'Failed to create custom task.'
      );
    } finally {
      setSavingCustom(false);
    }
  };

  const handleOpenTaskExplanation = (item) => {
    const taskTitle = (item.title || item.topic || '').trim();
    const tags = item.tags?.length ? item.tags : item.topic ? [item.topic] : [];
    navigate(
      `/study-plan/topic?title=${encodeURIComponent(taskTitle)}&tags=${encodeURIComponent(tags.join(','))}&taskId=${item.id}`
    );
  };

  const handleStartPractice = async ({ key, topic, materialId, courseId, title = '' }) => {
    const resolvedTopic = (topic || title || '').trim();
    if (!resolvedTopic) {
      setToast({ variant: 'error', message: 'No topic or task title found to generate a quiz.' });
      return;
    }

    setPracticingKey(key);
    try {
      const res = await client.post('/quizzes/generate/', {
        topic: resolvedTopic,
        numQuestions: 5,
        difficulty: 'Medium',
        materialId: materialId || undefined,
        courseId: courseId || undefined,
      });
      const quizId = res.data?.quizId || res.data?.id;
      if (!quizId) {
        throw new Error('Server did not return a quizId.');
      }
      navigate(`/quizzes/${quizId}`, {
        state: { usedFallback: res.data?.used_fallback },
      });
    } catch (err) {
      console.error('Quiz generation failed:', err.response?.data || err);
      setToast({
        variant: 'error',
        message:
          err.response?.data?.detail ||
          err.message ||
          'Could not generate practice quiz. Check browser console for details.',
      });
    } finally {
      setPracticingKey(null);
    }
  };

  if (loading) return <LoadingSpinner size="lg" />;

  const totalCount = planItems.length;
  const completedCount = planItems.filter((i) => i.status === 'completed').length;
  const weeklyPct = totalCount > 0 ? Math.round((completedCount / totalCount) * 100) : 0;

  return (
    <div className="space-y-6">
      {/* Page Header & Action Buttons */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold text-slate-900 tracking-tight">
            Personalized Study Plan
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            Actionable revision and practice suggestions generated from your topic performance.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <Button
            variant="outline"
            onClick={() => setShowCustomModal(true)}
            className="bg-white border-slate-300 text-slate-700 hover:bg-slate-50 rounded-xl px-4 py-2 font-semibold"
          >
            + Add Custom Task
          </Button>
          <Button
            onClick={() => handleGeneratePlan(false)}
            loading={generatingPlan}
            className="bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl px-4 py-2 font-semibold shadow-xs"
          >
            Refresh Plan from Latest Quizzes
          </Button>
        </div>
      </div>

      {/* 3-Column Summary Telemetry Row (Compact Pills) */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-3.5">
        <div className="bg-white rounded-2xl border border-slate-200/80 shadow-xs px-4 py-3 flex items-center gap-3">
          <CircularProgressRing percentage={weeklyPct} />
          <p className="text-sm font-medium text-slate-700">
            Weekly Completion:{' '}
            <span className="font-bold text-slate-900">
              {weeklyPct}% ({completedCount}/{totalCount})
            </span>
          </p>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200/80 shadow-xs px-4 py-3 flex items-center gap-3">
          <span className="w-6 h-6 rounded-full bg-slate-800 text-white flex items-center justify-center text-xs font-bold shrink-0">
            !
          </span>
          <p className="text-sm font-medium text-slate-700 truncate">
            Focus Priority:{' '}
            <span className="font-bold text-slate-900">
              {focusPriority || 'Take a quiz to identify'}
            </span>
          </p>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200/80 shadow-xs px-4 py-3 flex items-center gap-3">
          <span className="w-6 h-6 rounded-full bg-amber-100 text-amber-600 flex items-center justify-center shrink-0">
            <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
              <path
                fillRule="evenodd"
                d="M12.395 2.553a1 1 0 00-1.45-.385c-.345.23-.614.558-.822.88-.214.33-.403.713-.57 1.116-.334.804-.614 1.768-.84 2.734a31.365 31.365 0 00-.613 3.58 2.64 2.64 0 01-.945-1.067c-.328-.68-.398-1.534-.398-2.654A1 1 0 005.05 6.05 6.981 6.981 0 003 11a7 7 0 1011.95-4.95c-.592-.591-.98-.985-1.348-1.467-.363-.476-.724-1.063-1.207-2.03zM12.12 15.12A3 3 0 017 13s.879.5 2.5.5c0-1 .5-4 1.25-4.5.5 1 .786 1.293 1.371 1.879A2.99 2.99 0 0113 13a2.99 2.99 0 01-.879 2.121z"
                clipRule="evenodd"
              />
            </svg>
          </span>
          <p className="text-sm font-medium text-slate-700">
            Study Streak:{' '}
            <span className="font-bold text-slate-900">
              {studyStreak} {studyStreak === 1 ? 'Day' : 'Days'}
            </span>
          </p>
        </div>
      </div>

      {error && <Alert variant="error" message={error} onClose={() => setError('')} />}

      {/* Main 2-Column Split Layout (60% Left / 40% Right) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* LEFT CARD (7 cols ~60%): Weekly Action Checklist */}
        <div className="lg:col-span-7 bg-white rounded-2xl border border-slate-200/80 shadow-xs overflow-hidden">
          <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between">
            <h2 className="font-display text-lg font-bold text-slate-900">
              Weekly Action Checklist ({planItems.length})
            </h2>
            {completedCount > 0 && (
              <span className="text-xs font-medium text-emerald-700 bg-emerald-50 px-2.5 py-1 rounded-full">
                {completedCount} completed
              </span>
            )}
          </div>

          {planItems.length === 0 ? (
            <div className="p-8 text-center space-y-4">
              <div className="w-12 h-12 rounded-2xl bg-indigo-50 text-indigo-600 flex items-center justify-center mx-auto">
                <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={1.8}
                    d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4"
                  />
                </svg>
              </div>
              <div className="max-w-md mx-auto space-y-1">
                <h3 className="text-base font-bold text-slate-900">No weekly study tasks yet</h3>
                <p className="text-sm text-slate-500">
                  Take a quiz to unlock tailored weak-topic tasks, or start right away with a generated starter plan.
                </p>
              </div>
              <div className="flex flex-wrap items-center justify-center gap-3 pt-1">
                <Button
                  size="sm"
                  onClick={() => handleGeneratePlan(true)}
                  loading={generatingPlan}
                  className="rounded-xl"
                >
                  Generate Sample Plan
                </Button>
                <Link to="/quizzes">
                  <Button variant="outline" size="sm" className="rounded-xl">
                    Take First Quiz &rarr;
                  </Button>
                </Link>
              </div>
            </div>
          ) : (
            <div className="divide-y divide-slate-100">
              {planItems.map((item) => {
                const isDone = item.status === 'completed';
                const taskTitle = item.title || item.topic;
                const tags = item.tags?.length ? item.tags : item.topic ? [item.topic] : [];
                const isPersonal = item.task_type === 'personal';
                const isHigh = item.priority === 'high';

                return (
                  <div
                    key={item.id}
                    className={`px-5 sm:px-6 py-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4 transition-colors ${
                      isDone ? 'bg-slate-50/70' : 'hover:bg-slate-50/40'
                    }`}
                  >
                    <div className="flex items-start gap-3.5 min-w-0 flex-1">
                      <input
                        type="checkbox"
                        checked={isDone}
                        disabled={togglingId === item.id}
                        onChange={() => toggleItemStatus(item)}
                        aria-label={`Mark ${taskTitle} as ${isDone ? 'pending' : 'completed'}`}
                        className="mt-1 h-4.5 w-4.5 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500 cursor-pointer shrink-0"
                      />

                      <div className="min-w-0 space-y-1.5">
                        <div className="flex items-center gap-2 flex-wrap">
                          <span
                            className={`text-sm sm:text-[15px] font-semibold ${
                              isDone ? 'line-through text-slate-400' : 'text-slate-900'
                            }`}
                          >
                            {taskTitle}
                          </span>

                          {!isDone && isHigh && (
                            <span className="px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-red-600 text-white">
                              High Priority
                            </span>
                          )}

                          {!isDone && (
                            <span
                              className={`px-2.5 py-0.5 rounded-full text-[11px] font-semibold ${
                                isPersonal
                                  ? 'bg-slate-200 text-slate-700'
                                  : 'bg-indigo-100 text-indigo-700'
                              }`}
                            >
                              {isPersonal ? 'Personal' : 'Revision'}
                            </span>
                          )}
                        </div>

                        {tags.length > 0 && (
                          <div className="flex flex-wrap items-center gap-1.5">
                            {tags.map((tag) => (
                              <span
                                key={tag}
                                className={`text-[11px] font-medium px-2 py-0.5 rounded-md border ${
                                  isDone
                                    ? 'bg-slate-100 border-slate-200 text-slate-400'
                                    : 'bg-slate-100 border-slate-200 text-slate-600'
                                }`}
                              >
                                [{tag}]
                              </span>
                            ))}
                          </div>
                        )}
                      </div>
                    </div>

                    {/* Right actions on task row */}
                    <div className="flex items-center justify-end gap-3 shrink-0 pl-8 sm:pl-0">
                      {isDone ? (
                        <span className="text-xs font-medium text-slate-400">
                          {formatRelativeCompletion(item.completed_at || item.updated_at)}
                        </span>
                      ) : (
                        <>
                          <span className="text-xs font-medium text-slate-500">
                            {item.estimated_minutes || 15} min
                          </span>
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => handleOpenTaskExplanation(item)}
                            className="rounded-xl bg-white border-slate-300 text-slate-800 hover:bg-slate-50 font-semibold"
                          >
                            Start Practice &rarr;
                          </Button>
                        </>
                      )}

                      <button
                        type="button"
                        onClick={() => handleDeleteTask(item.id)}
                        title="Remove task"
                        aria-label={`Remove ${taskTitle}`}
                        className="p-1.5 rounded-lg text-slate-300 hover:text-red-500 hover:bg-red-50 transition-colors cursor-pointer"
                      >
                        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M6 18L18 6M6 6l12 12" />
                        </svg>
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* RIGHT CARD (5 cols ~40%): Topic Recommendations */}
        <div className="lg:col-span-5 bg-white rounded-2xl border border-slate-200/80 shadow-xs overflow-hidden">
          <div className="px-6 py-4 border-b border-slate-100">
            <h2 className="font-display text-lg font-bold text-slate-900">Topic Recommendations</h2>
          </div>

          <div className="p-5 space-y-3.5">
            {allTopics.length === 0 ? (
              <div className="text-center py-8 space-y-3">
                <p className="text-sm text-slate-500">
                  Attempt at least one quiz to unlock color-coded mastery recommendations by topic.
                </p>
                <Link to="/materials" className="inline-block">
                  <Button size="sm" variant="outline" className="rounded-xl">
                    Upload Notes &amp; Take Quiz
                  </Button>
                </Link>
              </div>
            ) : (
              allTopics.map((rec) => {
                const band =
                  rec.mastery_band ||
                  (rec.accuracy < 60 ? 'weak' : rec.accuracy < 85 ? 'improving' : 'mastered');
                const theme = MASTERY_STYLES[band] || MASTERY_STYLES.improving;
                const pct = Math.round(Number(rec.accuracy || 0));
                const isPracticing = practicingKey === `rec-${rec.topic}`;

                return (
                  <div
                    key={rec.topic}
                    className={`rounded-xl border p-4 space-y-2.5 transition-all ${theme.card}`}
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div className="min-w-0">
                        <h3 className="text-base font-bold text-slate-900 truncate">{rec.topic}</h3>
                        <p className={`text-xs font-semibold mt-0.5 ${theme.label}`}>
                          {rec.mastery_label || (band === 'weak' ? 'Weak' : band === 'improving' ? 'Improving' : 'Mastered')} • {pct}%
                        </p>
                      </div>

                      <Button
                        variant="outline"
                        size="sm"
                        loading={isPracticing}
                        onClick={() =>
                          handleStartPractice({
                            key: `rec-${rec.topic}`,
                            topic: rec.topic,
                            materialId: rec.material?.id,
                            courseId: rec.course?.id,
                          })
                        }
                        className="rounded-xl bg-white border-slate-300 text-slate-800 hover:bg-slate-50 font-semibold shrink-0"
                      >
                        {isPracticing ? 'Generating Quiz...' : theme.btnText}
                      </Button>
                    </div>

                    <div className={`w-full h-2 rounded-full overflow-hidden ${theme.track}`}>
                      <div
                        className={`h-full rounded-full transition-all duration-300 ${theme.bar}`}
                        style={{ width: `${Math.min(100, Math.max(4, pct))}%` }}
                      />
                    </div>

                    {theme.helper && (
                      <p className="text-xs font-medium text-slate-700">{theme.helper}</p>
                    )}
                  </div>
                );
              })
            )}
          </div>
        </div>
      </div>

      {/* + Add Custom Task Modal */}
      <Modal
        isOpen={showCustomModal}
        onClose={() => !savingCustom && setShowCustomModal(false)}
        title="Add Custom Study Task"
      >
        <form onSubmit={handleCreateCustomTask} className="space-y-4">
          {customError && <Alert variant="error" message={customError} onClose={() => setCustomError('')} />}

          <Input
            id="custom-task-title"
            label="Task Title"
            placeholder="e.g., Practice quiz on Agile Methodology"
            value={customTitle}
            onChange={(e) => setCustomTitle(e.target.value)}
            disabled={savingCustom}
          />

          <Input
            id="custom-task-tags"
            label="Topic Tag(s) (comma-separated)"
            placeholder="e.g., Agile, Process Models"
            value={customTopicTag}
            onChange={(e) => setCustomTopicTag(e.target.value)}
            disabled={savingCustom}
          />

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label htmlFor="custom-task-priority" className="block text-sm font-medium text-slate-700 mb-1">
                Priority
              </label>
              <select
                id="custom-task-priority"
                value={customPriority}
                onChange={(e) => setCustomPriority(e.target.value)}
                disabled={savingCustom}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
              >
                <option value="high">High Priority</option>
                <option value="medium">Medium Priority</option>
                <option value="low">Low Priority</option>
              </select>
            </div>

            <div>
              <label htmlFor="custom-task-duration" className="block text-sm font-medium text-slate-700 mb-1">
                Estimated Duration
              </label>
              <select
                id="custom-task-duration"
                value={customDuration}
                onChange={(e) => setCustomDuration(Number(e.target.value))}
                disabled={savingCustom}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
              >
                <option value={15}>15 min</option>
                <option value={20}>20 min</option>
                <option value={30}>30 min</option>
                <option value={45}>45 min</option>
                <option value={60}>60 min</option>
              </select>
            </div>
          </div>

          <div className="flex justify-end gap-3 pt-2">
            <Button
              type="button"
              variant="secondary"
              onClick={() => setShowCustomModal(false)}
              disabled={savingCustom}
            >
              Cancel
            </Button>
            <Button type="submit" loading={savingCustom}>
              Add Task
            </Button>
          </div>
        </form>
      </Modal>

      <Toast toast={toast} onClose={() => setToast(null)} />
    </div>
  );
}
