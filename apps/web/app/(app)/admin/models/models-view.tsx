"use client";

import { useQuery } from "@tanstack/react-query";
import type { components } from "@tigaman/contracts/api";
import { Fact, NO_STORE, StatusText, fmtDateTime } from "@/components/admin/admin-kit";
import { AdminError } from "@/components/admin/admin-states";
import { PageHeader } from "@/components/page-header";
import { LoadingBlock, Panel } from "@/components/states";
import { apiGet } from "@/lib/api";

type Version = components["schemas"]["ModelVersionData"];

const MODELS = [
  { algorithm: "decision_tree", title: "Decision Tree classifier", output: "Predicts next month's drought class (0 to 3) directly." },
  { algorithm: "knn", title: "KNN regressor", output: "Predicts next month's SPI-3; the API maps it to a class with the shared drought thresholds." },
] as const;

const STATUS: Record<Version["status"], string> = {
  unavailable: "Awaiting trained artifacts",
  registered: "Registered, not active",
  active: "Active",
  retired: "Retired",
};

function ModelCard({ title, output, versions }: { title: string; output: string; versions: Version[] }) {
  const current = versions.find((v) => v.status === "active") ?? versions.at(-1);
  return (
    <Panel title={title}>
      <p className="mb-4 text-sm text-ink-muted">{output}</p>
      {current ? (
        <dl className="grid grid-cols-2 gap-x-6 gap-y-4">
          <Fact label="Status">
            <StatusText ok={current.status === "active"}>{STATUS[current.status]}</StatusText>
          </Fact>
          <Fact label="Version">{current.status === "unavailable" ? "None yet" : <span className="num">{current.version}</span>}</Fact>
          <Fact label="Model name"><span className="num break-all">{current.model_name}</span></Fact>
          <Fact label="Registered"><span className="num">{fmtDateTime(current.created_at)}</span></Fact>
        </dl>
      ) : (
        <StatusText ok={false}>No version registered</StatusText>
      )}
      <p className="mt-4 border-t border-line pt-3 text-sm text-ink-muted">No evaluation metrics yet. They appear only when measured on held-out data.</p>
    </Panel>
  );
}

export function ModelsView() {
  const q = useQuery({ queryKey: ["admin", "models-status"], queryFn: () => apiGet("/api/v1/models/status", undefined, NO_STORE) });
  const header = <PageHeader title="Models" purpose="Which prediction provider is serving outlooks, and the state of the two models." />;
  if (q.isError) return <>{header}<AdminError error={q.error} onRetry={() => q.refetch()} /></>;
  if (!q.data) return <>{header}<LoadingBlock label="Checking the models…" className="h-40" /></>;
  const s = q.data.data;
  const awaiting = s.provider === "mock" || s.model_versions.every((v) => v.status === "unavailable");

  return (
    <>
      {header}
      <div className="flex flex-col gap-4">
        <Panel title="Current provider">
          <dl className="grid grid-cols-2 gap-x-6 gap-y-4 sm:max-w-xl">
            <Fact label="Provider">{s.provider === "mock" ? "Mock provider" : "Trained scikit-learn models"}</Fact>
            <Fact label="Status">
              <StatusText ok={s.status === "available"}>
                {s.status === "available" ? "Available" : "Unavailable"}
                {s.reason && <span className="text-ink-muted">: {s.reason}</span>}
              </StatusText>
            </Fact>
          </dl>
        </Panel>
        <div className="grid gap-4 lg:grid-cols-2">
          {MODELS.map((m) => (
            <ModelCard key={m.algorithm} title={m.title} output={m.output} versions={s.model_versions.filter((v) => v.algorithm === m.algorithm)} />
          ))}
        </div>
        {awaiting && (
          <Panel title="Awaiting trained artifacts">
            <div className="flex max-w-[70ch] flex-col gap-2 text-sm text-ink">
              <p>
                The models have not been trained yet. Until they are, outlooks come from a deterministic mock provider and are labelled as demonstration
                data. No accuracy figures are shown, because none have been measured.
              </p>
              <p>
                To switch over, the research team installs a reviewed artifact bundle on the API host and points <code className="num">MODEL_ARTIFACT_DIR</code> at it.
                The bundle holds both fitted models with their preprocessing, a metadata manifest with SHA-256 digests, fixed inference samples with their
                expected outputs, the SPI-3 calibration parameters and the pinned scikit-learn environment. The planned artifact loader is to check those digests,
                the scikit-learn version and the feature schema before loading anything.
              </p>
              <p>
                If the trained provider is selected but its models cannot load, the API refuses to predict (503 <code className="num">PROVIDER_UNAVAILABLE</code>)
                rather than falling back to mock outputs. There are no upload controls here by design: artifacts are installed on the server, not through the
                browser. The full procedure is in <code className="num">docs/ML_INTEGRATION.md</code>.
              </p>
            </div>
          </Panel>
        )}
      </div>
    </>
  );
}
