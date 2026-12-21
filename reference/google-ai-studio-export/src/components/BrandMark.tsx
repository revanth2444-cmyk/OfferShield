import React from 'react';

interface BrandMarkProps {
  className?: string;
}

export const BrandMark: React.FC<BrandMarkProps> = ({ className = 'w-6 h-6' }) => (
  <svg
    viewBox="0 0 28 28"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    className={className}
    aria-hidden="true"
  >
    <path
      d="M14 2.5L4.5 6.4V13.4C4.5 19.35 8.55 24.48 14 26C19.45 24.48 23.5 19.35 23.5 13.4V6.4L14 2.5Z"
      stroke="url(#os-shield-stroke)"
      strokeWidth="1.75"
      strokeLinejoin="round"
      fill="rgba(98, 216, 255, 0.08)"
    />
    <path
      d="M9.8 14.1L12.6 16.9L18.5 11"
      stroke="#62D8FF"
      strokeWidth="1.85"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
    <defs>
      <linearGradient id="os-shield-stroke" x1="4.5" y1="2.5" x2="23.5" y2="26" gradientUnits="userSpaceOnUse">
        <stop stopColor="#62D8FF" />
        <stop offset="1" stopColor="#9675FF" />
      </linearGradient>
    </defs>
  </svg>
);
