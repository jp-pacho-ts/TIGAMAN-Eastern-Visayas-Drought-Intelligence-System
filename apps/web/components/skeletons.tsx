import { Skeleton } from "@/components/ui/skeleton";

/** Screen-reader text for a skeleton; the shapes themselves are hidden from assistive tech. */
function Busy({ label }: { label: string }) {
  return <span className="sr-only">{label}</span>;
}

const Lines = ({ n, className = "h-4" }: { n: number; className?: string }) => (
  <div className="flex flex-col gap-2.5">
    {Array.from({ length: n }, (_, i) => (
      <Skeleton key={i} className={className} style={{ width: `${92 - ((i * 17) % 35)}%` }} />
    ))}
  </div>
);

const Card = ({ children, className = "" }: { children: React.ReactNode; className?: string }) => (
  <div className={`rounded-md border border-line bg-surface p-4 ${className}`}>{children}</div>
);

/** Generic card-shaped placeholder; LoadingBlock uses it. */
export function CardSkeleton({ label, className = "" }: { label: string; className?: string }) {
  return (
    <div role="status" aria-busy className={className}>
      <Busy label={label} />
      <Card className="h-full">
        <Skeleton className="mb-4 h-5 w-40" />
        <Lines n={3} />
      </Card>
    </div>
  );
}

/** Dashboard: full-bleed map with floating headline, then the bulletin. */
export function DashboardSkeleton({ label }: { label: string }) {
  return (
    <div role="status" aria-busy className="flex flex-col">
      <Busy label={label} />
      <div className="relative -mx-4 -mt-6 h-[68dvh] min-h-[420px] bg-[#E9EEF0] lg:-mx-6 lg:h-[calc(100dvh-6.5rem)]">
        <Card className="absolute top-[3.75rem] left-3 w-[min(24rem,calc(100%-1.5rem))] lg:top-4 lg:left-4">
          <Skeleton className="h-3 w-32" />
          <Skeleton className="mt-3 h-6 w-full" />
          <Skeleton className="mt-2 h-6 w-2/3" />
        </Card>
        <Card className="absolute top-3 right-3 p-1.5 lg:top-4 lg:right-4">
          <Skeleton className="h-7 w-40" />
        </Card>
        <Card className="absolute bottom-7 left-3 px-3 py-2.5 lg:bottom-4 lg:left-4">
          <Skeleton className="h-4 w-[min(30rem,calc(100vw-4rem))]" />
        </Card>
        <Card className="absolute right-3 bottom-7 hidden px-3 py-2.5 lg:right-4 lg:bottom-4 lg:block">
          <Skeleton className="h-4 w-96" />
        </Card>
      </div>
      <div className="mx-auto w-full max-w-6xl pt-10">
        <Skeleton className="h-8 w-56" />
        <div className="mt-6 flex flex-col gap-3">
          {Array.from({ length: 6 }, (_, i) => (
            <div key={i} className="grid grid-cols-3 gap-4">
              <Skeleton className="h-5" />
              <Skeleton className="h-5 w-2/3" />
              <Skeleton className="h-5 w-2/3" />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

/** Monitoring: month and filter row, map, province panel and table. */
export function MonitoringSkeleton({ label }: { label: string }) {
  return (
    <div role="status" aria-busy>
      <Busy label={label} />
      <div className="mb-4 flex flex-wrap gap-2">
        <Skeleton className="h-9 w-48" />
        {Array.from({ length: 5 }, (_, i) => (
          <Skeleton key={i} className="h-8 w-28" />
        ))}
      </div>
      <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_360px]">
        <Skeleton className="h-[420px] lg:h-[620px]" />
        <div className="flex flex-col gap-4">
          <Card>
            <Skeleton className="mb-4 h-5 w-36" />
            <Lines n={3} />
          </Card>
          <Card>
            <Skeleton className="mb-4 h-5 w-28" />
            <Lines n={6} className="h-6" />
          </Card>
        </div>
      </div>
    </div>
  );
}

/** Predictions: outlook card beside the model card, then probability bars. */
export function PredictionsSkeleton({ label }: { label: string }) {
  return (
    <div role="status" aria-busy className="flex flex-col gap-4">
      <Busy label={label} />
      <div className="grid gap-4 lg:grid-cols-[3fr_2fr]">
        <Card>
          <Skeleton className="h-5 w-64" />
          <div className="mt-5 grid gap-4 sm:grid-cols-2">
            <Skeleton className="h-12" />
            <Skeleton className="h-12" />
          </div>
          <Skeleton className="mt-5 h-4 w-3/4" />
        </Card>
        <Card>
          <Skeleton className="mb-4 h-5 w-32" />
          <Lines n={3} />
        </Card>
      </div>
      <Card>
        <Skeleton className="mb-4 h-5 w-40" />
        {Array.from({ length: 4 }, (_, i) => (
          <div key={i} className="mb-2.5 grid grid-cols-[10rem_1fr_3rem] gap-3">
            <Skeleton className="h-4" />
            <Skeleton className="h-2 self-center" />
            <Skeleton className="h-4" />
          </div>
        ))}
      </Card>
    </div>
  );
}
