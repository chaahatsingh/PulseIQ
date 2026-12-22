import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  // Docker on macOS doesn't forward file-change events, so poll for hot reload.
  server: { host: true, port: 5173, watch: { usePolling: true } },
});
