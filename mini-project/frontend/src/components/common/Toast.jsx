import { useEffect } from 'react';

const STYLES = {
  success: 'bg-emerald-900 text-white border-emerald-700',
  error: 'bg-red-900 text-white border-red-700',
  info: 'bg-indigo-900 text-white border-indigo-700',
};

export default function Toast({ toast, onClose }) {
  useEffect(() => {
    if (!toast) return;
    const timer = setTimeout(() => onClose(), 3500);
    return () => clearTimeout(timer);
  }, [toast, onClose]);

  if (!toast) return null;

  return (
    <div className="fixed bottom-5 right-5 z-50 max-w-sm w-full px-4 sm:px-0">
      <div
        role="status"
        className={`flex items-center justify-between gap-3 px-4 py-3 rounded-xl shadow-lg border text-sm font-medium transition-all ${
          STYLES[toast.variant] || STYLES.info
        }`}
      >
        <span>{toast.message}</span>
        <button
          type="button"
          onClick={onClose}
          aria-label="Dismiss notification"
          className="text-white/70 hover:text-white focus:outline-none"
        >
          &times;
        </button>
      </div>
    </div>
  );
}
