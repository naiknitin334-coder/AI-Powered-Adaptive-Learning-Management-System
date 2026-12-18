export default function Card({ title, headerRight, children, className = '', padding = true }) {
  return (
    <div className={`bg-white rounded-2xl shadow-2xs border border-slate-200/80 ${className}`}>
      {title && (
        <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between gap-3">
          <h3 className="font-display text-base sm:text-lg font-bold text-slate-900">{title}</h3>
          {headerRight}
        </div>
      )}
      <div className={padding ? 'p-6' : ''}>
        {children}
      </div>
    </div>
  );
}
