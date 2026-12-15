import { defineConfig } from '@playwright/test';
export default defineConfig({
  testDir: 'tests',
  testMatch: /.*\.spec\.mjs/,
  timeout: 100000,
  workers: 3,
  fullyParallel: true,
  reporter: 'line',
  use: {
    channel: 'msedge',
    headless: true,
    offline: true,
    viewport: { width: 1164, height: 751 },
    colorScheme: 'light',
    locale: 'pt-BR',
    reducedMotion: 'reduce',
  },
});
