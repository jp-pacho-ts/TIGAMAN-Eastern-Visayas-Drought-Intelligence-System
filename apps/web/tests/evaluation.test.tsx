import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

afterEach(cleanup);
import { EvaluationSections } from "@/components/evaluation-sections";

describe("EvaluationSections", () => {
  it("shows the awaiting state for both models and no numbers when status is unavailable", () => {
    const { container } = render(<EvaluationSections evaluation={{ status: "unavailable", decision_tree: null, knn: null, baselines: [] }} />);
    expect(screen.getByRole("heading", { name: /Decision Tree classification/ })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: /KNN regression/ })).toBeInTheDocument();
    expect(screen.getAllByText("Awaiting evaluation")).toHaveLength(2);
    for (const m of ["Accuracy", "Macro F1", "RMSE", "MAE"]) expect(screen.getByText(m)).toBeInTheDocument();
    expect(container.textContent).not.toMatch(/\d\.\d/);
  });

  it("shows the measured values and caveats when status is available", () => {
    const cls = { accuracy: 0.96, macro_f1: 0.407, weighted_f1: 0.97, drought_recall: 0.786, per_class: [], confusion_labels: [], confusion_matrix: [] };
    render(
      <EvaluationSections
        evaluation={{
          status: "available",
          decision_tree: cls,
          knn: { regression: { rmse: 0.492, mae: 0.378, r2: 0.638 }, derived_class: { ...cls, macro_f1: 0.396 } },
          test_period: ["2021-01", "2025-12"],
          n_test: 360,
          models_agree_rate: 0.956,
          baselines: [{ name: "persistence", macro_f1: 0.36, drought_recall: 0.429, rmse: 0.581 }],
        }}
      />,
    );
    expect(screen.queryByText("Awaiting evaluation")).not.toBeInTheDocument();
    expect(screen.getByText("0.407")).toBeInTheDocument();
    expect(screen.getByText("0.492")).toBeInTheDocument();
    expect(screen.getByText(/not an official/)).toBeInTheDocument();
    expect(screen.getByRole("cell", { name: "persistence" })).toBeInTheDocument();
  });
});
