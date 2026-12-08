import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { ElNinoWarning } from "@/components/outlook-panel";

afterEach(cleanup);

describe("ElNinoWarning", () => {
  it("shows from ONI 1.5 (strong El Niño)", () => {
    render(<ElNinoWarning oni={1.5} />);
    expect(screen.getByRole("note")).toHaveTextContent("Strong El Niño");
  });

  it("stays hidden below 1.5 or without ONI", () => {
    const { container } = render(
      <>
        <ElNinoWarning oni={1.4} />
        <ElNinoWarning oni={null} />
      </>,
    );
    expect(container).toBeEmptyDOMElement();
  });
});
