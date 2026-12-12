import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    // In development the dashboard runs on Vite's port and the API on 8000; in the image both share 8000.
    proxy: {
      "/api": { target: "http://localhost:8000", ws: true },
      "/extension.zip": { target: "http://localhost:8000" },
    },
  },
});
