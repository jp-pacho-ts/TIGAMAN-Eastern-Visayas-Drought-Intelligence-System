"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useQueryClient } from "@tanstack/react-query";
import type { components } from "@tigaman/contracts/api";
import { AlertTriangle } from "lucide-react";
import { useRouter, useSearchParams } from "next/navigation";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { Button } from "@/components/ui/button";
import { SESSION_KEY } from "@/hooks/use-session";
import { ApiError, apiPost } from "@/lib/api";

type AuthResponse = components["schemas"]["SuccessResponse_AuthData_"];

const schema = z.object({
  email: z.string().trim().min(1, "Enter your email address.").max(254, "That email address is too long."),
  password: z.string().min(1, "Enter your password.").max(1024, "That password is too long."),
});
type Values = z.infer<typeof schema>;

/** One generic message for bad credentials, so the form never reveals which accounts exist. */
export function loginErrorMessage(e: unknown): string {
  if (e instanceof ApiError) {
    if (e.status === 401 || e.status === 422) return "Email or password is incorrect.";
    if (e.status === 429) return "Too many attempts. Wait a few minutes, then try again.";
    if (e.status === 0) return "The TIGAMAN API could not be reached. Check that it is running, then try again.";
  }
  return "Sign-in failed. Try again.";
}

/** Only same-site /admin paths, so ?next= cannot send someone off-site. */
export function safeNext(next: string | null): string {
  return next && /^\/admin(\/|\?|$)/.test(next) ? next : "/admin";
}

const field =
  "h-10 w-full rounded-md border border-line-strong/50 bg-surface px-3 text-sm text-ink outline-none placeholder:text-ink-muted focus-visible:border-forest-2 focus-visible:ring-2 focus-visible:ring-forest-2/30 aria-invalid:border-destructive";

export function LoginForm() {
  const router = useRouter();
  const params = useSearchParams();
  const client = useQueryClient();
  const [failure, setFailure] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<Values>({ resolver: zodResolver(schema), defaultValues: { email: "", password: "" } });

  const onSubmit = async (values: Values) => {
    setFailure(null);
    try {
      const res = await apiPost<AuthResponse>("/api/v1/auth/login", values);
      client.setQueryData(SESSION_KEY, res.data.user);
      router.push(safeNext(params.get("next")));
    } catch (e) {
      setFailure(loginErrorMessage(e));
    }
  };

  return (
    <form noValidate onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-4">
      {failure && (
        <p role="alert" className="flex items-start gap-2 rounded-md border border-destructive/40 bg-surface px-3 py-2.5 text-sm text-ink">
          <AlertTriangle aria-hidden className="mt-0.5 size-4 shrink-0 text-destructive" />
          {failure}
        </p>
      )}
      <div className="flex flex-col gap-1.5">
        <label htmlFor="email" className="text-sm font-medium text-ink">
          Email
        </label>
        <input
          id="email"
          type="email"
          autoComplete="username"
          className={field}
          aria-invalid={!!errors.email}
          aria-describedby={errors.email ? "email-error" : undefined}
          {...register("email")}
        />
        {errors.email && (
          <p id="email-error" className="text-sm text-destructive">
            {errors.email.message}
          </p>
        )}
      </div>
      <div className="flex flex-col gap-1.5">
        <label htmlFor="password" className="text-sm font-medium text-ink">
          Password
        </label>
        <input
          id="password"
          type="password"
          autoComplete="current-password"
          className={field}
          aria-invalid={!!errors.password}
          aria-describedby={errors.password ? "password-error" : undefined}
          {...register("password")}
        />
        {errors.password && (
          <p id="password-error" className="text-sm text-destructive">
            {errors.password.message}
          </p>
        )}
      </div>
      <Button type="submit" disabled={isSubmitting} className="mt-1 h-10 rounded-md bg-forest text-on-forest hover:bg-forest/90">
        {isSubmitting ? "Signing in…" : "Sign in"}
      </Button>
    </form>
  );
}
