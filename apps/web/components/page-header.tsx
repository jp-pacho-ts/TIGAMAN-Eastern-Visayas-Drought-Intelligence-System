export function PageHeader({ title, purpose }: { title: string; purpose: string }) {
  return (
    <div className="mb-6">
      <h1 className="text-2xl font-semibold tracking-[-0.01em] text-balance text-ink">{title}</h1>
      <p className="mt-1.5 max-w-[65ch] text-[15px] text-ink-muted">{purpose}</p>
    </div>
  );
}
