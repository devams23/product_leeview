// Where the LeeView server runs. One address serves the dashboard and the API (under /api).
// Pure apart from getServerUrl/setServerUrl, so the tests can import it without a browser.

export const DEFAULT_SERVER_URL = "http://localhost:8000";
export const SERVER_URL_KEY = "serverUrl";

/**
 * "localhost:8000" or "https://host/" → "http(s)://host[:port]" with no trailing slash.
 * Null for anything that is not an http or https address.
 */
export function normalizeServerAddress(input: string): string | null {
  const text = input.trim();
  if (!text) return null;
  const withScheme = /^[a-z][a-z0-9+.-]*:\/\//i.test(text) ? text : `http://${text}`;
  let url: URL;
  try {
    url = new URL(withScheme);
  } catch {
    return null;
  }
  if (url.protocol !== "http:" && url.protocol !== "https:") return null;
  if (!url.hostname) return null;
  return url.origin;
}

/** http → ws, https → wss. */
export function toWsUrl(httpUrl: string): string {
  return httpUrl.replace(/^http/, "ws");
}

/** The saved server address, or the local Docker default. */
export async function getServerUrl(): Promise<string> {
  try {
    const stored = await chrome.storage.local.get(SERVER_URL_KEY);
    const value = stored[SERVER_URL_KEY];
    return (typeof value === "string" && normalizeServerAddress(value)) || DEFAULT_SERVER_URL;
  } catch {
    return DEFAULT_SERVER_URL;
  }
}

export async function setServerUrl(url: string): Promise<void> {
  if (url === DEFAULT_SERVER_URL) {
    await chrome.storage.local.remove(SERVER_URL_KEY);
  } else {
    await chrome.storage.local.set({ [SERVER_URL_KEY]: url });
  }
}
