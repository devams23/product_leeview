# Launch checklist

## Must do before launch

- [ ] **Rotate the Deepgram key.** Older extension builds baked it into `dist/content.js`, so treat it as public. Create a new key in the Deepgram console and delete the old one.
- [ ] **Merge to master.** CI runs on the pull request. After the merge, `pages.yml` builds the landing page.
- [ ] **Turn on GitHub Pages.** Repository Settings → Pages → Source: **GitHub Actions**. Then run the "Landing page" workflow once (or push to master). The page is served at `https://devams23.github.io/product_leeview/`.
- [ ] **Tag the first release.** `git tag v0.1.0 && git push origin v0.1.0`. `release.yml` pushes `ghcr.io/devams23/leeview:0.1.0` and `:latest` (amd64 and arm64) and attaches `leeview-extension.zip` to the release.
- [ ] **Make the image public.** The first push to GHCR creates a private package. Open it under your GitHub profile → Packages → leeview → Package settings, set visibility to **Public**, and link it to the repository.
- [ ] **Try the README from scratch** on a clean machine: `docker run`, keys in Settings, load the zip from the release, one full interview, and check that Chrome's local network prompt matches the README.

## Should do soon after

- [ ] **Chrome Web Store** listing, so users skip Load unpacked: screenshots, a privacy policy (microphone audio goes to Deepgram with the user's key, transcripts and code stay in the local database), and a justification for the microphone and host permissions.
- [ ] **Key check on save:** make one cheap test call when a key is saved, so a typo shows up in Settings rather than when the interview starts.
- [ ] Split the dashboard bundle (Vite warns that it is over 500 kB).

## Hosted version (later)

See [self-hosting-supabase.md](self-hosting-supabase.md). A hosted version needs sign-in back in the dashboard and extension, rate limits on `/api/sessions`, `/api/stt/token` and `/api/me/keys`, the JWT moved out of the WebSocket URL, and `CORS_ORIGINS` set to the real origins.
