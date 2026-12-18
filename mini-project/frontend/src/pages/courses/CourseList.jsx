import { useState, useEffect, useCallback } from 'react';
import courseApi from '../../api/courseApi';
import CoursesSubNav from '../../components/courses/CoursesSubNav';
import CourseSearch from '../../components/courses/CourseSearch';
import CourseFilters from '../../components/courses/CourseFilters';
import CourseCard from '../../components/courses/CourseCard';
import GenerateCourseModal from '../../components/courses/GenerateCourseModal';
import { CourseCardSkeleton } from '../../components/common/Skeleton';
import Alert from '../../components/common/Alert';
import EmptyState from '../../components/common/EmptyState';
import Button from '../../components/common/Button';
import Toast from '../../components/common/Toast';

export default function CourseList() {
  const [courses, setCourses] = useState([]);
  const [count, setCount] = useState(0);
  const [page, setPage] = useState(1);
  const [hasNext, setHasNext] = useState(false);
  const [hasPrev, setHasPrev] = useState(false);

  const [search, setSearch] = useState('');
  const [difficulty, setDifficulty] = useState('all');
  const [category, setCategory] = useState('All');
  const [sort, setSort] = useState('recent');

  const [loading, setLoading] = useState(true);
  const [enrollingId, setEnrollingId] = useState(null);
  const [bookmarkingId, setBookmarkingId] = useState(null);
  const [showGenerateModal, setShowGenerateModal] = useState(false);
  const [error, setError] = useState('');
  const [toast, setToast] = useState(null);

  const fetchCourses = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const res = await courseApi.getCourses({
        q: search.trim() || undefined,
        difficulty: difficulty !== 'all' ? difficulty : undefined,
        category: category !== 'All' ? category : undefined,
        sort,
        page,
      });
      setCourses(res.data.results || []);
      setCount(res.data.count || 0);
      setHasNext(Boolean(res.data.next));
      setHasPrev(Boolean(res.data.previous));
    } catch {
      setError('Could not load courses. Please try again.');
    } finally {
      setLoading(false);
    }
  }, [search, difficulty, category, sort, page]);

  useEffect(() => {
    const timer = setTimeout(() => {
      fetchCourses();
    }, 200);
    return () => clearTimeout(timer);
  }, [fetchCourses]);

  const handleEnroll = async (course) => {
    setEnrollingId(course.id);
    try {
      await courseApi.enrollCourse(course.id);
      setCourses((prev) =>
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

  const handleToggleBookmark = async (course) => {
    setBookmarkingId(course.id);
    try {
      const res = await courseApi.toggleCourseBookmark(course.id);
      const bookmarked = Boolean(res.data.bookmarked);
      setCourses((prev) =>
        prev.map((c) => (c.id === course.id ? { ...c, is_bookmarked: bookmarked } : c))
      );
      setToast({
        variant: 'info',
        message: bookmarked ? `Saved "${course.title}" to Bookmarks.` : `Removed "${course.title}" from Bookmarks.`,
      });
    } catch {
      setToast({ variant: 'error', message: 'Could not update bookmark.' });
    } finally {
      setBookmarkingId(null);
    }
  };

  const handleCourseGenerated = (newCourse) => {
    setCourses((prev) => [newCourse, ...prev]);
    setCount((prev) => prev + 1);
    setToast({
      variant: 'success',
      message: newCourse.is_enrolled
        ? `Created "${newCourse.title}" and added to My Courses!`
        : `Created "${newCourse.title}" in the catalog!`,
    });
  };

  const resetFilters = () => {
    setSearch('');
    setDifficulty('all');
    setCategory('All');
    setSort('recent');
    setPage(1);
  };

  return (
    <div className="space-y-6">
      <CoursesSubNav onOpenGenerateModal={() => setShowGenerateModal(true)} />

      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold text-slate-900 tracking-tight">Explore Courses</h1>
          <p className="text-sm text-slate-500 mt-1">
            Structured interactive courses with step-by-step lessons, AI tutoring, and adaptive practice quizzes.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-xs font-medium text-slate-500">
            {count} {count === 1 ? 'course' : 'courses'} available
          </span>
        </div>
      </div>

      {/* Search & Filter Bar */}
      <div className="bg-white p-4 sm:p-5 rounded-2xl border border-slate-200/80 shadow-xs space-y-4">
        <CourseSearch
          value={search}
          onChange={(val) => {
            setSearch(val);
            setPage(1);
          }}
        />
        <CourseFilters
          difficulty={difficulty}
          onDifficultyChange={(val) => {
            setDifficulty(val);
            setPage(1);
          }}
          category={category}
          onCategoryChange={(val) => {
            setCategory(val);
            setPage(1);
          }}
          sort={sort}
          onSortChange={(val) => {
            setSort(val);
            setPage(1);
          }}
        />
      </div>

      {error && <Alert variant="error" message={error} onClose={() => setError('')} />}

      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {[1, 2, 3, 4, 5, 6].map((n) => (
            <CourseCardSkeleton key={n} />
          ))}
        </div>
      ) : courses.length === 0 ? (
        <div className="bg-white rounded-2xl border border-slate-200/80 p-8">
          <EmptyState
            title="No courses match your filters"
            description="Try clearing your search or selecting a different category or difficulty level."
            actionLabel="Reset Filters"
            onAction={resetFilters}
          />
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {courses.map((course) => (
              <CourseCard
                key={course.id}
                course={course}
                enrolling={enrollingId === course.id}
                bookmarking={bookmarkingId === course.id}
                onEnroll={handleEnroll}
                onToggleBookmark={handleToggleBookmark}
              />
            ))}
          </div>

          {(hasPrev || hasNext) && (
            <div className="flex items-center justify-center gap-3 pt-2">
              <Button
                variant="secondary"
                size="sm"
                disabled={!hasPrev}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
              >
                Previous
              </Button>
              <span className="text-sm text-slate-600">Page {page}</span>
              <Button
                variant="secondary"
                size="sm"
                disabled={!hasNext}
                onClick={() => setPage((p) => p + 1)}
              >
                Next
              </Button>
            </div>
          )}
        </>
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
