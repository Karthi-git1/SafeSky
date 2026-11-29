import React from 'react';

export default function MascotBadge({
  size = 'md',
  alt = 'SafeSky cloud AI mascot',
  className = '',
  animate = false,
}) {
  const sizeClasses = {
    xs: 'w-8 h-8',
    sm: 'w-11 h-11',
    md: 'w-16 h-16',
    lg: 'w-28 h-28',
    xl: 'w-44 h-44 md:w-52 md:h-52',
    hero: 'w-56 h-56 sm:w-64 sm:h-64 lg:w-72 lg:h-72',
  };

  return (
    <img
      src="/assets/safesky-mascot.png"
      alt={alt}
      className={`object-contain select-none drop-shadow-md ${sizeClasses[size] || sizeClasses.md} ${
        animate ? 'animate-floatSlow' : ''
      } ${className}`}
      loading="lazy"
    />
  );
}
