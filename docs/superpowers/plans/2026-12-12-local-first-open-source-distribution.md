# Local-first open-source distribution Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One `docker run` starts LeeView (dashboard + backend + SQLite) on port 8000 with no login; the public landing page deploys separately to GitHub Pages.

**Architecture:** A storage interface (`SqliteStore` default, `SupabaseStore` kept) replaces direct Supabase calls. FastAPI serves the API under `/api`, the built dashboard as static files with SPA fallback, and `/extension.zip`. The dashboard and extension talk to `/api` with no auth in local mode.

**Tech Stack:** FastAPI, sqlite3 (stdlib), cryptography Fernet, React 19 + Vite + Tailwind, Chrome MV3, Docker, GitHub Actions, GHCR.

**Spec:** `docs/superpowers/specs/2026-12-12-local-first-open-source-distribution-design.md`

## Global Constraints

- Port 8000 only; container publishes `127.0.0.1:8000:8000`; data volume at `/data`; DB file `/data/leeview.db`.
- API under `/api/...`; WebSocket `/api/ws/interview/{session_id}`; health `/api/health`; extension zip `/extension.zip`.
- Local user id is the constant `"local"`; no token required in local mode.
- `STORAGE=sqlite` (default) or `supabase`. Supabase code, migrations and config stay in the repo; no Supabase CI.
- Providers: `nvidia_nim`, `openrouter`, `openai_compatible`, `deepgram`.
- Image `ghcr.io/devams23/leeview`, amd64 + arm64. Licence MIT.
- Design system unchanged (reuse existing Tailwind tokens/components).
- Commits: one small reversible change each, no AI attribution lines. **Do not push anywhere.** Work stays on branch `launch/local-first-distribution`.
- Existing tests stay green (backend 121, extension 34). Backend tests: `D:/PROJECTS/leeview/app/backend/.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider` from `app/backend`.

## Review Focus

- Two threads write to SQLite at once (transcript + metrics) → no "database is locked" error.
- Unknown `/api/*` path → JSON 404, not the dashboard HTML.
- Deep link `/session/abc` on the container → dashboard, not 404.
- Fresh volume with no keys → clear `MissingKeysError` message, not a 500.
- Restart mid-interview → `load_resume_state` rebuilds from SQLite.

---

### Task 1: Licence

**Files:** Create `LICENSE`.

- [ ] **Step 1:** Add MIT licence text, holder "Devam", year 2026. Reference it in `README.md` later (Task 12).
- [ ] **Step 2: Commit** `Add MIT licence`.

(The 3 unmerged backend commits are already in this branch, which was cut from `ui/pointer-cursor`; no merge step needed.)

### Task 2: Storage interface and SQLite store

**Files:**
- Create: `app/backend/src/storage/__init__.py`, `base.py`, `sqlite_store.py`, `supabase_store.py`
- Test: `app/backend/tests/test_storage_sqlite.py`

**Interfaces — Produces:**
- `class Store(Protocol)` with methods (no `user_jwt` arg): `create_session(user_id: str, problem_slug: str, problem_title: str, **fields) -> dict`, `update_session(session_id: str, **fields) -> None`, `get_session(session_id: str) -> dict | None`, `log_transcript(session_id, speaker, text, state_at_time) -> None`, `save_code_snapshot(session_id, code, language) -> None`, `log_state_transition(session_id, from_state, to_state, triggered_by) -> None`, `save_debrief(session_id, debrief_data: dict) -> None`, `load_resume_state(session_id) -> dict`, `save_turn_metrics(session_id, row: dict) -> None`, `upsert_session_usage(session_id, row: dict) -> None`, `list_sessions(user_id, limit, offset, filters) -> dict` (same shape as the `history_page` RPC), `get_session_full(user_id, session_id) -> dict | None` (row with `debriefs`, `transcript_logs`, `code_snapshots` lists, the shape of the current Supabase `select`), `get_key_rows(user_id) -> list[dict]`, `put_key_row(user_id, provider, ciphertext, last4)`, `delete_key_row(user_id, provider)`, `get_setting(user_id, name) -> str | None`, `put_setting(user_id, name, value)`.
- `get_store() -> Store` in `storage/__init__.py`, chosen by `settings.storage`, cached.
- Match the exact column names and return shapes of `services/supabase_client.py` (read it and `supabase/migrations/*.sql` first).

