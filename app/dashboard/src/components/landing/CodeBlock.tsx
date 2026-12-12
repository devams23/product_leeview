import { useEffect, useRef, useState } from "react";
import { groups } from "./commandGroups";

/** A command to paste. It wraps instead of scrolling sideways, so it fits a phone; Copy takes the exact text. */
export function CodeBlock({ code, className = "" }: { code: string; className?: string }) {
  const [copied, setCopied] = useState(false);
  const timer = useRef<number | undefined>(undefined);

  useEffect(() => () => window.clearTimeout(timer.current), []);

  async function copy() {
    try {
      await navigator.clipboard.writeText(code);
    } catch {
      return; // No clipboard access: the text is still there to select.
    }
    setCopied(true);
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => setCopied(false), 1600);
  }

  return (
    <div className={`relative min-w-0 rounded-btn border border-line-2 bg-ink-0 ${className}`}>
      <pre className="whitespace-pre-wrap py-3 pl-3.5 pr-[76px] font-mono text-[12.5px] leading-relaxed text-text-1 [overflow-wrap:anywhere]">
        <code>
          {code.split("\n").map((line, i) => (
            <span key={i}>
              {i > 0 && "\n"}
              {groups(line).map((group, j) => (
                <span key={j}>
                  {j > 0 && " "}
                  <span className="whitespace-nowrap">{group}</span>
                </span>
              ))}
            </span>
          ))}
        </code>
      </pre>
      <button
        type="button"
        onClick={copy}
        className={`absolute right-1.5 top-1.5 h-8 rounded-chip px-3 text-[12px] font-medium transition-colors ${
          copied ? "text-signal" : "text-text-2 hover:bg-ink-3 hover:text-text-1"
        }`}
      >
        {copied ? "Copied" : "Copy"}
      </button>
      <span className="sr-only" aria-live="polite">
        {copied ? "Copied to the clipboard" : ""}
      </span>
    </div>
  );
}
