"use client";

import { useQuery } from "@tanstack/react-query";
import { EvaluationSections } from "@/components/evaluation-sections";
import { PageHeader } from "@/components/page-header";
import { ErrorState, LoadingBlock } from "@/components/states";
import { apiGet } from "@/lib/api";

export function EvaluationView() {
  const q = useQuery({ queryKey: ["models-evaluation"], queryFn: () => apiGet("/api/v1/models/evaluation") });
  return (
    <>
      <PageHeader
        title="Evaluation"
        purpose="How well each model predicts held-out months. Results appear here once the models are trained and tested on real data."
      />
      {q.isPending ? (
        <LoadingBlock label="Loading evaluation status…" className="h-48" />
      ) : q.isError ? (
        <ErrorState error={q.error} onRetry={() => q.refetch()} />
      ) : (
        <>
          {q.data.data.status === "unavailable" && (
            <p className="mb-4 max-w-[70ch] text-sm text-ink">
              The models have not been evaluated yet, so no scores are shown. The metrics below are the ones the evaluation will report.
            </p>
          )}
          <EvaluationSections evaluation={q.data.data} />
        </>
      )}
    </>
  );
}
