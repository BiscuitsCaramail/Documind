interface BrandMarkProps {
  className?: string;
}

export function BrandMark({ className = "size-9" }: BrandMarkProps) {
  return (
    <svg
      viewBox="0 0 40 40"
      fill="none"
      className={className}
      aria-hidden="true"
      focusable="false"
    >
      <rect x="4" y="3" width="26" height="30" rx="6" fill="#C9F26B" />
      <path
        d="M11 12h12M11 18h12M11 24h7"
        stroke="#0B1A14"
        strokeWidth="2.2"
        strokeLinecap="round"
      />
      <rect
        x="23"
        y="23"
        width="13"
        height="13"
        rx="6.5"
        fill="#0B1A14"
        stroke="#C9F26B"
        strokeWidth="1.5"
      />
      <path
        d="M29.5 26.5v6M26.5 29.5h6"
        stroke="#C9F26B"
        strokeWidth="1.8"
        strokeLinecap="round"
      />
    </svg>
  );
}
