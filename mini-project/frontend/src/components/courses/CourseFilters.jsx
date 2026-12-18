const DIFFICULTIES = [
  { value: 'all', label: 'All Levels' },
  { value: 'beginner', label: 'Beginner' },
  { value: 'intermediate', label: 'Intermediate' },
  { value: 'advanced', label: 'Advanced' },
];

const CATEGORIES = [
  'All',
  'Programming',
  'Artificial Intelligence',
  'Data Science',
  'Web Development',
  'Database Management',
];

const SORTS = [
  { value: 'recent', label: 'Recently added' },
  { value: 'popular', label: 'Most popular' },
  { value: 'alphabetical', label: 'Alphabetical (A–Z)' },
];

export default function CourseFilters({
  difficulty,
  onDifficultyChange,
  category,
  onCategoryChange,
  sort,
  onSortChange,
}) {
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        {CATEGORIES.map((cat) => {
          const active = category.toLowerCase() === cat.toLowerCase();
          return (
            <button
              key={cat}
              type="button"
              onClick={() => onCategoryChange(cat)}
              className={`px-3 py-1.5 rounded-full text-xs font-medium transition-colors ${
                active
                  ? 'bg-indigo-600 text-white'
                  : 'bg-white border border-gray-200 text-gray-700 hover:border-indigo-300 hover:text-indigo-600'
              }`}
            >
              {cat}
            </button>
          );
        })}
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <div className="flex items-center gap-1.5">
          <label htmlFor="difficulty-filter" className="text-xs font-medium text-gray-500">
            Level:
          </label>
          <select
            id="difficulty-filter"
            value={difficulty}
            onChange={(e) => onDifficultyChange(e.target.value)}
            className="text-xs font-medium bg-white border border-gray-200 rounded-lg px-2.5 py-1.5 focus:outline-none focus:ring-2 focus:ring-indigo-500"
          >
            {DIFFICULTIES.map((d) => (
              <option key={d.value} value={d.value}>
                {d.label}
              </option>
            ))}
          </select>
        </div>

        <div className="flex items-center gap-1.5">
          <label htmlFor="sort-filter" className="text-xs font-medium text-gray-500">
            Sort by:
          </label>
          <select
            id="sort-filter"
            value={sort}
            onChange={(e) => onSortChange(e.target.value)}
            className="text-xs font-medium bg-white border border-gray-200 rounded-lg px-2.5 py-1.5 focus:outline-none focus:ring-2 focus:ring-indigo-500"
          >
            {SORTS.map((s) => (
              <option key={s.value} value={s.value}>
                {s.label}
              </option>
            ))}
          </select>
        </div>
      </div>
    </div>
  );
}
