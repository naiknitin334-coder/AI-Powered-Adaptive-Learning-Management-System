import { useState, useEffect, useCallback } from 'react';
import { Link } from 'react-router-dom';
import courseApi from '../../api/courseApi';
import CoursesSubNav from '../../components/courses/CoursesSubNav';
import CourseProgress from '../../components/courses/CourseProgress';
import GenerateCourseModal from '../../components/courses/GenerateCourseModal';
import Badge from '../../components/common/Badge';
import Button from '../../components/common/Button';
import Alert from '../../components/common/Alert';
import EmptyState from '../../components/common/EmptyState';
import Toast from '../../components/common/Toast';
import { PageSkeleton } from '../../components/common/Skeleton';

const STATUS_TABS = [
  { value: 'all', label: 'All Courses' },
  { value: 'in_progress', label: 'In Progress' },
  { value: 'completed', label: 'Completed' },
];

export default function MyCourses() {
  const [courses, setCourses] = useState([]);
  const [statusFilter, setStatusFilter] = useState('all');
  const [loading, setLoading] = useState(true);
  const [showGenerateModal, setShowGenerateModal] = useState(false);
  const [error, setError] = useState('');
  const [toast, setToast] = useState(null);

  const fetchMyCourses = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const res = await courseApi.getMyCourses({
        status: statusFilter !== 'all' ? statusFilter : undefined,
      });
      setCourses(res.data || []);
    } catch {
      setError('Failed to load your enrolled courses.');
    } finally {
      setLoading(false);
    }
  }, [statusFilter]);

  useEffect(() => {
    fetchMyCourses();
  }, [fetchMyCourses]);

  const handleCourseGenerated = (newCourse) => {
    setToast({
      variant: 'success',
      message: `Generated "${newCourse.title}" and added to My Courses!`,
    });
    fetchMyCourses();
  };

  return (
    <div className="space-y-6">
      <CoursesSubNav onOpenGenerateModal={() => setShowGenerateModal(true)} />

      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">My Courses</h1>
          <p className="text-sm text-slate-500 mt-1">
            Resume your enrolled courses from the exact lesson where you left off.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link to="/courses/external">
            <Button variant="outline" size="sm">
              External Platform Tracker
            </Button>
          </Link>
          <Link to="/courses">
            <Button size="sm">Explore More Courses</Button>
          </Link>
        </div>
      </div>

      {/* Filter Tabs */}
      <div className="flex flex-wrap gap-2">
        {STATUS_TABS.map((tab) => (
          <button
            key={tab.value}
            type="button"
            onClick={() => setStatusFilter(tab.value)}
            className={`px-4 py-2 rounded-xl text-sm font-medium transition-colors cursor-pointer ${
              statusFilter === tab.value
                ? 'bg-indigo-600 text-white shadow-2xs'
                : 'bg-white border border-slate-200 text-slate-700 hover:bg-slate-50'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {error && <Alert variant="error" message={error} onClose={() => setError('')} />}

      {loading ? (
        <PageSkeleton rows={3} />
      ) : courses.length === 0 ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-8">
          <EmptyState
            title={
              statusFilter === 'all'
                ? 'You have not enrolled in any courses yet'
                : `No ${statusFilter.replace('_', ' ')} courses`
            }
            description="Browse our curated interactive courses or generate a custom AI course to start learning."
            actionLabel="Explore Courses"
            onAction={() => (window.location.href = '/courses')}
          />
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {courses.map((item) => {
            const learnPath = item.resume_lesson_id
              ? `/courses/${item.course_id}/learn?lesson=${item.resume_lesson_id}`
              : `/courses/${item.course_id}/learn`;

            return (
              <div
                key={item.enrollment_id}
                className="bg-white rounded-2xl border border-slate-200 overflow-hidden shadow-2xs hover:shadow-md transition-all flex flex-col"
              >
                <div className="relative h-40 bg-gradient-to-br from-indigo-600 to-blue-500">
                  {item.thumbnail_display ? (
                    <img
                      src={item.thumbnail_display}
                      alt={item.title}
                      className="w-full h-full object-cover"
                    />
                  ) : (
                    <div className="w-full h-full flex items-center justify-center text-white font-semibold px-4 text-center">
                      {item.category}
                    </div>
                  )}
                  <div className="absolute top-3 right-3">
                    <Badge status={item.status === 'completed' ? 'completed' : 'in_progress'}>
                      {item.status === 'completed'
                        ? 'Completed'
                        : item.status === 'in_progress'
                        ? 'In Progress'
                        : 'Enrolled'}
                    </Badge>
                  </div>
                </div>

                <div className="p-5 flex-1 flex flex-col justify-between gap-4">
                  <div className="space-y-2">
                    <div className="flex items-center justify-between text-xs text-slate-500">
                      <span className="font-medium text-indigo-600">{item.category}</span>
                      <span>Enrolled {new Date(item.enrolled_at).toLocaleDateString()}</span>
                    </div>
                    <Link to={`/courses/${item.course_id}`}>
                      <h3 className="text-base font-bold text-slate-900 hover:text-indigo-600">
                        {item.title}
                      </h3>
                    </Link>

                    <CourseProgress
                      completedLessons={item.completed_lessons}
                      totalLessons={item.total_lessons}
                      percentage={item.completion_percentage}
                      compact
                    />

                    {item.last_accessed_lesson ? (
                      <p className="text-xs text-slate-500 truncate">
                        Last visited: <span className="font-medium text-slate-700">{item.last_accessed_lesson.title}</span>
                      </p>
                    ) : (
                      <p className="text-xs text-slate-400">Ready to start Lesson 1</p>
                    )}
                  </div>

                  <div className="flex items-center gap-2 pt-2 border-t border-slate-100">
                    <Link to={learnPath} className="flex-1">
                      <Button size="sm" className="w-full rounded-xl font-semibold">
                        {item.status === 'completed' ? 'Review Course' : 'Continue Learning →'}
                      </Button>
                    </Link>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      <GenerateCourseModal
        isOpen={showGenerateModal}
        onClose={() => setShowGenerateModal(false)}
        onCourseGenerated={handleCourseGenerated}
      />

      <Toast toast={toast} onClose={() => setToast(null)} />
    </div>
  );
}
