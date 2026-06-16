import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import path from "node:path";

// Web dev server on :5182 (fake-site owns :5173). /api + /health proxy to the
// read-only FastAPI app on :8011, so the browser only talks to one origin.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: { alias: { "@": path.resolve(__dirname, "src") } },
  server: {
    port: 5182,
    proxy: {
      "/api": "http://127.0.0.1:8011",
      "/health": "http://127.0.0.1:8011",
    },
  },
});
