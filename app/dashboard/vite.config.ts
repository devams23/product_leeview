import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

const RELEASE_ZIP = "https://github.com/devams23/product_leeview/releases/latest/download/leeview-extension.zip";

export default defineConfig(({ mode }) => {
  // `vite build --mode landing` builds only the public page, for GitHub Pages under LANDING_BASE.
  if (mode === "landing") {
    return {
      plugins: [react()],
      base: process.env.LANDING_BASE || "/",
      define: {
        "import.meta.env.VITE_EXTENSION_URL": JSON.stringify(process.env.VITE_EXTENSION_URL || RELEASE_ZIP),
      },
      build: {
        outDir: "dist-landing",
        emptyOutDir: true,
        rollupOptions: { input: { landing: "landing.html", docs: "docs.html" } },
      },
    };
  }

  return {
    plugins: [react()],
    server: {
      // In development the dashboard runs on Vite's port and the API on 8000; in the image both share 8000.
      proxy: {
        "/api": { target: "http://localhost:8000", ws: true },
        "/extension.zip": { target: "http://localhost:8000" },
      },
    },
  };
});
