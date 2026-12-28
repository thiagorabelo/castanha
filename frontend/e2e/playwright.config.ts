import { defineConfig, devices } from '@playwright/test';

// E2E and accessibility checks run against the full Compose stack (quickstart, "Rodar os testes").
// Tests tagged @a11y also run axe-core (see e2e/a11y.ts).
const baseURL = process.env['E2E_BASE_URL'] ?? 'http://localhost:8080';

export default defineConfig({
  testDir: '.',
  testMatch: '**/*.spec.ts',
  fullyParallel: true,
  // The longest journey takes 27 s with axe in two widths (it took 18 s with one).
  timeout: 60_000,
  forbidOnly: !!process.env['CI'],
  retries: process.env['CI'] ? 1 : 0,
  reporter: [['list'], ['html', { open: 'never', outputFolder: '../playwright-report' }]],
  use: {
    baseURL,
    locale: 'pt-BR',
    trace: 'retain-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
});
