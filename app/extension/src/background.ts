import { getServerUrl } from "./serverAddress";

/** Dashboard paths only: "/profile", never "//other.host" or a full URL. */
function safeDashboardPath(path: unknown): string {
  return typeof path === "string" && /^\/(?!\/)[\w\-./?=&#%]*$/.test(path) ? path : "/";
}

// The dashboard is served by the same LeeView server as the API, at the address set in the popup.
chrome.runtime.onMessage.addListener((message, sender) => {
  // Messages from other extensions or web pages are never accepted.
  if (sender.id !== chrome.runtime.id || !message || typeof message !== "object") return;

  if (message.type === "OPEN_DASHBOARD") {
    void getServerUrl().then((server) =>
      chrome.tabs.create({ url: `${server}${safeDashboardPath(message.path)}` }).catch(() => {}),
    );
  }
});
