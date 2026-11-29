import React from 'react';
import MascotBadge from './MascotBadge';

export default function LoadingCloud({ message = 'Checking live skies and air quality...' }) {
  return (
    <div
      role="status"
      aria-live="polite"
      className="rounded-3xl neu-panel p-8 flex flex-col items-center justify-center text-center gap-3"
    >
      <MascotBadge size="lg" animate alt="Loading SafeSky data" />
      <p className="text-sm font-medium text-[#172554]">{message}</p>
      <div className="w-36 h-1.5 rounded-full bg-sky-100 overflow-hidden">
        <div className="h-full w-1/2 bg-[#38BDF8] rounded-full animate-pulse" />
      </div>
    </div>
  );
}

