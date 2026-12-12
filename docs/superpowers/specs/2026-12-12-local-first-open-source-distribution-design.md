# LeeView: local-first open-source distribution

Date: 2026-12-12. Status: approved by the owner to proceed (reviewed against the code).

## Intent

LeeView is being launched as open source, not as a hosted service. A person
should go from "heard about it" to "running a mock interview" with one Docker
command, their own API keys, and one manual Chrome step (Load unpacked).
There is no account, no sign-in and no cloud database by default. A launch
video will accompany the release.

Why: the owner does not want to run infrastructure. The current setup needs a
Supabase project, SQL migrations, Google OAuth, three `.env` files and three
processes, which makes it unusable for a stranger.

## Goals

- `docker run -p 127.0.0.1:8000:8000 -v leeview-data:/data ghcr.io/<owner>/leeview` starts everything.
- First run: open `http://localhost:8000`, read the setup steps, add keys in Settings, install the extension, interview.
- Interview history, debriefs and analytics keep working, stored locally in SQLite.
- Several LLM providers: NVIDIA NIM, OpenRouter, plus a generic OpenAI-compatible provider (OpenAI, Groq, Ollama and similar).
- A release pipeline that publishes the image and the extension zip on a version tag.
- The existing visual design system is unchanged.

## Non-goals

- Hosting LeeView for others, accounts, multi-user support, billing.
- Chrome Web Store listing (possible after launch).
- Removing the Load unpacked step (Chrome does not allow it outside the store).
- Replacing Deepgram. It stays required for speech-to-text and text-to-speech.
- Splitting the very large `handler.py` and `useInterview.ts` (post-launch).

## Anti-goals

- Deleting the Supabase code, migrations or config. They stay, marked experimental, and are not part of CI.
- Any API key reaching the browser or leaving the data volume unencrypted.
- A container reachable from the network by default.
- Any visual redesign.

## Constraints

- Public repo with no licence today: add one (MIT unless the owner says otherwise).
- The extension is built into static files and talks to a fixed backend address, baked in at build time.
- Windows animations are off on the dev machine, so recording the video needs them on (see memory).
- Commits: small, reversible, no AI attribution lines.

## Approaches considered

Distribution:
1. **Published image on GHCR, run directly (picked).** Like Jenkins. One command, no build on the user's machine. Needs a release workflow.
2. Clone and `docker compose up --build`. Works, but slow and needs git. Kept as the contributor path.
3. Install script or pip package. Fewer prerequisites for some, but Docker already isolates Python and Node, so this adds work for little gain.

Data layer:
1. **SQLite behind a storage interface, Supabase kept as an option (picked).** The backend already goes through about ten functions in `services/supabase_client.py` plus `services/keys.py`, so the seam exists.
2. Delete Supabase. Simplest, but throws away work the owner wants to keep for a future hosted version.
3. Run a local Supabase stack in Docker. Heavy (many containers), defeats one command.

Topology:
1. **One container, one port (picked).** FastAPI serves the built dashboard and the API.
2. Two containers (nginx plus backend). More moving parts, and no benefit locally.

## Design

### Layout (one port, 8000)

```
/                       dashboard home (history); first run with no keys shows a setup prompt
/history, /session/:id  dashboard pages (existing, static build)
/settings               API keys (replaces the keys panel behind login)
/api/...                backend REST (moved from /sessions, /me/keys, /stt/token)
ws /api/ws/interview/:id live interview
/extension.zip          built extension
```

Everything not under `/api` and not a file falls through to the dashboard's `index.html`.

### Storage

- `STORAGE=sqlite` (default) or `supabase`. A small interface covers what `supabase_client.py` and `keys.py` do today: create and update session, transcript, code snapshots, state transitions, debrief, resume state, turn metrics, usage, and key storage.
- SQLite file at `/data/leeview.db`. Schema created on startup; a version table for future migrations.
- The dashboard in local mode reads through `/api` (it queries Supabase directly today). The history page keeps the same shape as the `history_page` RPC.
- Key encryption: Fernet, with a secret generated on first run and stored in `/data`. `KEY_ENCRYPTION_KEY` env var overrides it.
- No authentication in local mode. Safety comes from binding to localhost. The README states this plainly, and says not to expose the port.
- The DB constraint `provider IN ('nvidia_nim','openrouter','deepgram')` becomes a list that includes the new provider.

### Providers

Add `openai_compatible` with base URL, key and model fields in Settings. It reuses the existing chat-completions streaming code. The builder must verify the parameter differences on OpenAI's newer models (`max_completion_tokens`, restricted `temperature`) and handle them. Fallback order and the 60s cooldown are unchanged. The OpenRouter default model (`llama-3.2-3b-instruct:free`) is too weak and should be replaced with a sensible default.

### Landing page and first-run prompt

- The existing Login page (`app/dashboard/src/pages/Login.tsx`) is repurposed as the public landing page. Same design system. The Google sign-in button and Supabase calls are removed from it.
- Content: what LeeView does, the current feature list, setup steps (the `docker run` command, adding keys in Settings, downloading and loading the extension, starting an interview on a LeetCode page), a slot for the launch video, and a line that LeeView is not affiliated with LeetCode.
- **Local container:** `/` opens the dashboard directly. Users running it already know the product. With no keys saved, the dashboard shows a first-run prompt: add keys in Settings, plus the `/extension.zip` link and Load-unpacked steps.
- **Public link:** the landing page alone is built with a second Vite mode (`landing`) and deployed to GitHub Pages by a workflow on pushes to `master`. It has no dashboard behind it, its extension link points to the GitHub Release zip, and the build sets a base path for the Pages URL.
- Sign-in code stays in the repo for Supabase mode only. If it cannot be removed cleanly, it is left in place and unused.

