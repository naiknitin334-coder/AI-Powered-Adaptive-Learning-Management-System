import { useState, useEffect, useCallback, useRef } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import client from '../api/client';
import courseApi from '../api/courseApi';
import { useAuth } from '../contexts/AuthContext';
import Button from '../components/common/Button';
import Alert from '../components/common/Alert';
import Modal from '../components/common/Modal';
import Toast from '../components/common/Toast';
import LoadingSpinner from '../components/common/LoadingSpinner';

export default function DashboardPage() {
  const { user } = useAuth();
  const navigate = useNavigate();

  const [overview, setOverview] = useState(null);
  const [recommendations, setRecommendations] = useState([]);
  const [lowSampleTopics, setLowSampleTopics] = useState([]);
  const [materials, setMaterials] = useState([]);
  const [enrolledCourses, setEnrolledCourses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [toast, setToast] = useState(null);

  // Upload PDF modal state
  const [showUploadModal, setShowUploadModal] = useState(false);
  const [selectedFile, setSelectedFile] = useState(null);
  const [materialTitle, setMaterialTitle] = useState('');
  const [uploading, setUploading] = useState(false);
  const fileInputRef = useRef(null);

  // Create New Quiz modal state
  const [showQuizModal, setShowQuizModal] = useState(false);
  const [quizSourceType, setQuizSourceType] = useState('material'); // 'material' | 'course'
  const [quizSourceId, setQuizSourceId] = useState('');
  const [quizCount, setQuizCount] = useState(10);
  const [quizDifficulty, setQuizDifficulty] = useState('mixed');
  const [generatingQuiz, setGeneratingQuiz] = useState(false);

  const fetchDashboard = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [ovRes, recRes, matRes, courseRes] = await Promise.all([
        client.get('/analytics/overview/'),
        client.get('/recommendations/'),
        client.get('/materials/'),
        courseApi.getMyCourses(),
      ]);
      setOverview(ovRes.data);
      setRecommendations(recRes.data.recommendations || []);
      setLowSampleTopics(recRes.data.low_sample_topics || []);
      const mats = (matRes.data || []).filter((m) => m.processing_status === 'processed');
      setMaterials(mats);
      const myCourses = courseRes.data || [];
      setEnrolledCourses(myCourses);

      if (mats.length > 0) {
        setQuizSourceType('material');
        setQuizSourceId(String(mats[0].id));
      } else if (myCourses.length > 0) {
        setQuizSourceType('course');
        setQuizSourceId(String(myCourses[0].course_id));
      }
    } catch {
      setError('Failed to load dashboard summary. Please refresh.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchDashboard();
  }, [fetchDashboard]);

  const handleOpenQuizModal = () => {
    if (materials.length > 0) {
      setQuizSourceType('material');
      setQuizSourceId(String(materials[0].id));
    } else if (enrolledCourses.length > 0) {
      setQuizSourceType('course');
      setQuizSourceId(String(enrolledCourses[0].course_id));
    } else {
      setQuizSourceId('');
    }
    setShowQuizModal(true);
  };

  const handleUploadSubmit = async (e) => {
    e.preventDefault();
    if (!selectedFile) {
      setToast({ variant: 'error', message: 'Please select a PDF file first.' });
      return;
    }

    setUploading(true);
    try {
      const formData = new FormData();
      formData.append('file', selectedFile);
      if (materialTitle.trim()) {
        formData.append('title', materialTitle.trim());
      }
      const res = await client.post('/materials/', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });

      setShowUploadModal(false);
      setSelectedFile(null);
      setMaterialTitle('');
      if (fileInputRef.current) fileInputRef.current.value = '';

      if (res.data.processing_status === 'processed') {
        setToast({
          variant: 'success',
          message: `"${res.data.title}" uploaded & extracted! Ready to generate quizzes.`,
        });
      } else {
        setToast({
          variant: 'error',
          message: res.data.error_message || 'PDF uploaded, but text extraction failed.',
        });
      }
      await fetchDashboard();
    } catch (err) {
      const data = err.response?.data;
      const msg =
        data && typeof data === 'object'
          ? Object.values(data).flat().join(' ')
          : 'Failed to upload PDF.';
      setToast({ variant: 'error', message: msg || 'Failed to upload PDF.' });
    } finally {
      setUploading(false);
    }
  };

  const handleCreateQuizSubmit = async (e) => {
    e.preventDefault();
    if (!quizSourceId) {
      setToast({
        variant: 'error',
        message: 'Upload a PDF material or enroll in a course first to generate a quiz.',
      });
      return;
    }

    setGeneratingQuiz(true);
    try {
      let res;
      if (quizSourceType === 'course') {
        res = await courseApi.generateCourseQuiz(quizSourceId, {
          question_count: Number(quizCount),
          difficulty: quizDifficulty,
        });
      } else {
        res = await client.post(`/materials/${quizSourceId}/generate-quiz/`, {
          question_count: Number(quizCount),
          difficulty: quizDifficulty,
        });
      }
      setShowQuizModal(false);
      navigate(`/quizzes/${res.data.id}/attempt`, {
        state: {
          usedFallback: res.data.used_fallback,
          aiNotice: res.data.ai_notice,
        },
      });
    } catch (err) {
      setToast({
        variant: 'error',
        message: err.response?.data?.detail || 'Could not generate quiz right now.',
      });
    } finally {
      setGeneratingQuiz(false);
    }
  };

  if (loading) return <LoadingSpinner size="lg" />;

  const displayName = user?.first_name || 'Student';
  const nextRecommendation = recommendations[0] || null;
  const recentAttempts = overview?.recent_attempts || [];
  const weakTopics = overview?.topics_needing_attention || [];
  const minSample = overview?.thresholds?.min_sample ?? 3;
  const qualifiedCount = recommendations.length;
  const unlockPercent = Math.min(100, Math.round((qualifiedCount / 3) * 100));

  return (
    <div className="space-y-6 sm:space-y-8">
      {/* 1. Hero Welcome Banner */}
      <section className="relative overflow-hidden rounded-2xl bg-gradient-to-r from-[#4338CA] via-[#3B49DF] to-[#1D63ED] p-6 sm:p-8 lg:px-10 lg:py-9 text-white shadow-lg shadow-indigo-900/15">
        <div className="pointer-events-none absolute -top-24 -right-24 w-80 h-80 rounded-full bg-white/10 blur-3xl" />
        <div className="pointer-events-none absolute -bottom-24 left-1/3 w-72 h-72 rounded-full bg-indigo-400/20 blur-2xl" />
        <div
          className="pointer-events-none absolute inset-0 opacity-[0.07]"
          style={{
            backgroundImage: 'radial-gradient(#ffffff 1px, transparent 1px)',
            backgroundSize: '20px 20px',
          }}
        />

        <div className="relative z-10 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-6">
          <div className="space-y-2 max-w-2xl">
            <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-white/15 backdrop-blur-xs text-xs font-medium text-indigo-100 mb-1">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-300 animate-pulse" />
              AI Study Workspace Ready
            </div>
            <h1 className="font-display text-2xl sm:text-3xl lg:text-[32px] font-bold tracking-tight text-white">
              Welcome back, {displayName}!
            </h1>
            <p className="text-sm sm:text-base text-indigo-100/95 leading-relaxed">
              Turn your study notes into targeted practice quizzes and track your mastery by topic.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3 shrink-0">
            <button
              type="button"
              onClick={handleOpenQuizModal}
              className="inline-flex items-center justify-center gap-2 px-4 sm:px-5 py-2.5 sm:py-3 rounded-xl bg-white text-indigo-700 hover:bg-indigo-50 font-semibold text-sm shadow-sm transition-all cursor-pointer"
            >
              <span>+ Create New Quiz</span>
            </button>

            <button
              type="button"
              onClick={() => setShowUploadModal(true)}
              className="inline-flex items-center justify-center gap-2 px-4 sm:px-5 py-2.5 sm:py-3 rounded-xl bg-white/10 hover:bg-white/20 text-white border border-white/30 backdrop-blur-xs font-semibold text-sm transition-all cursor-pointer"
            >
              <span>Upload PDF Material</span>
            </button>

            <Link
              to="/quizzes"
              className="inline-flex items-center justify-center gap-2 px-4 sm:px-5 py-2.5 sm:py-3 rounded-xl bg-white/10 hover:bg-white/20 text-white border border-white/30 backdrop-blur-xs font-semibold text-sm transition-all"
            >
              <span>Browse Quizzes</span>
            </Link>
          </div>
        </div>
      </section>

      {error && <Alert variant="error" message={error} onClose={() => setError('')} />}

      {/* 2. 5-Column KPI Metrics Row */}
      <section aria-label="Study Statistics" className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4 sm:gap-5">
        {/* Card 1: ENROLLED COURSES */}
        <div className="bg-white rounded-2xl p-5 border border-slate-200/80 shadow-2xs hover:shadow-md transition-all flex flex-col justify-between">
          <div className="flex items-start justify-between gap-2">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
              Enrolled Courses
            </span>
            <div className="w-8 h-8 rounded-lg bg-indigo-50 text-indigo-600 flex items-center justify-center shrink-0">
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 14l9-5-9-5-9 5 9 5zm0 0l6.16-3.422a12.083 12.083 0 01.665 6.479A11.952 11.952 0 0012 20.055a11.952 11.952 0 00-6.824-2.998 12.078 12.078 0 01.665-6.479L12 14z" />
              </svg>
            </div>
          </div>
          <div className="my-3">
            <div className="font-display text-3xl font-bold text-slate-900">
              {overview?.enrolled_courses_count ?? 0}
            </div>
            <div className="w-full h-1.5 bg-slate-100 rounded-full overflow-hidden mt-2.5">
              <div
                className="h-full bg-indigo-600 rounded-full transition-all duration-500"
                style={{ width: `${Math.min(100, overview?.overall_course_progress ?? 0)}%` }}
              />
            </div>
          </div>
          <Link
            to="/courses/my-courses"
            className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:text-indigo-700"
          >
            <span>{overview?.overall_course_progress ?? 0}% overall progress</span>
            <span aria-hidden="true">&rarr;</span>
          </Link>
        </div>

        {/* Card 2: UPLOADED MATERIALS */}
        <div className="bg-white rounded-2xl p-5 border border-slate-200/80 shadow-2xs hover:shadow-md transition-all flex flex-col justify-between">
          <div className="flex items-start justify-between gap-2">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
              Uploaded Materials
            </span>
            <div className="w-8 h-8 rounded-lg bg-blue-50 text-blue-600 flex items-center justify-center shrink-0">
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
            </div>
          </div>
          <div className="my-3">
            <div className="font-display text-3xl font-bold text-slate-900">
              {overview?.total_materials ?? 0}
            </div>
          </div>
          <p className="text-xs font-medium text-slate-500">
            {overview?.processed_materials ?? 0} ready for quizzes
          </p>
        </div>

        {/* Card 3: QUIZZES ATTEMPTED */}
        <div className="bg-white rounded-2xl p-5 border border-slate-200/80 shadow-2xs hover:shadow-md transition-all flex flex-col justify-between">
          <div className="flex items-start justify-between gap-2">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
              Quizzes Attempted
            </span>
            <div className="w-8 h-8 rounded-lg bg-violet-50 text-violet-600 flex items-center justify-center shrink-0">
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            </div>
          </div>
          <div className="my-3">
            <div className="font-display text-3xl font-bold text-slate-900">
              {overview?.total_quizzes_attempted ?? 0}
            </div>
          </div>
          <p className="text-xs font-medium text-slate-500">
            {overview?.total_quizzes_generated ?? 0} total quizzes created
          </p>
        </div>

        {/* Card 4: AVERAGE ACCURACY */}
        <div className="bg-white rounded-2xl p-5 border border-slate-200/80 shadow-2xs hover:shadow-md transition-all flex flex-col justify-between">
          <div className="flex items-start justify-between gap-2">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
              Average Accuracy
            </span>
            <div className="w-8 h-8 rounded-lg bg-indigo-50 text-indigo-600 flex items-center justify-center shrink-0">
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
              </svg>
            </div>
          </div>
          <div className="my-3">
            <div className="font-display text-3xl font-bold text-indigo-600">
              {overview?.average_accuracy ?? 0}%
            </div>
          </div>
          <p className="text-xs font-medium text-slate-500">Across submitted attempts</p>
        </div>

        {/* Card 5: PENDING STUDY TASKS */}
        <div className="bg-white rounded-2xl p-5 border border-slate-200/80 shadow-2xs hover:shadow-md transition-all flex flex-col justify-between sm:col-span-2 lg:col-span-1">
          <div className="flex items-start justify-between gap-2">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
              Pending Study Tasks
            </span>
            <div className="w-8 h-8 rounded-lg bg-amber-50 text-amber-600 flex items-center justify-center shrink-0">
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
              </svg>
            </div>
          </div>
          <div className="my-3">
            <div className="font-display text-3xl font-bold text-slate-900">
              {overview?.pending_study_plan_count ?? 0}
            </div>
          </div>
          <Link
            to="/study-plan"
            className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:text-indigo-700"
          >
            <span>Open study plan</span>
            <span aria-hidden="true">&rarr;</span>
          </Link>
        </div>
      </section>

      {/* 3. Main Content 2-Column Asymmetric Split */}
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left Column (7 cols): Recent Quiz Attempts */}
        <div className="lg:col-span-7 bg-white rounded-2xl border border-slate-200/80 shadow-2xs overflow-hidden flex flex-col min-h-[370px]">
          <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between gap-4">
            <div className="flex items-center gap-2.5">
              <div className="w-8 h-8 rounded-lg bg-slate-100 text-slate-700 flex items-center justify-center">
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              </div>
              <h2 className="font-display text-base sm:text-lg font-bold text-slate-900">
                Recent Quiz Attempts
              </h2>
            </div>

            <span className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium bg-slate-100 text-slate-600">
              {recentAttempts.length} {recentAttempts.length === 1 ? 'Attempt' : 'Attempts'}
            </span>
          </div>

          {recentAttempts.length === 0 ? (
            <div className="flex-1 flex flex-col justify-center p-6 sm:p-8">
              <div className="text-center max-w-sm mx-auto py-6">
                <div className="w-14 h-14 rounded-2xl bg-indigo-50 text-indigo-600 flex items-center justify-center mx-auto mb-4 border border-indigo-100/80">
                  <svg className="w-7 h-7" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.75} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 7h3m-3 4h3m-6-4h.01M9 16h.01" />
                  </svg>
                </div>
                <h3 className="font-display text-base sm:text-lg font-bold text-slate-900 mb-1.5">
                  No quiz attempts yet
                </h3>
                <p className="text-sm text-slate-500 leading-relaxed mb-6">
                  Upload a PDF and generate a quiz to see your recent scores here.
                </p>
                <Button onClick={() => setShowUploadModal(true)}>
                  Upload PDF Material
                </Button>
              </div>
            </div>
          ) : (
            <div className="divide-y divide-slate-100">
              {recentAttempts.map((attempt) => {
                const badgeStyle =
                  attempt.accuracy >= 80
                    ? 'bg-emerald-50 text-emerald-700 border-emerald-200/70'
                    : attempt.accuracy >= 60
                    ? 'bg-indigo-50 text-indigo-700 border-indigo-200/70'
                    : 'bg-amber-50 text-amber-700 border-amber-200/70';

                return (
                  <div
                    key={attempt.id}
                    className="px-6 py-4 flex items-center justify-between gap-4 hover:bg-slate-50/80 transition-colors"
                  >
                    <div className="min-w-0">
                      <p className="text-sm font-semibold text-slate-900 truncate">
                        {attempt.quiz_title}
                      </p>
                      <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500 mt-1">
                        <span className="font-medium text-indigo-600 truncate max-w-[200px]">
                          {attempt.material_title}
                        </span>
                        <span>&bull;</span>
                        <span>
                          {attempt.score}/{attempt.total_marks} correct
                        </span>
                        <span>&bull;</span>
                        <span>
                          {attempt.submitted_at
                            ? new Date(attempt.submitted_at).toLocaleDateString()
                            : ''}
                        </span>
                      </div>
                    </div>

                    <div className="flex items-center gap-3 shrink-0">
                      <span className={`px-2.5 py-1 rounded-lg text-xs font-bold border ${badgeStyle}`}>
                        {attempt.accuracy}%
                      </span>
                      <Link
                        to={`/attempts/${attempt.id}/result`}
                        className="p-2 rounded-lg text-slate-500 hover:text-indigo-600 hover:bg-indigo-50 transition-colors text-xs font-semibold"
                        title="Review Answers"
                      >
                        Review &rarr;
                      </Link>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Right Column (5 cols): Stacked Guidance & Weak Topics */}
        <div className="lg:col-span-5 space-y-6">
          {/* Card A: Recommended Next Action */}
          <div className="bg-white rounded-2xl border border-slate-200/80 shadow-2xs overflow-hidden">
            <div className="px-6 py-4 border-b border-slate-100 flex items-center gap-2.5">
              <div className="w-8 h-8 rounded-lg bg-indigo-50 text-indigo-600 flex items-center justify-center">
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
                </svg>
              </div>
              <h2 className="font-display text-base sm:text-lg font-bold text-slate-900">
                Recommended Next Action
              </h2>
            </div>

            <div className="p-6 space-y-4">
              {nextRecommendation ? (
                <div className="p-4 rounded-xl bg-indigo-50/70 border border-indigo-100 space-y-2.5">
                  <div className="text-xs font-bold uppercase tracking-wider text-indigo-700">
                    Priority Focus · {nextRecommendation.topic}
                  </div>
                  <p className="text-sm font-semibold text-slate-900">
                    {nextRecommendation.recommendation}
                  </p>
                  <p className="text-xs text-slate-600 leading-relaxed">
                    {nextRecommendation.reason}
                  </p>
                  <div className="flex flex-wrap gap-2 pt-1">
                    {nextRecommendation.material && (
                      <Link to={`/materials/${nextRecommendation.material.id}`}>
                        <Button size="sm">Practice from Material</Button>
                      </Link>
                    )}
                    {nextRecommendation.course && (
                      <Link
                        to={
                          nextRecommendation.course.lesson_id
                            ? `/courses/${nextRecommendation.course.id}/learn?lesson=${nextRecommendation.course.lesson_id}`
                            : `/courses/${nextRecommendation.course.id}/learn`
                        }
                      >
                        <Button size="sm">Review Course Lesson</Button>
                      </Link>
                    )}
                    <Link to="/study-plan">
                      <Button variant="outline" size="sm">
                        View Study Plan
                      </Button>
                    </Link>
                  </div>
                </div>
              ) : (
                <>
                  <p className="text-sm text-slate-600 leading-relaxed">
                    Complete quizzes with at least{' '}
                    <span className="font-semibold text-slate-800">{minSample} questions per topic</span>{' '}
                    to unlock personalized next-step recommendations.
                  </p>
                  <div className="bg-slate-50 rounded-xl p-3.5 border border-slate-200/60">
                    <div className="flex items-center justify-between text-xs font-semibold mb-2">
                      <span className="text-slate-600">Recommendation Unlock Progress</span>
                      <span className="text-indigo-600">
                        {qualifiedCount} / 3 topics qualified
                        {lowSampleTopics.length > 0 && ` (${lowSampleTopics.length} gathering)`}
                      </span>
                    </div>
                    <div className="w-full h-2 bg-slate-200/80 rounded-full overflow-hidden">
                      <div
                        className="h-full bg-indigo-600 rounded-full transition-all duration-500"
                        style={{ width: `${unlockPercent}%` }}
                      />
                    </div>
                  </div>
                </>
              )}
            </div>
          </div>

          {/* Card B: Topics Needing Attention */}
          <div className="bg-white rounded-2xl border border-slate-200/80 shadow-2xs overflow-hidden">
            <div className="px-6 py-4 border-b border-slate-100 flex items-center gap-2.5">
              <div className="w-8 h-8 rounded-lg bg-rose-50 text-rose-600 flex items-center justify-center">
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                </svg>
              </div>
              <h2 className="font-display text-base sm:text-lg font-bold text-slate-900">
                Topics Needing Attention
              </h2>
            </div>

            <div className="p-6">
              {weakTopics.length === 0 ? (
                <div className="flex items-start gap-3.5 text-slate-500">
                  <div className="w-9 h-9 rounded-xl bg-slate-100 text-slate-400 flex items-center justify-center shrink-0 mt-0.5">
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
                    </svg>
                  </div>
                  <div>
                    <p className="text-sm font-medium text-slate-700">No weak topics flagged yet</p>
                    <p className="text-xs text-slate-500 mt-1 leading-relaxed">
                      Once you submit practice quizzes, topics below {overview?.thresholds?.practice_below ?? 75}% accuracy will appear here for targeted review.
                    </p>
                  </div>
                </div>
              ) : (
                <div className="space-y-4">
                  {weakTopics.map((t) => {
                    const isWeak = t.classification === 'needs_revision';
                    const practiceTarget = t.materials?.[0]
                      ? `/materials/${t.materials[0].id}`
                      : t.courses?.[0]
                      ? `/courses/${t.courses[0].id}/learn`
                      : '/quizzes';
                    return (
                      <div key={t.topic} className="space-y-1.5">
                        <div className="flex items-center justify-between gap-2 text-xs">
                          <span className="font-semibold text-slate-800">{t.topic}</span>
                          <div className="flex items-center gap-2 shrink-0">
                            <span className={`font-bold ${isWeak ? 'text-rose-600' : 'text-amber-600'}`}>
                              {t.accuracy}%
                            </span>
                            <Link
                              to={practiceTarget}
                              className="text-indigo-600 hover:text-indigo-800 font-semibold"
                            >
                              Practice Topic &rarr;
                            </Link>
                          </div>
                        </div>
                        <div className="w-full h-2 bg-slate-100 rounded-full overflow-hidden">
                          <div
                            className={`h-full rounded-full ${isWeak ? 'bg-rose-500' : 'bg-amber-500'}`}
                            style={{ width: `${Math.min(100, t.accuracy)}%` }}
                          />
                        </div>
                        <p className="text-[11px] text-slate-400">
                          {t.correct_count}/{t.attempted_count} correct · {t.classification_label}
                        </p>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          </div>
        </div>
      </section>

      {/* Modal: Upload PDF Material */}
      <Modal
        isOpen={showUploadModal}
        onClose={() => setShowUploadModal(false)}
        title="Upload Study Material"
      >
        <form onSubmit={handleUploadSubmit} className="space-y-4">
          <p className="text-sm text-slate-500">
            Upload a text-based PDF (up to 1 GB) to extract study notes and generate quizzes.
          </p>

          <label
            htmlFor="dashboard-pdf-input"
            className="block border-2 border-dashed border-indigo-200 hover:border-indigo-400 bg-indigo-50/40 hover:bg-indigo-50/70 rounded-2xl p-6 text-center cursor-pointer transition-all"
          >
            <p className="text-sm font-semibold text-slate-800">
              {selectedFile ? selectedFile.name : 'Click to select a PDF file'}
            </p>
            <p className="text-xs text-slate-500 mt-1">PDF up to 1 GB</p>
            <input
              ref={fileInputRef}
              id="dashboard-pdf-input"
              type="file"
              accept=".pdf,application/pdf"
              className="hidden"
              onChange={(e) => {
                const f = e.target.files?.[0] || null;
                setSelectedFile(f);
                if (f && !materialTitle) {
                  setMaterialTitle(f.name.replace(/\.pdf$/i, ''));
                }
              }}
            />
          </label>

          <div>
            <label htmlFor="dash-mat-title" className="block text-xs font-bold uppercase tracking-wider text-slate-500 mb-1">
              Material Title (optional)
            </label>
            <input
              id="dash-mat-title"
              type="text"
              placeholder="e.g., Operating Systems Notes"
              value={materialTitle}
              onChange={(e) => setMaterialTitle(e.target.value)}
              className="w-full px-3.5 py-2 rounded-xl border border-slate-200 text-sm focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/10 outline-none"
            />
          </div>

          <div className="flex justify-end gap-2.5 pt-2">
            <Button variant="secondary" onClick={() => setShowUploadModal(false)} disabled={uploading}>
              Cancel
            </Button>
            <Button type="submit" loading={uploading} disabled={!selectedFile}>
              Upload &amp; Extract
            </Button>
          </div>
        </form>
      </Modal>

      {/* Modal: Create New Quiz */}
      <Modal
        isOpen={showQuizModal}
        onClose={() => setShowQuizModal(false)}
        title="Create Practice Quiz"
      >
        {materials.length === 0 && enrolledCourses.length === 0 ? (
          <div className="space-y-4">
            <p className="text-sm text-slate-600">
              Upload a processed PDF material or enroll in a course first so AI can generate grounded quiz questions.
            </p>
            <div className="flex justify-end gap-2">
              <Button
                variant="secondary"
                onClick={() => {
                  setShowQuizModal(false);
                  setShowUploadModal(true);
                }}
              >
                Upload PDF
              </Button>
              <Link to="/courses">
                <Button onClick={() => setShowQuizModal(false)}>Explore Courses</Button>
              </Link>
            </div>
          </div>
        ) : (
          <form onSubmit={handleCreateQuizSubmit} className="space-y-4">
            {materials.length > 0 && enrolledCourses.length > 0 && (
              <div className="grid grid-cols-2 gap-2 p-1 bg-slate-100 rounded-xl">
                <button
                  type="button"
                  onClick={() => {
                    setQuizSourceType('material');
                    setQuizSourceId(String(materials[0].id));
                  }}
                  className={`py-1.5 rounded-lg text-xs font-semibold ${
                    quizSourceType === 'material' ? 'bg-white text-indigo-700 shadow-2xs' : 'text-slate-600'
                  }`}
                >
                  From Uploaded PDF
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setQuizSourceType('course');
                    setQuizSourceId(String(enrolledCourses[0].course_id));
                  }}
                  className={`py-1.5 rounded-lg text-xs font-semibold ${
                    quizSourceType === 'course' ? 'bg-white text-indigo-700 shadow-2xs' : 'text-slate-600'
                  }`}
                >
                  From Enrolled Course
                </button>
              </div>
            )}

            <div>
              <label htmlFor="quiz-source-select" className="block text-xs font-bold uppercase tracking-wider text-slate-500 mb-1.5">
                {quizSourceType === 'course' ? 'Select Course' : 'Select Processed PDF'}
              </label>
              <select
                id="quiz-source-select"
                value={quizSourceId}
                onChange={(e) => setQuizSourceId(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-sm bg-white focus:border-indigo-500 outline-none"
              >
                {quizSourceType === 'course'
                  ? enrolledCourses.map((c) => (
                      <option key={c.course_id} value={c.course_id}>
                        {c.title}
                      </option>
                    ))
                  : materials.map((m) => (
                      <option key={m.id} value={m.id}>
                        {m.title}
                      </option>
                    ))}
              </select>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label htmlFor="dash-quiz-count" className="block text-xs font-bold uppercase tracking-wider text-slate-500 mb-1.5">
                  Questions
                </label>
                <select
                  id="dash-quiz-count"
                  value={quizCount}
                  onChange={(e) => setQuizCount(Number(e.target.value))}
                  className="w-full px-3 py-2.5 rounded-xl border border-slate-200 text-sm bg-white outline-none focus:border-indigo-500"
                >
                  <option value={5}>5 Questions</option>
                  <option value={10}>10 Questions</option>
                  <option value={15}>15 Questions</option>
                  <option value={20}>20 Questions</option>
                </select>
              </div>
              <div>
                <label htmlFor="dash-quiz-diff" className="block text-xs font-bold uppercase tracking-wider text-slate-500 mb-1.5">
                  Difficulty
                </label>
                <select
                  id="dash-quiz-diff"
                  value={quizDifficulty}
                  onChange={(e) => setQuizDifficulty(e.target.value)}
                  className="w-full px-3 py-2.5 rounded-xl border border-slate-200 text-sm bg-white outline-none focus:border-indigo-500"
                >
                  <option value="mixed">Mixed (Adaptive)</option>
                  <option value="easy">Easy</option>
                  <option value="medium">Medium</option>
                  <option value="hard">Hard</option>
                </select>
              </div>
            </div>

            <div className="flex justify-end gap-2.5 pt-2">
              <Button variant="secondary" onClick={() => setShowQuizModal(false)} disabled={generatingQuiz}>
                Cancel
              </Button>
              <Button type="submit" loading={generatingQuiz}>
                Generate &amp; Start Quiz
              </Button>
            </div>
          </form>
        )}
      </Modal>

      <Toast toast={toast} onClose={() => setToast(null)} />
    </div>
  );
}
