import { useState, useEffect, useCallback } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import courseApi from '../../api/courseApi';
import CoursesSubNav from '../../components/courses/CoursesSubNav';
import ModuleAccordion from '../../components/courses/ModuleAccordion';
import EnrollmentButton from '../../components/courses/EnrollmentButton';
import Badge from '../../components/common/Badge';
import Button from '../../components/common/Button';
import Card from '../../components/common/Card';
import Alert from '../../components/common/Alert';
import Toast from '../../components/common/Toast';
import { PageSkeleton } from '../../components/common/Skeleton';

export default function CourseDetails() {
  const { id } = useParams();
  const navigate = useNavigate();

  const [course, setCourse] = useState(null);
  const [loading, setLoading] = useState(true);
  const [enrolling, setEnrolling] = useState(false);
  const [generatingCourseQuiz, setGeneratingCourseQuiz] = useState(false);
  const [generatingModuleId, setGeneratingModuleId] = useState(null);
  const [error, setError] = useState('');
  const [toast, setToast] = useState(null);

  const fetchCourse = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const res = await courseApi.getCourseDetails(id);
      setCourse(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Course not found or unavailable.');
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    fetchCourse();
  }, [fetchCourse]);

  const handleEnroll = async () => {
    setEnrolling(true);
    try {
      await courseApi.enrollCourse(id);
      setToast({ variant: 'success', message: 'Successfully enrolled! Welcome to the course.' });
      await fetchCourse();
    } catch (err) {
      setToast({
        variant: 'error',
        message: err.response?.data?.detail || 'Failed to enroll.',
      });
    } finally {
      setEnrolling(false);
    }
  };

  const handleContinue = () => {
    const resumeId = course?.progress?.resume_lesson_id;
    navigate(resumeId ? `/courses/${id}/learn?lesson=${resumeId}` : `/courses/${id}/learn`);
  };

  const handleSelectLesson = (lesson) => {
    navigate(`/courses/${id}/learn?lesson=${lesson.id}`);
  };

  const handleGenerateCourseQuiz = async () => {
    setGeneratingCourseQuiz(true);
    try {
      const res = await courseApi.generateCourseQuiz(id, { question_count: 10, difficulty: 'mixed' });
      navigate(`/quizzes/${res.data.id}/attempt`, {
        state: { usedFallback: res.data.used_fallback, aiNotice: res.data.ai_notice },
      });
    } catch (err) {
      setToast({
        variant: 'error',
        message: err.response?.data?.detail || 'Could not generate course quiz.',
      });
    } finally {
      setGeneratingCourseQuiz(false);
    }
  };

  const handleGenerateModuleQuiz = async (module) => {
    setGeneratingModuleId(module.id);
    try {
      const res = await courseApi.generateModuleQuiz(module.id, { question_count: 5, difficulty: 'mixed' });
      navigate(`/quizzes/${res.data.id}/attempt`, {
        state: { usedFallback: res.data.used_fallback, aiNotice: res.data.ai_notice },
      });
    } catch (err) {
      setToast({
        variant: 'error',
        message: err.response?.data?.detail || 'Could not generate module quiz.',
      });
    } finally {
      setGeneratingModuleId(null);
    }
  };

  if (loading) return <PageSkeleton rows={3} />;

  if (error || !course) {
    return (
      <div className="space-y-4">
        <CoursesSubNav />
        <Alert variant="error" message={error || 'Course unavailable.'} />
        <Link to="/courses">
          <Button variant="secondary">Back to Explore Courses</Button>
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <CoursesSubNav />

      {/* Hero Course Header */}
      <div className="bg-white rounded-2xl border border-gray-200 overflow-hidden shadow-2xs">
        <div className="grid grid-cols-1 lg:grid-cols-3">
          <div className="lg:col-span-2 p-6 sm:p-8 space-y-4">
            <div className="flex items-center gap-2 flex-wrap">
              <Badge status="processing">{course.category}</Badge>
              <Badge status={course.difficulty === 'beginner' ? 'easy' : course.difficulty === 'intermediate' ? 'medium' : 'hard'}>
                {course.difficulty}
              </Badge>
              <span className="text-xs text-gray-500">
                {course.module_count} modules · {course.lesson_count} lessons · {course.estimated_duration}
              </span>
            </div>

            <h1 className="text-2xl sm:text-3xl font-bold text-gray-900">{course.title}</h1>
            <p className="text-gray-600 text-sm sm:text-base leading-relaxed">{course.description}</p>

            {course.is_enrolled && course.progress && (
              <div className="bg-indigo-50/70 border border-indigo-100 rounded-xl p-4 space-y-2">
                <div className="flex items-center justify-between text-xs font-semibold text-indigo-900">
                  <span>Your Course Progress</span>
                  <span>
                    {course.progress.completed_lessons}/{course.progress.total_lessons} lessons ({course.progress.completion_percentage}%)
                  </span>
                </div>
                <div className="w-full bg-indigo-100 rounded-full h-2">
                  <div
                    className="bg-indigo-600 h-2 rounded-full transition-all"
                    style={{ width: `${course.progress.completion_percentage}%` }}
                  />
                </div>
              </div>
            )}

            <div className="flex flex-wrap items-center gap-3 pt-2">
              <EnrollmentButton
                isEnrolled={course.is_enrolled}
                loading={enrolling}
                onEnroll={handleEnroll}
                onContinue={handleContinue}
                size="lg"
              />
              {course.is_enrolled && (
                <Button
                  variant="secondary"
                  size="lg"
                  loading={generatingCourseQuiz}
                  onClick={handleGenerateCourseQuiz}
                >
                  Generate Full Course Quiz
                </Button>
              )}
            </div>
          </div>

          <div className="bg-gray-100 min-h-52 lg:min-h-full">
            {course.thumbnail_display ? (
              <img
                src={course.thumbnail_display}
                alt={course.title}
                className="w-full h-full object-cover"
              />
            ) : (
              <div className="w-full h-full bg-gradient-to-br from-indigo-600 to-blue-600 flex items-center justify-center p-6 text-white font-bold text-xl text-center">
                {course.title}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Objectives & Prerequisites */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <Card title="What You Will Learn">
          {course.learning_objectives?.length ? (
            <ul className="space-y-2 text-sm text-gray-700">
              {course.learning_objectives.map((obj, idx) => (
                <li key={idx} className="flex items-start gap-2.5">
                  <span className="text-emerald-600 font-bold mt-0.5">&#10003;</span>
                  <span>{obj}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-gray-500">Core concepts and practical workflows across all modules.</p>
          )}
        </Card>

        <Card title="Prerequisites">
          {course.prerequisites?.length ? (
            <ul className="space-y-2 text-sm text-gray-700">
              {course.prerequisites.map((pre, idx) => (
                <li key={idx} className="flex items-start gap-2.5">
                  <span className="text-indigo-500 font-bold">&bull;</span>
                  <span>{pre}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-gray-500">No prerequisites required.</p>
          )}
        </Card>
      </div>

      {/* Course Curriculum */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-xl font-bold text-gray-900">Course Curriculum</h2>
          {!course.is_enrolled && (
            <span className="text-xs text-gray-500">Enroll to unlock full lessons &amp; AI tutor</span>
          )}
        </div>
        <div className="space-y-3">
          {(course.curriculum || []).map((mod, idx) => (
            <ModuleAccordion
              key={mod.id}
              module={mod}
              defaultOpen={idx === 0}
              isEnrolled={course.is_enrolled}
              onSelectLesson={handleSelectLesson}
              onGenerateModuleQuiz={course.is_enrolled ? handleGenerateModuleQuiz : null}
              generatingQuizModuleId={generatingModuleId}
            />
          ))}
        </div>
      </div>

      <Toast toast={toast} onClose={() => setToast(null)} />
    </div>
  );
}
