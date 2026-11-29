import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

const push = vi.fn();
vi.mock("next/navigation", () => ({
  useRouter: () => ({ push, replace: push }),
  useSearchParams: () => new URLSearchParams("next=/admin/datasets"),
}));

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { LoginForm, loginErrorMessage, safeNext } from "@/components/admin/login-form";
import { ApiError } from "@/lib/api";

const ui = () =>
  render(
    <QueryClientProvider client={new QueryClient()}>
      <LoginForm />
    </QueryClientProvider>,
  );
const reply = (status: number, body: unknown) =>
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(JSON.stringify(body), { status })));

async function submit(email: string, password: string) {
  const u = userEvent.setup();
  if (email) await u.type(screen.getByLabelText("Email"), email);
  if (password) await u.type(screen.getByLabelText("Password"), password);
  await u.click(screen.getByRole("button", { name: "Sign in" }));
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  push.mockClear();
});

describe("LoginForm", () => {
  it("validates before posting", async () => {
    const f = vi.fn();
    vi.stubGlobal("fetch", f);
    ui();
    await submit("", "");
    expect(await screen.findByText("Enter your email address.")).toBeInTheDocument();
    expect(screen.getByText("Enter your password.")).toBeInTheDocument();
    expect(f).not.toHaveBeenCalled();
  });

  it("shows one generic message on 401", async () => {
    reply(401, { error: { code: "UNAUTHORIZED", message: "Invalid credentials" } });
    ui();
    await submit("a@b.ph", "wrong");
    expect(await screen.findByRole("alert")).toHaveTextContent("Email or password is incorrect.");
  });

  it("shows the rate-limit message on 429", async () => {
    reply(429, { error: { code: "RATE_LIMITED", message: "x" } });
    ui();
    await submit("a@b.ph", "pw");
    expect(await screen.findByRole("alert")).toHaveTextContent(/Too many attempts/);
  });

  it("posts and goes to next on success", async () => {
    reply(200, { data: { user: { id: "1", email: "a@b.ph", display_name: "A", role: "admin" } }, meta: {} });
    ui();
    await submit("a@b.ph", "pw");
    await vi.waitFor(() => expect(push).toHaveBeenCalledWith("/admin/datasets"));
    const [url, init] = (fetch as unknown as ReturnType<typeof vi.fn>).mock.calls[0];
    expect(url).toBe("/api/v1/auth/login");
    expect(init).toMatchObject({ method: "POST", cache: "no-store" });
  });
});

describe("helpers", () => {
  it("maps errors", () => {
    expect(loginErrorMessage(new ApiError(401, "UNAUTHORIZED", "x"))).toBe("Email or password is incorrect.");
    expect(loginErrorMessage(new ApiError(429, "RATE_LIMITED", "x"))).toMatch(/Too many attempts/);
  });
  it("only allows local admin next paths", () => {
    expect(safeNext("/admin/models")).toBe("/admin/models");
    expect(safeNext("//evil.com")).toBe("/admin");
    expect(safeNext("https://evil.com")).toBe("/admin");
    expect(safeNext(null)).toBe("/admin");
  });
});
