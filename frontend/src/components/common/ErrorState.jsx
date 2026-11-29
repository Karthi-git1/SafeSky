import React from 'react';
import { AlertCircle, RefreshCw } from 'lucide-react';
import MascotBadge from './MascotBadge';

export default function ErrorState({
  title = 'Data temporarily unavailable',
  message,
  onRetry,
}) {
  return (
    <div
      role="alert"
      className="rounded-3xl neu-panel border border-red-200/80 p-6 flex flex-col sm:flex-row items-center gap-4"
    >
      <MascotBadge size="md" alt="SafeSky cloud assistant status" />
      <div className="flex-1 text-center sm:text-left">
        <div className="flex items-center justify-center sm:justify-start gap-2 text-red-700 font-semibold">
          <AlertCircle className="w-5 h-5" aria-hidden="true" />
          <h3>{title}</h3>
        </div>
        <p className="mt-1 text-sm text-[#64748B]">{message}</p>
      </div>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="inline-flex items-center gap-2 rounded-xl bg-[#1D4ED8] px-4 py-2 text-sm font-medium text-white hover:bg-blue-800 transition"
        >
          <RefreshCw className="w-4 h-4" aria-hidden="true" />
          Retry
        </button>
      )}
    </div>
  );
}

