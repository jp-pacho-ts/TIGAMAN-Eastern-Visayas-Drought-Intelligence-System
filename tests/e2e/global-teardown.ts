import { execFileSync } from "node:child_process";
import { API_DIR, testDbEnv } from "./support/env";

/** Leave tigaman_test empty again: the API pytest suite requires no application tables. */
export default function globalTeardown() {
  execFileSync("uv", ["run", "python", "-m", "alembic", "downgrade", "base"], {
    cwd: API_DIR,
    env: testDbEnv(),
    stdio: "inherit",
    shell: process.platform === "win32",
  });
}
