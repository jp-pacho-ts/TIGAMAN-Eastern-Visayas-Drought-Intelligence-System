import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { EvaluationSections } from "@/components/evaluation-sections";

describe("EvaluationSections", () => {
  it("shows the awaiting state for both models and no numbers when status is unavailable", () => {
    const { container } = render(<EvaluationSections evaluation={{ status: "unavailable", decision_tree: null, knn: null }} />);
    expect(screen.getByRole("heading", { name: /Decision Tree classification/ })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: /KNN regression/ })).toBeInTheDocument();
    expect(screen.getAllByText("Awaiting evaluation")).toHaveLength(2);
    for (const m of ["Accuracy", "Macro F1", "RMSE", "MAE"]) expect(screen.getByText(m)).toBeInTheDocument();
    expect(container.textContent).not.toMatch(/\d\.\d/);
  });
});
