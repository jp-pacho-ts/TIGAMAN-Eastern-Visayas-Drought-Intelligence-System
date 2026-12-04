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
        purpose={
          q.data?.data.status === "available"
            ? "How well each model predicted held-out months it never saw during training."
            : "How well each model predicts held-out months. No scores yet: the models have not been trained and tested on real data. Below are the metrics the evaluation will report."
        }
      />
      {q.isPending ? (
        <LoadingBlock label="Loading evaluation status…" className="h-48" />
      ) : q.isError ? (
        <ErrorState error={q.error} onRetry={() => q.refetch()} />
      ) : (
        <>
          <EvaluationSections evaluation={q.data.data} />
        </>
      )}
    </>
  );
}
