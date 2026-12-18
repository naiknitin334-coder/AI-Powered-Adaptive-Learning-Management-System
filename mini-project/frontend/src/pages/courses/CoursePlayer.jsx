import { useState, useEffect, useCallback } from 'react';
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import courseApi from '../../api/courseApi';
import ModuleAccordion from '../../components/courses/ModuleAccordion';
import LessonPlayer from '../../components/courses/LessonPlayer';
import CourseProgress from '../../components/courses/CourseProgress';
import AIAssistant from '../../components/courses/AIAssistant';
import Button from '../../components/common/Button';
import Alert from '../../components/common/Alert';
import Toast from '../../components/common/Toast';
import LoadingSpinner from '../../components/common/LoadingSpinner';

export default function CoursePlayer() {
  const { id } = useParams();
  const [searchParams, setSearchParams] = useSearchParams();
  const navigate = useNavigate();

  const [curriculum, setCurriculum] = useState(null);
  const [activeLesson, setActiveLesson] = useState(null);
  const [loadingCourse, setLoadingCourse] = useState(true);
  const [loadingLesson, setLoadingLesson] = useState(false);
  const [completing, setCompleting] = useState(false);
  const [togglingLessonId, setTogglingLessonId] = useState(null);
  const [bookmarking, setBookmarking] = useState(false);
  const [generatingQuiz, setGeneratingQuiz] = useState(false);
  const [generatingModuleQuiz, setGeneratingModuleQuiz] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [mobileTab, setMobileTab] = useState('lesson'); // 'curriculum' | 'lesson' | 'ai'
  const [error, setError] = useState('');
  const [toast, setToast] = useState(null);

  const loadLesson = useCallback(async (lessonId) => {
    if (!lessonId) return;
    setLoadingLesson(true);
    setError('');
    try {
      const res = await courseApi.getLesson(lessonId);
      setActiveLesson(res.data);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          'You do not have permission to view this lesson. Please enroll first.'
      );
    } finally {
      setLoadingLesson(false);
    }
  }, []);

  const loadCurriculumAndInitialLesson = useCallback(async () => {
    setLoadingCourse(true);
    setError('');
    try {
      const res = await courseApi.getCourseCurriculum(id);
      const data = res.data;
      setCurriculum(data);

      if (!data.is_enrolled) {
        setError('Please enroll in this course before entering the learning player.');
        return;
      }

      const requestedLesson = Number(searchParams.get('lesson'));
      const firstLessonId = data.modules?.[0]?.lessons?.[0]?.id;
      const targetLessonId =
        requestedLesson || data.progress?.resume_lesson_id || firstLessonId;

      if (targetLessonId) {
        await loadLesson(targetLessonId);
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Could not load course player.');
    } finally {
      setLoadingCourse(false);
    }
  }, [id, searchParams, loadLesson]);

  useEffect(() => {
    loadCurriculumAndInitialLesson();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  const handleSelectLesson = async (lessonOrId) => {
    const lessonId = typeof lessonOrId === 'object' ? lessonOrId.id : lessonOrId;
    if (!lessonId) return;
    setSearchParams({ lesson: String(lessonId) });
    setMobileTab('lesson');
    await loadLesson(lessonId);
  };

  const refreshCurriculumState = async () => {
    try {
      const res = await courseApi.getCourseCurriculum(id);
      setCurriculum(res.data);
    } catch {
      // ignore background sync errors
    }
  };

  const handleToggleLessonCheck = async (targetLesson, completed) => {
    const lessonId = targetLesson?.id;
    if (!lessonId) return;
    setTogglingLessonId(lessonId);
    if (activeLesson?.id === lessonId) {
      setCompleting(true);
    }
    try {
      const res = await courseApi.completeLesson(lessonId, completed);
      if (activeLesson?.id === lessonId) {
        setActiveLesson((prev) => ({
          ...prev,
          is_completed: res.data.is_completed,
          completed_at: res.data.completed_at,
        }));
      }
      await refreshCurriculumState();
      setToast({
        variant: 'success',
        message: res.data.is_completed
          ? `Lesson completed! (${res.data.course_progress.completion_percentage}% course progress)`
          : 'Lesson marked as incomplete.',
      });
    } catch (err) {
      setToast({
        variant: 'error',
        message: err.response?.data?.detail || 'Failed to update completion status.',
      });
    } finally {
      setTogglingLessonId(null);
      setCompleting(false);
    }
  };

  const handleToggleComplete = async (completed) => {
    if (!activeLesson) return;
    await handleToggleLessonCheck(activeLesson, completed);
  };

  const handleToggleBookmark = async () => {
    if (!activeLesson) return;
    setBookmarking(true);
    try {
      const res = await courseApi.toggleBookmark(activeLesson.id);
      setActiveLesson((prev) => ({ ...prev, is_bookmarked: res.data.bookmarked }));
      await refreshCurriculumState();
      setToast({
        variant: 'info',
        message: res.data.bookmarked ? 'Lesson added to Bookmarks.' : 'Bookmark removed.',
      });
    } catch {
      setToast({ variant: 'error', message: 'Could not update bookmark.' });
    } finally {
      setBookmarking(false);
    }
  };

  const handleGenerateLessonQuiz = async (count = 5, difficulty = 'mixed') => {
    if (!activeLesson) return;
    setGeneratingQuiz(true);
    try {
      const res = await courseApi.generateLessonQuiz(activeLesson.id, {
        question_count: count,
        difficulty,
      });
      navigate(`/quizzes/${res.data.id}/attempt`, {
        state: { usedFallback: res.data.used_fallback },
      });
    } catch (err) {
      setToast({
        variant: 'error',
        message: err.response?.data?.detail || 'Could not generate quiz from this lesson.',
      });
    } finally {
      setGeneratingQuiz(false);
    }
  };

  const handleTakeModuleQuiz = async () => {
    if (!activeLesson?.module_id) return;
    setGeneratingModuleQuiz(true);
    try {
      const res = await courseApi.generateModuleQuiz(activeLesson.module_id, {
        question_count: 5,
        difficulty: 'mixed',
      });
      navigate(`/quizzes/${res.data.id}/attempt`, {
        state: { usedFallback: res.data.used_fallback },
      });
    } catch (err) {
      setToast({
        variant: 'error',
        message: err.response?.data?.detail || 'Could not generate quiz for this module.',
      });
    } finally {
      setGeneratingModuleQuiz(false);
    }
  };

  if (loadingCourse) return <LoadingSpinner size="lg" />;

  if (error && !curriculum?.is_enrolled) {
    return (
      <div className="max-w-xl mx-auto space-y-4 py-8">
        <Alert variant="error" message={error} />
        <Link to={`/courses/${id}`}>
          <Button>Go to Course Details</Button>
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Top Player Bar */}
      <div className="bg-white rounded-2xl border border-slate-200/80 px-5 py-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex items-center gap-3 min-w-0">
          <button
            type="button"
            onClick={() => setSidebarOpen((prev) => !prev)}
            title={sidebarOpen ? 'Collapse Module Sidebar' : 'Expand Module Sidebar'}
            className="hidden lg:inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-slate-200 text-xs font-semibold text-slate-700 hover:bg-slate-50 cursor-pointer shrink-0"
          >
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M4 6h16M4 12h16M4 18h10" />
            </svg>
            {sidebarOpen ? 'Hide Sidebar' : 'Modules'}
          </button>

          <div className="min-w-0">
            <Link to={`/courses/${id}`} className="text-xs font-medium text-indigo-600 hover:underline">
              &larr; Back to Course Overview
            </Link>
            <h2 className="text-base sm:text-lg font-bold text-slate-900 truncate">
              {curriculum?.course_title}
            </h2>
          </div>
        </div>

        {curriculum?.progress && (
          <div className="w-full sm:w-64">
            <CourseProgress
              completedLessons={curriculum.progress.completed_lessons}
              totalLessons={curriculum.progress.total_lessons}
              percentage={curriculum.progress.completion_percentage}
              compact
            />
          </div>
        )}
      </div>

      {/* Mobile Tab Switcher */}
      <div className="grid grid-cols-3 gap-2 lg:hidden">
        {[
          { key: 'curriculum', label: 'Modules' },
          { key: 'lesson', label: 'Lesson' },
          { key: 'ai', label: 'AI Tutor' },
        ].map((tab) => (
          <button
            key={tab.key}
            type="button"
            onClick={() => setMobileTab(tab.key)}
            className={`py-2 px-3 rounded-xl text-xs font-semibold border transition-colors ${
              mobileTab === tab.key
                ? 'bg-indigo-600 text-white border-indigo-600'
                : 'bg-white text-slate-700 border-slate-200'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {error && <Alert variant="error" message={error} onClose={() => setError('')} />}

      {/* 3-Column Split-Screen Workspace */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
        {/* LEFT SIDEBAR: Collapsible Modules & Checkable Lessons */}
        {sidebarOpen && (
          <aside className={`lg:col-span-3 space-y-3 ${mobileTab === 'curriculum' ? 'block' : 'hidden lg:block'}`}>
            {(curriculum?.modules || []).map((mod, idx) => (
              <ModuleAccordion
                key={mod.id}
                module={mod}
                defaultOpen={
                  idx === 0 || (mod.lessons || []).some((l) => l.id === activeLesson?.id)
                }
                isEnrolled
                activeLessonId={activeLesson?.id}
                togglingLessonId={togglingLessonId}
                onSelectLesson={handleSelectLesson}
                onToggleLessonCheck={handleToggleLessonCheck}
              />
            ))}
          </aside>
        )}

        {/* Mobile curriculum fallback when sidebarOpen toggled false on desktop */}
        {!sidebarOpen && mobileTab === 'curriculum' && (
          <aside className="lg:hidden space-y-3">
            {(curriculum?.modules || []).map((mod, idx) => (
              <ModuleAccordion
                key={mod.id}
                module={mod}
                defaultOpen={
                  idx === 0 || (mod.lessons || []).some((l) => l.id === activeLesson?.id)
                }
                isEnrolled
                activeLessonId={activeLesson?.id}
                togglingLessonId={togglingLessonId}
                onSelectLesson={handleSelectLesson}
                onToggleLessonCheck={handleToggleLessonCheck}
              />
            ))}
          </aside>
        )}

        {/* CENTER CONTENT: Lesson Player */}
        <section
          className={`${sidebarOpen ? 'lg:col-span-6' : 'lg:col-span-9'} ${
            mobileTab === 'lesson' ? 'block' : 'hidden lg:block'
          }`}
        >
          {loadingLesson ? (
            <div className="bg-white rounded-2xl border border-slate-200 p-12">
              <LoadingSpinner />
            </div>
          ) : (
            <LessonPlayer
              lesson={activeLesson}
              completing={completing}
              bookmarking={bookmarking}
              generatingQuiz={generatingQuiz}
              onToggleComplete={handleToggleComplete}
              onToggleBookmark={handleToggleBookmark}
              onNavigateLesson={handleSelectLesson}
              onGenerateQuiz={handleGenerateLessonQuiz}
            />
          )}
        </section>

        {/* RIGHT SIDEBAR: AI Lesson Tutor + Take Module Quiz */}
        <aside className={`lg:col-span-3 ${mobileTab === 'ai' ? 'block' : 'hidden lg:block'}`}>
          <AIAssistant
            lesson={activeLesson}
            generatingQuiz={generatingQuiz}
            generatingModuleQuiz={generatingModuleQuiz}
            onGenerateTenMcqs={() => handleGenerateLessonQuiz(10, 'mixed')}
            onTakeModuleQuiz={handleTakeModuleQuiz}
          />
        </aside>
      </div>

      <Toast toast={toast} onClose={() => setToast(null)} />
    </div>
  );
}
