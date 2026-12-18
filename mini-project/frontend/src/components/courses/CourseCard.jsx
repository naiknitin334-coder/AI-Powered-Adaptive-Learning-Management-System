import { Link } from 'react-router-dom';
import Badge from '../common/Badge';
import Button from '../common/Button';

const DIFFICULTY_BADGE = {
  beginner: 'easy',
  intermediate: 'medium',
  advanced: 'hard',
};

const DIFFICULTY_LABEL = {
  beginner: 'Beginner',
  intermediate: 'Intermediate',
  advanced: 'Advanced',
};

export default function CourseCard({
  course,
  enrolling = false,
  bookmarking = false,
  onEnroll,
  onToggleBookmark,
}) {
  const pct = Math.round(Number(course.completion_percentage || 0));
  const lessonCount = course.lesson_count ?? 0;
  const learnPath = course.resume_lesson_id
    ? `/courses/${course.id}/learn?lesson=${course.resume_lesson_id}`
    : `/courses/${course.id}/learn`;

  return (
    <div className="group bg-white rounded-2xl border border-slate-200/80 overflow-hidden shadow-xs hover:shadow-md hover:-translate-y-0.5 transition-all duration-200 flex flex-col">
      {/* Cover Image with Category Pill, Enrolled Badge, and Top-Right Bookmark Toggle */}
      <div className="relative h-44 bg-gradient-to-br from-indigo-600 to-blue-500 overflow-hidden">
        <Link to={`/courses/${course.id}`} className="block w-full h-full">
          {course.thumbnail_display ? (
            <img
              src={course.thumbnail_display}
              alt={course.title}
              className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
            />
          ) : (
            <div className="w-full h-full flex items-center justify-center text-white/85 font-semibold text-lg px-4 text-center">
              {course.category}
            </div>
          )}
        </Link>

        {/* Top-left: Category + Enrolled Pill */}
        <div className="absolute top-3 left-3 flex items-center gap-1.5 pointer-events-none">
          <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-white/95 text-slate-800 shadow-xs">
            {course.category}
          </span>
          {course.is_enrolled && (
            <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-500 text-white shadow-xs">
              Enrolled
            </span>
          )}
        </div>

        {/* Top-right: Bookmark Toggle Icon */}
        {onToggleBookmark && (
          <button
            type="button"
            disabled={bookmarking}
            onClick={(e) => {
              e.preventDefault();
              e.stopPropagation();
              onToggleBookmark(course);
            }}
            aria-label={course.is_bookmarked ? `Remove bookmark for ${course.title}` : `Bookmark ${course.title}`}
            title={course.is_bookmarked ? 'Remove bookmark' : 'Bookmark course'}
            className={`absolute top-3 right-3 w-8 h-8 rounded-full flex items-center justify-center shadow-xs transition-colors cursor-pointer ${
              course.is_bookmarked
                ? 'bg-amber-400 text-slate-900 hover:bg-amber-300'
                : 'bg-white/90 text-slate-700 hover:bg-white hover:text-indigo-600'
            }`}
          >
            <svg
              className="w-4 h-4"
              fill={course.is_bookmarked ? 'currentColor' : 'none'}
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M5 5a2 2 0 012-2h10a2 2 0 012 2v16l-7-3.5L5 21V5z"
              />
            </svg>
          </button>
        )}
      </div>

      {/* Card Body */}
      <div className="p-5 flex-1 flex flex-col justify-between gap-4">
        <div className="space-y-2">
          <Link to={`/courses/${course.id}`}>
            <h3 className="text-base font-bold text-slate-900 group-hover:text-indigo-600 transition-colors line-clamp-2">
              {course.title}
            </h3>
          </Link>

          <p className="text-sm text-slate-600 line-clamp-2 leading-relaxed">
            {course.description}
          </p>

          <div className="flex items-center justify-between gap-2 pt-1">
            <div className="flex items-center gap-2">
              <Badge status={DIFFICULTY_BADGE[course.difficulty] || 'easy'}>
                {DIFFICULTY_LABEL[course.difficulty] || course.difficulty}
              </Badge>
              <span className="text-xs font-medium text-slate-500">
                {lessonCount} {lessonCount === 1 ? 'Lesson' : 'Lessons'}
              </span>
            </div>
            {course.estimated_duration && (
              <span className="text-xs text-slate-400">{course.estimated_duration}</span>
            )}
          </div>
        </div>

        {/* Footer Progress / CTA */}
        <div className="pt-3 border-t border-slate-100 space-y-3">
          {course.is_enrolled ? (
            <>
              <div className="space-y-1.5">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-medium text-slate-600">
                    {pct}% Complete
                  </span>
                  <span className="text-slate-400">
                    {course.completed_lessons ?? 0}/{lessonCount} lessons
                  </span>
                </div>
                <div className="h-2 w-full bg-slate-100 rounded-full overflow-hidden">
                  <div
                    className={`h-full rounded-full transition-all duration-300 ${
                      pct >= 100 ? 'bg-emerald-500' : 'bg-indigo-600'
                    }`}
                    style={{ width: `${Math.min(100, Math.max(0, pct))}%` }}
                  />
                </div>
              </div>

              <Link to={learnPath} className="block">
                <Button size="sm" className="w-full rounded-xl font-semibold">
                  Continue Learning &rarr;
                </Button>
              </Link>
            </>
          ) : (
            <div className="flex items-center gap-2">
              <Button
                size="sm"
                loading={enrolling}
                onClick={() => onEnroll?.(course)}
                className="flex-1 rounded-xl font-semibold"
              >
                Enroll Now
              </Button>
              <Link to={`/courses/${course.id}`}>
                <Button variant="secondary" size="sm" className="rounded-xl">
                  Details
                </Button>
              </Link>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
