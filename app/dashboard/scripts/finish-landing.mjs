// After `vite build --mode landing`: serve the page as index.html, and as 404.html so GitHub Pages
// shows it for any unknown path too.
import { copyFileSync, renameSync } from "node:fs";
import { join } from "node:path";

const out = join(import.meta.dirname, "..", "dist-landing");
renameSync(join(out, "landing.html"), join(out, "index.html"));
copyFileSync(join(out, "index.html"), join(out, "404.html"));
console.log("dist-landing: index.html and 404.html ready");
