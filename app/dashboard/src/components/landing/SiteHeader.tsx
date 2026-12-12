import { useEffect, useState, type CSSProperties, type ReactNode, type Ref } from "react";
import { Brand } from "../ui/BrandMark";
import { buttonClass } from "../ui/Button";
import { DOCS_URL, HOME_URL, REPO_URL, sectionLinks } from "./links";

interface SiteHeaderProps {
  page: "home" | "docs";
  /** What sits on the right on wide screens. */
  wideAction: ReactNode;
  headerRef?: Ref<HTMLElement>;
}

/** The header of the public pages: full links on wide screens, the voice-meter menu below that. */
export function SiteHeader({ page, wideAction, headerRef }: SiteHeaderProps) {
  const [open, setOpen] = useState(false);
  const onHome = page === "home";
  const links: [string, string][] = [...sectionLinks(onHome), ["Docs", DOCS_URL]];

  useEffect(() => {
    if (!open) return;
    const wide = window.matchMedia("(min-width: 1024px)");
    const close = () => setOpen(false);
    const onKey = (event: KeyboardEvent) => event.key === "Escape" && close();
    const onWide = () => wide.matches && close();
    window.addEventListener("keydown", onKey);
    wide.addEventListener("change", onWide);
    return () => {
      window.removeEventListener("keydown", onKey);
      wide.removeEventListener("change", onWide);
    };
  }, [open]);

  return (
    <header ref={headerRef} className="sticky top-0 z-30 border-b border-line bg-ink-0/80 backdrop-blur-md">
      <div className="mx-auto grid h-[68px] max-w-[1200px] grid-cols-[1fr_auto] items-center px-5 sm:px-8 lg:grid-cols-[1fr_auto_1fr]">
        <a href={onHome ? "#top" : HOME_URL} aria-label="LeeView home" className="justify-self-start">
          <Brand size={28} />
        </a>

        <nav aria-label="Site" className="hidden rounded-full border border-line-2 bg-ink-1/80 p-1 lg:flex">
          {links.map(([label, href]) => {
            const current = label === "Docs" && page === "docs";
            return (
              <a
                key={label}
                href={href}
                aria-current={current ? "page" : undefined}
                className={`rounded-full px-4 py-1.5 text-[14px] transition-colors hover:bg-ink-3 hover:text-text-1 ${
                  current ? "bg-ink-3 text-text-1" : "text-text-2"
                }`}
              >
                {label}
              </a>
            );
          })}
        </nav>

        <div className="hidden min-w-0 justify-self-end lg:flex">{wideAction}</div>

        <div className="flex items-center gap-2 justify-self-end lg:hidden">
          {onHome && (
            <a href={DOCS_URL} className={buttonClass("primary", "md")}>
              Get started
            </a>
          )}
          <MeterButton open={open} onToggle={() => setOpen((value) => !value)} />
        </div>
      </div>

      {open && (
        <nav
          id="site-menu"
          aria-label="Menu"
          className="lv-pop absolute inset-x-0 top-full h-[calc(100dvh-100%)] overflow-y-auto border-b border-line bg-ink-0 lg:hidden"
        >
          <ol className="mx-auto flex max-w-[1200px] flex-col px-5 pb-8 pt-3 sm:px-8">
            {links.map(([label, href], i) => (
              <li key={label} className="lv-said border-b border-line last:border-b-0" style={{ "--i": i } as CSSProperties}>
                <a
                  href={href}
                  onClick={() => setOpen(false)}
                  aria-current={label === "Docs" && page === "docs" ? "page" : undefined}
                  className="group flex items-baseline gap-4 py-3.5"
                >
                  <span className="w-6 text-[12px] tabular-nums text-text-3">{String(i + 1).padStart(2, "0")}</span>
                  <span className="font-display text-[28px] leading-tight text-text-1 transition-colors group-hover:text-signal">
                    {label}
                  </span>
                </a>
              </li>
            ))}
            <li className="lv-said pt-5" style={{ "--i": links.length } as CSSProperties}>
              <a href={REPO_URL} className="text-[14px] text-text-2 underline underline-offset-4 hover:text-text-1">
                Source on GitHub
              </a>
            </li>
          </ol>
        </nav>
      )}
    </header>
  );
}

/**
 * The menu button is a small voice meter rather than three lines: four bars of uneven height that talk
 * under the pointer. Open, the outer two fall away and the middle two lean into a cross.
 */
function MeterButton({ open, onToggle }: { open: boolean; onToggle: () => void }) {
  return (
    <button
      type="button"
      onClick={onToggle}
      aria-expanded={open}
      aria-controls="site-menu"
      aria-label={open ? "Close menu" : "Open menu"}
      data-open={open || undefined}
      className="lv-meter grid h-10 w-10 place-items-center rounded-full border border-line-2 bg-ink-1 transition-colors hover:border-white/25 hover:bg-ink-2"
    >
      <span className="lv-meter-bars" aria-hidden="true">
        <span />
        <span />
        <span />
        <span />
      </span>
    </button>
  );
}
