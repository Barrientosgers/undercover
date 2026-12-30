import { tmpdir } from "node:os";
import { join } from "node:path";
import { defineConfig } from "@playwright/test";

// Their own ports and database, so the tests never touch your claims.
const env = {
  UNDERCOVER_DB: join(tmpdir(), "undercover-e2e.db"),
  API_URL: "http://127.0.0.1:8100",
};

export default defineConfig({
  testDir: "e2e",
  outputDir: "e2e/test-results",
  reporter: "list",
  use: { baseURL: "http://localhost:5174" },
  webServer: [
    {
      command:
        "uv run -m backend.seed && uv run -m uvicorn backend.main:app --port 8100",
      url: "http://127.0.0.1:8100/api/health",
      env,
    },
    {
      command: "npx vite dashboard --port 5174 --strictPort",
      url: "http://localhost:5174",
      env,
    },
  ],
});
