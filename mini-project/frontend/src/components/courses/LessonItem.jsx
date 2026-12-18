export default function LessonItem({
  lesson,
  isActive = false,
  isEnrolled = false,
  togglingLessonId = null,
  onSelect,
  onToggleCheck,
}) {
  const busy = togglingLessonId === lesson.id;

  return (
    <div
      className={`w-full px-3 py-2.5 rounded-xl flex items-center justify-between gap-2.5 transition-colors ${
        isActive
          ? 'bg-indigo-50 border border-indigo-200 text-indigo-900'
          : isEnrolled
          ? 'hover:bg-slate-50 text-slate-800 border border-transparent'
          : 'text-slate-600 border border-transparent'
      }`}
    >
      <div className="flex items-center gap-2.5 min-w-0 flex-1">
        {isEnrolled && onToggleCheck ? (
          <input
            type="checkbox"
            checked={Boolean(lesson.is_completed)}
            disabled={busy}
            onChange={(e) => {
              e.stopPropagation();
              onToggleCheck(lesson, !lesson.is_completed);
            }}
            aria-label={`Mark "${lesson.title}" as ${lesson.is_completed ? 'incomplete' : 'completed'}`}
            className="w-4 h-4 rounded border-slate-300 text-emerald-600 focus:ring-indigo-500 cursor-pointer shrink-0 disabled:opacity-50"
          />
        ) : lesson.is_completed ? (
          <span className="w-5 h-5 rounded-full bg-emerald-100 text-emerald-700 flex items-center justify-center shrink-0">
            <svg className="w-3.5 h-3.5" fill="currentColor" viewBox="0 0 20 20">
              <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
            </svg>
          </span>
        ) : isEnrolled ? (
          <span className={`w-5 h-5 rounded-full border-2 shrink-0 ${isActive ? 'border-indigo-600' : 'border-slate-300'}`} />
        ) : (
          <span className="w-5 h-5 rounded-full bg-slate-100 text-slate-400 flex items-center justify-center shrink-0">
            <svg className="w-3 h-3" fill="currentColor" viewBox="0 0 20 20">
              <path fillRule="evenodd" d="M5 9V7a5 5 0 0110 0v2a2 2 0 012 2v5a2 2 0 01-2 2H5a2 2 0 01-2-2v-5a2 2 0 012-2zm8-2v2H7V7a3 3 0 016 0z" clipRule="evenodd" />
            </svg>
          </span>
        )}

        <button
          type="button"
          disabled={!isEnrolled}
          onClick={() => isEnrolled && onSelect?.(lesson)}
          className={`min-w-0 flex-1 text-left ${isEnrolled ? 'cursor-pointer' : 'cursor-default'}`}
        >
          <p className={`text-sm font-medium truncate ${lesson.is_completed ? 'line-through decoration-slate-300 text-slate-500' : ''}`}>
            {lesson.order}. {lesson.title}
          </p>
          {lesson.description && (
            <p className="text-xs text-slate-500 truncate">{lesson.description}</p>
          )}
        </button>
      </div>

      <div className="flex items-center gap-1.5 shrink-0">
        {lesson.is_bookmarked && (
          <span title="Bookmarked" className="text-amber-500 text-xs">★</span>
        )}
        <span className="text-xs text-slate-400">{lesson.duration}m</span>
      </div>
    </div>
  );
}
