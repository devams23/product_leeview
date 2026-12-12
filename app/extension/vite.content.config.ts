import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig(() => {
  return {
    plugins: [react()],
    build: {
      // Inline font files as data URIs so the content script has no network dependency for fonts.
      assetsInlineLimit: 1_000_000,
      rollupOptions: {
        input: "src/content/main.tsx",
        output: {
          entryFileNames: "content.js",
          format: "iife",
        },
      },
      outDir: "dist",
      emptyOutDir: true,
    },
  };
});
