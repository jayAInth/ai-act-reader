import { defineConfig, devices } from "@playwright/test";

// Runs the production build with a stand-in for the AI service (e2e/fake-ai.mjs).
const PORT = Number(process.env.PORT ?? 3101);
const AI = PORT + 1;
const local = {
  LLM_BASE_URL: `http://127.0.0.1:${AI}/v1`,
  LLM_API_KEY: "test",
  LLM_MODEL: "test",
  APP_NAME: "ai-act-reader",
  QUOTA_MEMORY_OK: "1",
  LIMIT_PER_VISITOR: "1000",
  LIMIT_PER_DAY: "1000",
};
const web = (port: number, env: Record<string, string>) => ({
  command: `npx next start -p ${port}`,
  url: `http://localhost:${port}/privacy/`,
  env: { ...local, ...env },
});

export default defineConfig({
  testDir: "e2e",
  fullyParallel: true,
  workers: 4,
  retries: process.env.CI ? 1 : 0,
  use: { baseURL: `http://localhost:${PORT}`, permissions: ["clipboard-read", "clipboard-write"] },
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"] } },
    { name: "phone", use: { ...devices["Pixel 7"], viewport: { width: 360, height: 740 } } },
  ],
  webServer: [
    { command: "node e2e/fake-ai.mjs", port: AI, env: { FAKE_AI_PORT: String(AI) } },
    web(PORT, {}),
    web(PORT + 2, { LIMIT_PER_VISITOR: "1" }),
    web(PORT + 3, { LLM_API_KEY: "" }),
  ],
});