- [ ] **Step 1: Write failing tests** in `test_storage_sqlite.py` using a tmp-path DB: `test_create_and_get_session`, `test_transcript_and_snapshot_roundtrip`, `test_load_resume_state_matches_supabase_shape`, `test_save_debrief_then_full_session_contains_it`, `test_list_sessions_paginates`, `test_key_rows_crud`, `test_concurrent_writes_do_not_lock` (8 threads × 50 `log_transcript` calls, no exception).
- [ ] **Step 2: Run** `pytest tests/test_storage_sqlite.py` → FAIL (module missing).
- [ ] **Step 3: Implement `SqliteStore(path: str)`**: schema created on init plus a `schema_version` table; `PRAGMA journal_mode=WAL`, `busy_timeout=5000`; one short-lived connection per call guarded by a `threading.Lock` for writes. `SupabaseStore` wraps the existing `services/supabase_client.py` and `keys.py` DB access, taking `user_jwt` from a per-request context; mark experimental.
- [ ] **Step 4: Run tests** → PASS.
- [ ] **Step 5: Commit** `Backend: storage interface with a SQLite store`.

### Task 3: Settings and local auth

**Files:**
- Modify: `app/backend/src/config.py`, `app/backend/src/auth.py`
- Test: `app/backend/tests/test_local_auth.py`

**Interfaces — Produces:** `Settings.storage: Literal["sqlite","supabase"] = "sqlite"`, `Settings.data_dir: str = "/data"` (env `DATA_DIR`), Supabase fields optional (required only when `storage == "supabase"`, validated by a model validator). `auth.get_current_user` returns `TokenPayload(sub="local")` in local mode with no header; `verify_jwt` and `SUPABASE_JWT_SECRET` are only touched in supabase mode (lazy).

- [ ] **Step 1: Tests:** `test_settings_load_without_supabase_env`, `test_current_user_is_local_without_token`, `test_supabase_mode_requires_supabase_env` (raises ValidationError).
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement; remove the import-time `SUPABASE_JWT_SECRET` raise. **Step 4:** Run full backend suite → PASS.
- [ ] **Step 5: Commit** `Backend: Supabase settings and JWT auth only apply in supabase mode`.

### Task 4: Keys on the store, auto-generated secret, provider settings

**Files:**
- Modify: `app/backend/src/services/keys.py`
- Test: `app/backend/tests/test_keys.py` (extend)

**Interfaces — Produces:** `PROVIDERS = ("nvidia_nim","openrouter","openai_compatible","deepgram")`; `save_provider_settings(user_id, provider, base_url: str, model: str)` and `get_provider_settings(user_id, provider) -> dict`; `_fernet()` uses `KEY_ENCRYPTION_KEY` if set, else reads or creates `{data_dir}/secret.key` (file mode 0600 where supported). `key_status`, `save_key`, `delete_key`, `load_user_keys` go through `get_store()`.

