export default function CourseProgress({
  completedLessons = 0,
  totalLessons = 0,
  percentage = 0,
  compact = false,
}) {
  return (
    <div className={compact ? 'space-y-1.5' : 'space-y-2'}>
      <div className="flex items-center justify-between text-xs font-medium text-gray-600">
        <span>
          {completedLessons} of {totalLessons} lessons completed
        </span>
        <span className="font-bold text-indigo-700">{percentage}%</span>
      </div>
      <div className="w-full bg-gray-200 rounded-full h-2 overflow-hidden">
        <div
          className={`h-2 rounded-full transition-all duration-300 ${
            percentage >= 100 ? 'bg-emerald-600' : 'bg-indigo-600'
          }`}
          style={{ width: `${Math.min(100, Math.max(0, percentage))}%` }}
        />
      </div>
    </div>
  );
}
