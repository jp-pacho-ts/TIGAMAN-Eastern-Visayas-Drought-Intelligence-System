import { describe, expect, it } from "vitest";
import { describeMetadata } from "@/app/(admin)/admin/activity/activity-view";

describe("activity", () => {
  it("formats metadata as key: value pairs", () => {
    expect(describeMetadata({ email: "a@b.c", rows: 2, extra: { x: 1 } })).toBe('email: a@b.c · rows: 2 · extra: {"x":1}');
  });
  it("handles empty metadata", () => {
    expect(describeMetadata({})).toBe("");
  });
});
