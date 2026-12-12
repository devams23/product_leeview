import { useCallback, useEffect, useState, type FormEvent } from "react";
import { createRoot } from "react-dom/client";
// Latin subsets only, declared as @font-face so the popup bundle stays small.
import hankenLatin from "@fontsource-variable/hanken-grotesk/files/hanken-grotesk-latin-wght-normal.woff2";
import "@fontsource/jetbrains-mono/latin-400.css";
import "@fontsource/jetbrains-mono/latin-500.css";
import "./popup.css";
import { DEFAULT_SERVER_URL, getServerUrl, normalizeServerAddress, setServerUrl } from "../serverAddress";
import { BrandMark } from "../components/BrandMark";

const fontStyle = document.createElement("style");
fontStyle.textContent = [
  `@font-face{font-family:'Hanken Grotesk Variable';font-style:normal;font-display:swap;font-weight:100 900;src:url(${hankenLatin}) format('woff2');}`,
].join("\n");
document.head.appendChild(fontStyle);

type Health = "checking" | "online" | "offline";

/** Opens a dashboard page through the background worker, which owns tab handling. */
function openDashboardPath(path: string) {
  try {
    chrome.runtime.sendMessage({ type: "OPEN_DASHBOARD", path });
  } catch {
    // Extension context invalidated; nothing to do.
  }
}

function useServer(): [string | null, (url: string) => void] {
  const [server, setServer] = useState<string | null>(null);
  useEffect(() => {
    void getServerUrl().then(setServer);
  }, []);
  return [server, setServer];
}

function useServerHealth(server: string | null): Health {
  const [health, setHealth] = useState<Health>("checking");

  useEffect(() => {
    if (!server) return;
    let alive = true;
    setHealth("checking");
    fetch(`${server}/api/health`)
      .then((res) => {
        if (alive) setHealth(res.ok ? "online" : "offline");
      })
      .catch(() => {
        if (alive) setHealth("offline");
      });
    return () => {
      alive = false;
    };
  }, [server]);

  return health;
}

/** Chrome only lets the extension reach the default address until the user allows another one. */
function requestAccess(url: string): Promise<boolean> {
  if (url === DEFAULT_SERVER_URL) return Promise.resolve(true);
  return chrome.permissions.request({ origins: [`${url}/*`] }).catch(() => false);
}

function ServerAddress({ server, onSaved }: { server: string; onSaved: (url: string) => void }) {
  const [draft, setDraft] = useState(server);
  const [message, setMessage] = useState<string | null>(null);

  const save = useCallback(
    (event: FormEvent) => {
      event.preventDefault();
      const url = normalizeServerAddress(draft);
      if (!url) {
        setMessage("Enter an address like localhost:8000.");
        return;
      }
      // The permission prompt must start inside the click, before anything else is awaited.
      void requestAccess(url).then(async (granted) => {
        if (!granted) {
          setMessage("Chrome needs your permission to reach that address.");
          return;
        }
        await setServerUrl(url);
        setDraft(url);
        setMessage(null);
        onSaved(url);
      });
    },
    [draft, onSaved],
  );

  return (
    <details className="pop-advanced">
      <summary>Advanced: server address</summary>
      <form className="pop-form" onSubmit={save}>
        <label className="pop-label" htmlFor="server-address">
          Where LeeView runs
        </label>
        <div className="pop-row">
          <input
            id="server-address"
            className="pop-input"
            type="text"
            inputMode="url"
            spellCheck={false}
            autoComplete="off"
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            placeholder={DEFAULT_SERVER_URL}
          />
          <button type="submit" className="pop-btn pop-btn--ghost pop-btn--fit">
            Save
          </button>
        </div>
        {message ? (
          <p className="pop-hint pop-hint--error" role="alert">
            {message}
          </p>
        ) : (
          <p className="pop-hint">The default is {DEFAULT_SERVER_URL}.</p>
        )}
      </form>
    </details>
  );
}

function Popup() {
  const [server, setServer] = useServer();
  const health = useServerHealth(server);

  return (
    <main className="pop">
      <header className="pop-head">
        <div className="pop-brand">
          <BrandMark className="pop-mark" />
          <span className="pop-wordmark">LeeView</span>
        </div>
        {health === "offline" ? (
          <span className="pop-status" role="status">
            <span className="pop-status-dot" aria-hidden="true" />
            Offline
          </span>
        ) : null}
      </header>

      {server === null ? null : (
        <section className="pop-card">
          {health === "offline" ? (
            <p className="pop-hint">
              LeeView isn't running at {server}. Start it with Docker, then open this again.
            </p>
          ) : (
            <p className="pop-hint">Open a LeetCode problem to start an interview.</p>
          )}
          <button type="button" className="pop-btn pop-btn--primary" onClick={() => openDashboardPath("/dashboard")}>
            Open dashboard
          </button>
          <ServerAddress key={server} server={server} onSaved={setServer} />
        </section>
      )}
    </main>
  );
}

const root = document.getElementById("root");
if (root) createRoot(root).render(<Popup />);
