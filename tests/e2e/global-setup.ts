import { execFileSync } from "node:child_process";
import { relative, resolve } from "node:path";
import { API_DIR, testDbEnv } from "./support/env";

/** Fresh test DB per run: migrate down and up, seed demo data, add the e2e users. Never touches the main DB. */
export default function globalSetup() {
  const env = testDbEnv();
  const py = (...args: string[]) =>
    execFileSync("uv", ["run", "python", ...args], { cwd: API_DIR, env, stdio: "inherit", shell: process.platform === "win32" });
  py("-m", "alembic", "downgrade", "base");
  py("-m", "alembic", "upgrade", "head");
  py("-m", "app.seed");
  // Relative: shell mode on Windows splits absolute paths that contain spaces.
  py(relative(API_DIR, resolve(__dirname, "support/seed_users.py")));
}