### Extension

- Remove the auth bridge content script and the localhost:5173 match from the manifest in the default build.
- Add a "server address" field to the popup (default `http://localhost:8000`) stored in `chrome.storage.local`, replacing the build-time URL. Host permissions must allow the chosen address (optional host permission requested when it changes).
- Calls `/api/...`. The Deepgram token endpoint stays, so the key never reaches the browser.
- The zip is built in the Docker build and copied into the image.

### Build and release pipeline

- `ci.yml` on pull requests and pushes: backend `pytest`, extension `npm test` and `npm run build`, dashboard `npm run build`. Free on a public repo.
- `release.yml` on tags `v*`: multi-stage Docker build (Node builds dashboard and extension, Python image serves them), pushed to `ghcr.io/<owner>/leeview` tagged with the version and `latest`, for amd64 and arm64. It also attaches the extension zip to the GitHub Release.
- GHCR is free for public images. The package is made public once, by hand, after the first publish.
- `pages.yml` on pushes to `master`: builds the `landing` mode and publishes it to GitHub Pages (enable Pages once, Source: GitHub Actions).
- Nothing is published from a feature branch. Releases and Pages only run from `master` or version tags.
- `docker-compose.yml` is provided for contributors (`docker compose up --build`).

### Testing

- Existing suites stay green (backend 121, extension 34).
- Storage interface: one shared contract test run against SQLite (and Supabase when configured).
- API prefix, static serving and SPA fallback get tests.
- A fresh-machine run of the published image is the final acceptance test: one command, keys entered, one real interview with a debrief saved.

### Reviewer fixes and calls (added after code cross-check)

Auth and config (backend):
- Local mode uses a constant user id `"local"`. `auth.py` and `config.py` stop requiring Supabase settings at import; Supabase config is only read when `STORAGE=supabase`.
- The storage interface drops the `user_jwt` parameters. `/api` routes and the WebSocket accept requests with no token in local mode; `?token=` is optional.
- Health moves to `/api/health` (the popup calls it).

Extension:
- Removing `authBridge` is not enough. `useAuth.ts` and `background.ts` get a no-auth mode so the overlay never shows "sign in".
- Server address: the default stays `http://localhost:8000` and works with no prompt. A custom address is an advanced popup field, backed by `optional_host_permissions` and a `chrome.permissions.request` from a user gesture. `config.ts` constants become runtime values read from storage.
- Unverified risk: LeetCode's CSP `connect-src` may block content-script fetches to the server. Verify early; if blocked, route REST calls through the background worker.

Dashboard:
- Data layer: `/api/sessions` returns the same row shape as the current Supabase `select` (sessions with debriefs, transcript and snapshots) plus a history-page endpoint matching `history_page`, so pages and `lib/insights.ts` need little change. `api.ts` uses relative `/api`. Supabase imports are removed from the default build (`Avatar`, `format.ts`, `useAuth`).
- Routes: keep `/dashboard`, `/analytics`, `/history`, `/session/:id`; `/profile` stays the keys/settings page with a `/settings` redirect. `/` redirects to `/dashboard` locally. The SPA fallback excludes `/api`, `/health` and `/extension.zip`; unknown `/api/*` returns JSON 404; static mounts are registered last.
- Landing build needs Vite `base` and router `basename` set to the Pages path, plus a `404.html` copy for deep links. Removing `AuthProvider` touches `App.tsx`, `AppShell` and `Profile`.

Storage and keys:
- SQLite: WAL mode, `busy_timeout`, and writes serialized through one lock or a short-lived connection per call, since the handler calls it from threads.
- `keys.py` is reworked behind the interface. Fernet secret is auto-generated into `/data` when no env var is set. `openai_compatible` also needs base URL and model; these go in a small settings table next to the encrypted key.
- `PROVIDERS` and the dashboard `Provider` type gain `openai_compatible`.

Owner questions, settled as my calls:
- Supabase mode stays in the tree and is not guaranteed to work at launch; no contract tests against a live Supabase, SQLite tests only.
- Licence: MIT. Image: `ghcr.io/devams23/leeview` (owner taken from the repo remote).
- Image platforms: amd64 and arm64 (QEMU), accepting a slow release build.

## What is left to the builder

- Exact table layout for SQLite, as long as the dashboard's history, session detail and analytics keep working.
- Route names for the dashboard pages beyond those listed.
- How the settings form is laid out (follow existing components).
- Handling of the OpenAI model parameter differences.
- Order of work. Suggested: licence and merge the three pending backend commits, storage interface plus SQLite, `/api` prefix and dashboard data layer, front page and removal of login, OpenAI-compatible provider, extension server-address field, Docker and workflows, README, fresh-clone test. The launch video comes after the feature freeze.

## Open items for the owner

- None blocking. Licence, image owner and Supabase scope are settled above as calls and can be changed later.