- [ ] **Step 1: Tests:** `test_secret_generated_once_and_reused` (two `_fernet()` calls decrypt each other's output across a fresh import), `test_env_secret_overrides_file`, `test_openai_compatible_settings_roundtrip`, existing key tests pass with the SQLite store.
- [ ] **Step 2:** FAIL. **Step 3:** Implement; `validate_key("openai_compatible", ...)` only checks non-empty (real validation is a live call in Task 6). **Step 4:** PASS.
- [ ] **Step 5: Commit** `Backend: keys use the store and a generated local secret`.

### Task 5: Handler and routes on the store, `/api` prefix, static serving

**Files:**
- Modify: `app/backend/src/main.py`, `app/backend/src/websocket/handler.py`
- Create: `app/backend/src/static_files.py` (`mount_frontend(app, dashboard_dir: str, extension_zip: str)`)
- Test: `app/backend/tests/test_api_prefix.py`, `app/backend/tests/test_static_serving.py`; fix existing tests' fakes.

**Interfaces — Produces routes:** `GET /api/health`, `GET /api/me/keys`, `PUT/DELETE /api/me/keys/{provider}`, `PUT /api/me/providers/{provider}` (base_url, model), `POST /api/stt/token`, `POST /api/sessions`, `GET /api/sessions` (history page), `GET /api/sessions/{id}` (full row), `WS /api/ws/interview/{session_id}` (token optional in local mode). Handler calls `get_store()` instead of `supabase_client`.

- [ ] **Step 1: Tests:** `test_health_under_api`, `test_old_unprefixed_routes_gone`, `test_unknown_api_path_returns_json_404`, `test_spa_fallback_serves_index_for_deep_link` (`/session/abc`), `test_extension_zip_served`, `test_ws_connects_without_token_in_local_mode`, `test_session_full_row_shape`.
- [ ] **Step 2:** FAIL. **Step 3:** Implement; `mount_frontend` is registered last, excludes `/api` and `/extension.zip`, and is a no-op when `dashboard_dir` is missing (so dev and tests still work). Redirect `/` is handled client-side (Task 8). **Step 4:** Full suite PASS.
- [ ] **Step 5: Commit** (two commits: routes under `/api`; static serving).

### Task 6: OpenAI-compatible provider

**Files:**
- Create: `app/backend/src/services/llm/openai_compatible.py`
- Modify: `services/llm/factory.py`, `.env.example`
- Test: `app/backend/tests/test_openai_compatible.py`

**Interfaces — Produces:** `OpenAICompatibleProvider(base_url: str, api_key: str, model: str)` implementing the same base class as `nvidia_nim.py`. Sends `max_completion_tokens` for model names starting `o1`, `o3`, `o4`, `gpt-5`, else `max_tokens`; omits `temperature` for those same prefixes. Added to the fallback chain after the other configured providers; `ResolvedKeys.missing()` still requires deepgram plus at least one LLM provider.

- [ ] **Step 1: Tests** (httpx mock transport): `test_payload_uses_max_completion_tokens_for_reasoning_models`, `test_payload_omits_temperature_for_gpt5`, `test_streams_chunks_like_nim`, `test_factory_includes_provider_when_configured`.
- [ ] **Step 2:** FAIL. **Step 3:** Implement by reusing NIM's streaming and error mapping (`KEY_REJECTED` on 401). Raise the OpenRouter default model in `config.py` to a mid-tier instruct model and note it in `.env.example`. **Step 4:** PASS.
- [ ] **Step 5: Commit** `Backend: generic OpenAI-compatible LLM provider`.

### Task 7: Dashboard data layer on `/api`, remove sign-in

**Files:**
- Modify: `app/dashboard/src/services/api.ts`, `hooks/useInterviews.ts`, `useSession.ts`, `useHistoryPage.ts`, `components/ApiKeys.tsx`, `components/layout/*`, `App.tsx`, `main.tsx`, `pages/Profile.tsx`
- Delete from default build: `services/supabase.ts`, `hooks/useAuth.tsx` (replace with a stub `useLocalUser()` returning `{ id: "local", name: "You" }`).
- Test: `app/dashboard/src/lib/*.test.ts` only if a test runner exists; otherwise rely on `npm run build` and the smoke test in Task 13.

**Interfaces — Consumes:** Task 5 routes. **Produces:** `api.get<T>(path)` using relative `/api` base (`VITE_BACKEND_URL` empty by default; dev proxy to `localhost:8000` in `vite.config.ts`); `Provider` type includes `openai_compatible`; `ApiKeys.tsx` shows base URL and model inputs for it.

- [ ] **Step 1:** Replace every direct Supabase query with `api.get("/sessions...")` returning the same row shape. **Step 2:** Remove `AuthProvider`, route guards, and Avatar's Supabase import. **Step 3:** `npm run build` → success with no `@supabase/supabase-js` in the default bundle. **Step 4: Commit** (split: data hooks; remove auth).

### Task 8: Routes, first-run prompt, landing build

**Files:**
- Modify: `app/dashboard/src/App.tsx`, `pages/Overview.tsx`, `pages/Login.tsx` → move to `pages/Landing.tsx`, `vite.config.ts`, `package.json`
- Create: `components/FirstRunPrompt.tsx`, `src/landing.tsx` (entry for landing mode), `landing.html`

**Interfaces — Produces:** `/` redirects to `/dashboard`; `/settings` redirects to `/profile`; `Overview` shows `FirstRunPrompt` when `GET /api/me/keys` shows no deepgram key or no LLM key, with the Settings link, the `/extension.zip` link and Load-unpacked steps. `npm run build:landing` = `vite build --mode landing` producing `dist-landing/` with `base` from env `LANDING_BASE` and `404.html` copied from `index.html`. `Landing.tsx` has the feature list, the `docker run` steps, a video slot, a not-affiliated-with-LeetCode line; its extension link points to the GitHub Releases latest zip.

- [ ] **Step 1:** Move Login.tsx styling to `Landing.tsx`; delete sign-in logic. **Step 2:** Add first-run prompt. **Step 3:** Landing build mode and verify `LANDING_BASE=/product_leeview/ npm run build:landing` loads assets under that base (open `dist-landing/index.html` and check asset URLs). **Step 4:** `npm run build` still passes. **Step 5: Commit** (split: routes + prompt; landing build).

### Task 9: Extension no-auth mode and runtime server address

**Files:**
- Modify: `app/extension/manifest.json`, `src/config.ts`, `src/background.ts`, `src/content/useAuth.ts`, `src/services/{websocket,sttToken}.ts`, `src/popup/main.tsx`, `vite.config*.ts`
- Remove from manifest/build: `authBridge` content script and its Vite build
- Test: `app/extension/tests/serverAddress.test.ts`

**Interfaces — Produces:** pure module `src/serverAddress.ts`: `normalizeServerAddress(input: string): string | null` (accepts `host:port` or full URL, returns `http(s)://host:port` with no trailing slash, `null` if invalid), `toWsUrl(httpUrl: string): string`. `getServerUrl(): Promise<string>` reads `chrome.storage.local.serverUrl`, default `http://localhost:8000`. REST calls use `${server}/api/...`, WS uses `${ws}/api/ws/interview/...` with no token. `useAuth` returns a signed-in local user without messaging the background. `manifest.json`: `optional_host_permissions: ["http://*/*","https://*/*"]`; remove localhost:5173 match.

- [ ] **Step 1: Tests:** `localhost:8000 → http://localhost:8000`, `http://127.0.0.1:9000/ → http://127.0.0.1:9000`, `https://x.y → https://x.y`, `"" → null`, `"ftp://x" → null`, `toWsUrl("https://x.y") === "wss://x.y"`.
- [ ] **Step 2:** FAIL. **Step 3:** Implement; popup gets an "Advanced: server address" field that calls `chrome.permissions.request` on save for a non-default origin. **Step 4:** `npm test` (34 + new) and `npm run build` PASS.
- [ ] **Step 5: Verify (manual, record result):** load `dist/` in Chrome on a LeetCode problem page and confirm the page's CSP does not block fetches to `http://localhost:8000/api/health`. If blocked, route REST calls through the background worker via `chrome.runtime.sendMessage` and add that as a follow-up commit.
- [ ] **Step 6: Commit** (split: serverAddress module; no-auth mode; manifest).

### Task 10: Dockerfile and compose

**Files:** Create `Dockerfile`, `docker-compose.yml`, `.dockerignore`.

**Interfaces — Produces:** multi-stage build: (1) node stage builds dashboard (`npm run build`) and extension (`npm run build`, then zips `dist/` to `extension.zip`); (2) python stage installs the backend, copies `dashboard/dist` to `/app/frontend`, the zip to `/app/extension.zip`; `ENV DATA_DIR=/data STORAGE=sqlite`; `VOLUME /data`; `EXPOSE 8000`; runs `uvicorn main:app --host 0.0.0.0 --port 8000` as a non-root user owning `/data`. Compose maps `127.0.0.1:8000:8000` and a named volume.

- [ ] **Step 1:** Write files. **Step 2:** If Docker is installed: `docker build -t leeview:dev .` and `docker run --rm -p 127.0.0.1:8000:8000 -v leeview-test:/data leeview:dev`; check `curl localhost:8000/api/health`, `/` HTML, `/session/x` HTML, `/extension.zip` is a zip. If Docker is not installed, say so in the final report and skip. **Step 3: Commit** `Docker: single-container image and compose file`.

### Task 11: GitHub workflows

**Files:** Create `.github/workflows/ci.yml`, `release.yml`, `pages.yml`.

- `ci.yml` on `pull_request` and push to `master`: backend `pip install -e ".[dev]" && pytest`, extension `npm ci && npm test && npm run build`, dashboard `npm ci && npm run build`.
- `release.yml` on tags `v*`: QEMU + buildx, login to GHCR with `GITHUB_TOKEN` (`packages: write`), build and push `ghcr.io/devams23/leeview` tags `{version}` and `latest` for `linux/amd64,linux/arm64`, then attach `extension.zip` to the GitHub Release.
- `pages.yml` on push to `master`: `LANDING_BASE=/product_leeview/ npm run build:landing`, upload with `actions/upload-pages-artifact`, deploy with `actions/deploy-pages` (`pages: write`, `id-token: write`).

- [ ] **Step 1:** Write the three files. **Step 2:** Validate YAML parses (`python -c "import yaml,glob; [yaml.safe_load(open(f)) for f in glob.glob('.github/workflows/*.yml')]"`). **Step 3: Commit** (one per workflow). Nothing is pushed, so none of them run yet.

### Task 12: Docs

**Files:** Modify `README.md`, `CLAUDE.md`, `.env.example` files; create `docs/self-hosting-supabase.md` (short note: experimental, how `STORAGE=supabase` works).

- [ ] **Step 1:** README: what it is, 3-step quick start (`docker run …`, open `http://localhost:8000` and add keys in Settings, download `extension.zip`/load unpacked), providers table, "do not expose the port" warning, contributor path (`docker compose up --build`), licence, not-affiliated note. **Step 2:** Update CLAUDE.md layout, commands and the stale "Known Pre-release Issues" (Deepgram key no longer baked in). **Step 3: Commit** (split README; CLAUDE.md).

### Task 13: Verification

- [ ] Run backend and extension test suites and both dashboard builds; all green.
- [ ] If Docker is available, run the container from Task 10 and check, through the API, the first-run key flow: `PUT /api/me/keys/deepgram` stores, `GET /api/me/keys` shows masked, restart the container, keys and a created session persist.
- [ ] Report anything not verified (real Deepgram/LLM interview, Chrome CSP check, multi-arch build, workflows, Pages) in the final summary. Do not push.

---

## Self-review notes

- Spec coverage: licence (1), storage/SQLite/concurrency (2), no-auth (3), keys + secret + provider fields (4), `/api`, static, SPA, zip, health (5), OpenAI provider (6), dashboard data layer and removed sign-in (7), routes, first-run prompt, landing/Pages build (8), extension no-auth + server address + CSP risk (9), Docker (10), CI/release/Pages (11), docs (12), verification (13).
- `Store` method names are used consistently in Tasks 2, 4 and 5.
- Largest risk is Task 7 (many files); do it as split commits.
