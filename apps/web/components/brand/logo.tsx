/** TIGAMAN mark: a raindrop read as a contour sign. Monochrome, uses currentColor. */
export function LogoMark({ className, title }: { className?: string; title?: string }) {
  return (
    <svg viewBox="0 0 24 24" className={className} role={title ? "img" : undefined} aria-hidden={title ? undefined : true} fill="none">
      {title ? <title>{title}</title> : null}
      <path d="M12 2.75 5.6 11.4a7.4 7.4 0 1 0 12.8 0L12 2.75Z" stroke="currentColor" strokeWidth="2.25" strokeLinejoin="round" />
      <path d="M8.25 15.25h7.5" stroke="currentColor" strokeWidth="2.25" strokeLinecap="round" />
    </svg>
  );
}
