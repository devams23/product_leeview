# Supabase mode (experimental)

LeeView runs on SQLite by default, with one local user and no sign-in. The backend can also store
accounts, sessions and keys in a Supabase project. That mode is kept for a possible hosted version.
It is **not tested in CI and not supported at launch**.

## What works

Set these in the backend environment:

```bash
STORAGE=supabase
SUPABASE_URL=...
SUPABASE_SERVICE_ROLE_KEY=...
SUPABASE_ANON_KEY=...
SUPABASE_JWT_SECRET=...
KEY_ENCRYPTION_KEY=...        # required in this mode; no secret is generated
CORS_ORIGINS=https://your-dashboard.example,https://leetcode.com
ALLOWED_HOSTS=api.your-domain.example
```

The server refuses to start if any Supabase value is missing. Apply every file in
`supabase/migrations/` in order to the project first.

In this mode, every `/api` route and the interview WebSocket need a Supabase user token
(`Authorization: Bearer <jwt>`, or `?token=` on the socket). Requests without one get a 401.

## What does not

- **The dashboard has no sign-in.** The Google sign-in flow and the Supabase client were removed from
  the dashboard for the local-first launch, so it cannot get a token. A hosted version has to bring
  sign-in back. The removed code is in git history, before the commits
  "Dashboard: sessions and keys come from the local /api" and "Dashboard: no sign-in on a local install".
- **The extension sends no token.** It shows "This server needs a sign-in" when a server answers
  with a 401.
- **Per-user OpenAI-compatible settings** (base URL and model) go in a `user_settings` table
  (`user_id`, `name`, `value`, unique on `user_id` + `name`). No migration creates it yet.
