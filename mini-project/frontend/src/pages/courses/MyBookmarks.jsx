import { useState, useEffect, useCallback } from 'react';
import { Link } from 'react-router-dom';
import courseApi from '../../api/courseApi';
import CoursesSubNav from '../../components/courses/CoursesSubNav';
import CourseCard from '../../components/courses/CourseCard';
import Badge from '../../components/common/Badge';
import Button from '../../components/common/Button';
import Card from '../../components/common/Card';
import Alert from '../../components/common/Alert';
import EmptyState from '../../components/common/EmptyState';
import Toast from '../../components/common/Toast';
import { PageSkeleton } from '../../components/common/Skeleton';

export default function MyBookmarks() {
  const [courseBookmarks, setCourseBookmarks] = useState([]);
  const [lessonBookmarks, setLessonBookmarks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [enrollingId, setEnrollingId] = useState(null);
  const [removingCourseId, setRemovingCourseId] = useState(null);
  const [removingLessonId, setRemovingLessonId] = useState(null);
  const [error, setError] = useState('');
  const [toast, setToast] = useState(null);

  const fetchBookmarks = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [coursesRes, lessonsRes] = await Promise.all([
        courseApi.getCourseBookmarks(),
        courseApi.getMyBookmarks(),
      ]);
      setCourseBookmarks(coursesRes.data || []);
      setLessonBookmarks(lessonsRes.data || []);
    } catch {
      setError('Failed to load your bookmarks.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchBookmarks();
  }, [fetchBookmarks]);

  const handleEnrollCourse = async (course) => {
    setEnrollingId(course.id);
    try {
      await courseApi.enrollCourse(course.id);
      setCourseBookmarks((prev) =>
        prev.map((c) => (c.id === course.id ? { ...c, is_enrolled: true, completion_percentage: 0 } : c))
      );
      setToast({ variant: 'success', message: `Enrolled in "${course.title}"!` });
    } catch (err) {
      setToast({
        variant: 'error',
        message: err.response?.data?.detail || 'Enrollment failed.',
      });
    } finally {
      setEnrollingId(null);
    }
  };

  const handleRemoveCourseBookmark = async (course) => {
    setRemovingCourseId(course.id);
    try {
      await courseApi.toggleCourseBookmark(course.id);
      setCourseBookmarks((prev) => prev.filter((c) => c.id !== course.id));
      setToast({ variant: 'info', message: `Removed "${course.title}" from bookmarks.` });
    } catch {
      setToast({ variant: 'error', message: 'Failed to remove course bookmark.' });
    } finally {
      setRemovingCourseId(null);
    }
  };

  const handleRemoveLessonBookmark = async (item) => {
    setRemovingLessonId(item.lesson_id);
    try {
      await courseApi.toggleBookmark(item.lesson_id);
      setLessonBookmarks((prev) => prev.filter((b) => b.lesson_id !== item.lesson_id));
      setToast({ variant: 'info', message: `Removed bookmark for "${item.lesson_title}".` });
    } catch {
      setToast({ variant: 'error', message: 'Failed to remove lesson bookmark.' });
    } finally {
      setRemovingLessonId(null);
    }
  };

  return (
    <div className="space-y-6">
      <CoursesSubNav />

      <div>
        <h1 className="text-2xl font-bold text-slate-900">Bookmarks</h1>
        <p className="text-sm text-slate-500 mt-1">
          Quickly enroll in saved courses or revisit bookmarked lessons.
        </p>
      </div>

      {error && <Alert variant="error" message={error} onClose={() => setError('')} />}

      {loading ? (
        <PageSkeleton rows={3} />
      ) : courseBookmarks.length === 0 && lessonBookmarks.length === 0 ? (
        <Card>
          <EmptyState
            title="No bookmarks yet"
            description="Tap the bookmark icon on any course card or bookmark a lesson inside the player to save it here."
            actionLabel="Explore Courses"
            onAction={() => (window.location.href = '/courses')}
          />
        </Card>
      ) : (
        <div className="space-y-8">
          {/* Bookmarked Courses */}
          <section className="space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-bold text-slate-900">
                Bookmarked Courses ({courseBookmarks.length})
              </h2>
            </div>

            {courseBookmarks.length === 0 ? (
              <Card>
                <p className="text-sm text-slate-500">
                  No bookmarked courses yet. Click the bookmark icon on any course card in Explore Courses.
                </p>
              </Card>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {courseBookmarks.map((course) => (
                  <CourseCard
                    key={course.id}
                    course={course}
                    enrolling={enrollingId === course.id}
                    bookmarking={removingCourseId === course.id}
                    onEnroll={handleEnrollCourse}
                    onToggleBookmark={handleRemoveCourseBookmark}
                  />
                ))}
              </div>
            )}
          </section>

          {/* Bookmarked Lessons */}
          {lessonBookmarks.length > 0 && (
            <section className="space-y-4">
              <h2 className="text-lg font-bold text-slate-900">
                Bookmarked Lessons ({lessonBookmarks.length})
              </h2>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {lessonBookmarks.map((item) => (
                  <Card key={item.id}>
                    <div className="flex flex-col justify-between gap-4 h-full">
                      <div className="space-y-1.5">
                        <div className="flex items-center justify-between gap-2 flex-wrap">
                          <span className="text-xs font-semibold text-indigo-600">
                            {item.course_title} · {item.module_title}
                          </span>
                          <Badge status={item.is_completed ? 'completed' : 'in_progress'}>
                            {item.is_completed ? 'Completed' : `${item.duration}m`}
                          </Badge>
                        </div>
                        <h3 className="text-base font-bold text-slate-900">{item.lesson_title}</h3>
                        {item.lesson_description && (
                          <p className="text-sm text-slate-600 line-clamp-2">{item.lesson_description}</p>
                        )}
                      </div>

                      <div className="flex items-center justify-between gap-2 pt-3 border-t border-slate-100">
                        <Link to={`/courses/${item.course_id}/learn?lesson=${item.lesson_id}`}>
                          <Button size="sm" className="rounded-xl">Open Lesson &rarr;</Button>
                        </Link>
                        <Button
                          variant="secondary"
                          size="sm"
                          loading={removingLessonId === item.lesson_id}
                          onClick={() => handleRemoveLessonBookmark(item)}
                          className="rounded-xl"
                        >
                          Remove
                        </Button>
                      </div>
                    </div>
                  </Card>
                ))}
              </div>
            </section>
          )}
        </div>
      )}

      <Toast toast={toast} onClose={() => setToast(null)} />
    </div>
  );
}
