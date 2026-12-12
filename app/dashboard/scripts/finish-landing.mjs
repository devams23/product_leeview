// After `vite build --mode landing`: serve the page as index.html, and as 404.html so GitHub Pages
// shows it for any unknown path too. The setup guide moves to docs/index.html, so it is served at docs/.
import { copyFileSync, mkdirSync, renameSync } from "node:fs";
import { join } from "node:path";

const out = join(import.meta.dirname, "..", "dist-landing");
renameSync(join(out, "landing.html"), join(out, "index.html"));
copyFileSync(join(out, "index.html"), join(out, "404.html"));
mkdirSync(join(out, "docs"), { recursive: true });
renameSync(join(out, "docs.html"), join(out, "docs", "index.html"));
console.log("dist-landing: index.html, 404.html and docs/index.html ready");
