import { defineConfig } from '@playwright/test'
export default defineConfig({
  testDir: './tests', testMatch: 'xiaohongshu.spec.js', timeout: 60000, workers: 1,
  use: { baseURL: 'http://127.0.0.1:5173', channel: 'msedge', headless: true },
  webServer: { command: 'node node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5173 --strictPort', url: 'http://127.0.0.1:5173', reuseExistingServer: true, timeout: 60000 },
  outputDir: '../tmp/xhs-tests',
})
