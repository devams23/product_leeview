import { useExtensionInstalled } from "../hooks/useExtensionInstalled";
import { buttonClass } from "./ui/Button";

/** The extension zip: served by the local install, or a release download on the public page. */
export const EXTENSION_URL: string = import.meta.env.VITE_EXTENSION_URL || "/extension.zip";

/** The download button, or a note that the extension is already in this browser. */
export function ExtensionAction() {
  const installed = useExtensionInstalled();

  if (installed) {
    return (
      <p className="inline-flex h-11 items-center gap-2 text-[15px] text-text-1">
        <svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true" className="text-signal">
          <path d="M3.5 8.5l3 3 6-7" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
        Added to Chrome
      </p>
    );
  }

  return (
    <a href={EXTENSION_URL} download className={buttonClass("primary", "md", "w-fit")}>
      Download the extension
    </a>
  );
}
