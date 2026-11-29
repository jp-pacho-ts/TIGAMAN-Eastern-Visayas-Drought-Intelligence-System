import { describe, expect, it } from "vitest";
import { adminRedirect } from "@/lib/admin-guard";

describe("adminRedirect", () => {
  it("sends signed-out visitors of /admin/** to login with next", () => {
    expect(adminRedirect("/admin/datasets", "?page=2", false)).toBe("/login?next=%2Fadmin%2Fdatasets%3Fpage%3D2");
    expect(adminRedirect("/admin", "", false)).toBe("/login?next=%2Fadmin");
  });

  it("lets a request with the session cookie through", () => {
    expect(adminRedirect("/admin", "", true)).toBeNull();
  });

  it("ignores non-admin paths", () => {
    expect(adminRedirect("/dashboard", "", false)).toBeNull();
    expect(adminRedirect("/administrator", "", false)).toBeNull();
  });
});
