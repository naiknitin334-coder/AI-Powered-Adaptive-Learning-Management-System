const badgeVariants = {
  processed: 'bg-green-100 text-green-800',
  completed: 'bg-green-100 text-green-800',
  well: 'bg-green-100 text-green-800',
  processing: 'bg-blue-100 text-blue-800',
  uploaded: 'bg-gray-100 text-gray-800',
  pending: 'bg-yellow-100 text-yellow-800',
  practice: 'bg-yellow-100 text-yellow-800',
  failed: 'bg-red-100 text-red-800',
  revision: 'bg-red-100 text-red-800',
  expired: 'bg-orange-100 text-orange-800',
  submitted: 'bg-green-100 text-green-800',
  in_progress: 'bg-indigo-100 text-indigo-800',
  easy: 'bg-emerald-100 text-emerald-800',
  medium: 'bg-amber-100 text-amber-800',
  hard: 'bg-rose-100 text-rose-800',
  insufficient: 'bg-gray-100 text-gray-600',
};

export default function Badge({ status, children, className = '' }) {
  const style = badgeVariants[status] || 'bg-gray-100 text-gray-800';
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium capitalize ${style} ${className}`}
    >
      {children || status}
    </span>
  );
}
