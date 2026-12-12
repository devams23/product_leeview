# CLAUDE.md

Guidance for Claude Code when working in this repository.

## What this is

LeeView turns any LeetCode problem page into a live, voice-driven AI mock interview. A Chrome extension injects an overlay on `leetcode.com/problems/*`, streams the candidate's voice to Deepgram for speech-to-text, sends each utterance plus the current editor code to a FastAPI backend over a WebSocket, and plays the interviewer's streamed TTS reply. When the interview ends the backend generates a scored debrief, saved to the local database and shown in a React dashboard.

It is open source and local-first: users run one Docker container (`ghcr.io/devams23/leeview`) on `127.0.0.1:8000`, enter their own API keys in the dashboard's Settings, and load the extension unpacked. There is no sign-in; data lives in SQLite in the `/data` volume.

## Repository Layout

- `app/extension/` — Chrome extension (Manifest V3, React 19 + TypeScript, Vite). Built into `app/extension/dist/`.
- `app/backend/` — FastAPI orchestrator: interview state machine, LLM calls (NVIDIA NIM / OpenRouter / OpenAI-compatible / mock), Deepgram TTS, debrief engine, storage (`storage/`: SQLite by default, Supabase experimental).
- `app/dashboard/` — React + Vite + Tailwind web app: interview history, session detail, analytics, Settings (API keys). `landing.html` / `src/pages/Landing.tsx` is the public landing page, built separately for GitHub Pages.
- `supabase/migrations/` — SQL schema and RLS policies for the experimental Supabase mode (`docs/self-hosting-supabase.md`).
- `Dockerfile`, `docker-compose.yml` — the single image: builds the dashboard and extension, serves everything from the backend on port 8000.
- `.github/workflows/` — `ci.yml` (PRs and master), `release.yml` (`v*` tags: GHCR image for amd64/arm64 plus `leeview-extension.zip` on the Release), `pages.yml` (master: landing page to GitHub Pages under `/product_leeview/`).
- `docs/` — launch checklist, product plan (`saas-plan.md`) and design specs / implementation plans under `docs/superpowers/`.
- `tests/e2e/` — end-to-end interview test (Python).

## Commands

### Whole app

- `docker compose up --build` — builds the image from source and serves `http://localhost:8000`.

### Extension (`app/extension`)

- `npm run build` — type-checks, then runs four Vite builds (content script, dashboard marker, editor bridge, popup + background) into `dist/` and copies `manifest.json`.
- `npm test` — unit tests via `node --experimental-strip-types --test tests/*.test.ts` (Node 22+). Tests only cover pure modules (no Vite env, no DOM).
- Load `app/extension/dist/` (not the source folder) with **Load unpacked** at `chrome://extensions/`; rebuild and click reload after changes.
- Nothing is baked in at build time. The server address is chosen in the popup (stored in `chrome.storage.local`, default `http://localhost:8000`, see `src/serverAddress.ts`).

### Backend (`app/backend`)

- `pip install -e ".[dev]"` then `uvicorn main:app --reload --port 8000` from `app/backend/src` (set `DATA_DIR=./data` outside Docker).
- `pytest` (config in `pyproject.toml`, `pythonpath = src`). `LLM_PROVIDER=mock` gives canned replies for offline UI work.
- All routes are under `/api` (`/api/health`, `/api/sessions`, `/api/me/keys`, `/api/stt/token`, `/api/ws/interview/{id}`). When `FRONTEND_DIR` / `EXTENSION_ZIP` are set, `static_files.py` also serves the dashboard SPA at `/` and the zip at `/extension.zip`.
- `STORAGE=sqlite` (default) means local mode: `auth.py` returns the constant user `local` and needs no token. The key-encryption secret is generated into `DATA_DIR/secret.key` unless `KEY_ENCRYPTION_KEY` is set.
- With no auth in local mode, `request_guard.py` and `main.py` keep other websites out: `CORS_ORIGINS` defaults to `https://leetcode.com`, `ALLOWED_HOSTS` (Host header) to `localhost,127.0.0.1`, and the interview WebSocket refuses origins other than LeetCode, `chrome-extension://` and the server's own. Never set `CORS_ORIGINS=*` for a local server.

### Dashboard (`app/dashboard`)

- `npm run dev` (port 5173, proxies `/api` to `localhost:8000`), `npm run build` (into `dist/`, served by the image).
- `npm run build:landing` — the public pages only, into `dist-landing/`: the landing page (`landing.html`) at `/` and the setup guide (`docs.html`, `src/pages/Docs.tsx`) at `docs/`; `LANDING_BASE` sets the base path.
- `npm test` — unit tests for pure modules (`tests/*.test.ts`, Node 22+), such as the hero button's docking rule in `src/components/landing/dock.ts`.

## Extension Architecture

Four separately bundled scripts, wired up in `manifest.json`:

- `content.js` (`src/content/main.tsx`) — IIFE injected on LeetCode problem pages. Mounts the React overlay in an open shadow root, with fonts inlined as data URIs because LeetCode's CSP blocks font fetches. `useInterview.ts` owns the whole voice pipeline: mic → `MediaRecorder` → Deepgram STT with a short-lived token from `/api/stt/token` (Flux first, Nova-3 fallback, `services/fluxStt.ts` / `deepgramStt.ts`) → backend WebSocket (`services/websocket.ts`) → PCM playback through Web Audio. Every async step checks a generation counter so a reset can't revive a torn-down interview.
- `editorBridge.js` — runs in the page's MAIN world to read `window.monaco` (content scripts can't see it) and answers over `postMessage`. Falls back to LeetCode's IndexedDB, then to visible DOM lines (`utils/domScraper.ts`).
- `dashboardMarker.js` — injected on `localhost:8000` / `127.0.0.1:8000`. Only sets `data-leeview-extension="installed"` on the page so the dashboard stops offering the download.
- `background.js` — MV3 service worker. Opens dashboard pages on the chosen server (`OPEN_DASHBOARD`).

`useAuth()` returns a fixed local user; sign-in UI was removed. A custom server address gets its host permission through `optional_host_permissions` when it is saved in the popup.

## Known Pre-release Issues

- Supabase mode is untested and the dashboard / extension have no sign-in for it (`docs/self-hosting-supabase.md`).
- The extension is loaded unpacked; there is no Chrome Web Store listing yet.
