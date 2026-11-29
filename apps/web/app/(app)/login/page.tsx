import type { Metadata } from "next";
import { Suspense } from "react";
import { LoginForm } from "@/components/admin/login-form";

export const metadata: Metadata = { title: "Administrator sign-in" };

export default function Page() {
  return (
    <div className="mx-auto w-full max-w-sm pt-4 lg:pt-12">
      <h1 className="text-2xl font-semibold tracking-[-0.01em] text-ink">Administrator sign-in</h1>
      <p className="mt-1.5 text-[15px] text-ink-muted">For the research team managing datasets and demonstration predictions.</p>
      <div className="mt-6 rounded-md border border-line bg-surface p-5">
        <Suspense>
          <LoginForm />
        </Suspense>
      </div>
      <p className="mt-4 text-sm text-ink-muted">
        The public dashboard needs no account. Accounts are created by the research team; there is no self sign-up.
      </p>
    </div>
  );
}
