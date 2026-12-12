import { useEffect, useRef, useState, type Ref } from "react";
import { createPortal } from "react-dom";
import { between, easeInOut, FLIGHT_MS, nextDocked, type Box } from "./dock";
import { DOCS_URL } from "./links";

const SIZES = {
  hero: { link: "h-[52px] gap-4 pl-6 pr-1.5 text-[15px]", chip: "h-10 w-10" },
  dock: { link: "h-11 gap-3 pl-5 pr-1 text-[14px]", chip: "h-9 w-9" },
} as const;

interface CtaButtonProps {
  size: keyof typeof SIZES;
  className?: string;
  ref?: Ref<HTMLAnchorElement>;
}

/** The one call to action: a signal-orange pill with its arrow in a dark chip. */
export function CtaButton({ size, className = "", ref }: CtaButtonProps) {
  const s = SIZES[size];
  return (
    <a
      ref={ref}
      href={DOCS_URL}
      className={`group inline-flex items-center whitespace-nowrap rounded-card bg-signal font-medium text-signal-ink transition-colors hover:bg-signal-hover ${s.link} ${className}`}
    >
      Set up LeeView
      <span className={`grid place-items-center rounded-btn bg-ink-0 text-signal transition-transform duration-200 group-hover:translate-x-0.5 ${s.chip}`}>
        <svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true">
          <path d="M6 3l5 5-5 5" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </span>
    </a>
  );
}

const WIDE = "(min-width: 1024px)";
const STILL = "(prefers-reduced-motion: reduce)";

function boxOf(el: Element): Box {
  const r = el.getBoundingClientRect();
  return { left: r.left, top: r.top, width: r.width, height: r.height };
}

/**
 * On wide screens there is one call to action. It sits in the hero; once the hero scrolls it up to the
 * header it slides into the header's right corner, and slides back down once the hero has room for it.
 * During the slide both real buttons are hidden and a copy (the ghost) travels between them, measured every
 * frame so it lands in the right place even while the page is still scrolling. With reduced motion the
 * button fades into its new place instead.
 */
export function useDockingCta() {
  const headerRef = useRef<HTMLElement>(null);
  const heroRef = useRef<HTMLAnchorElement>(null);
  const dockRef = useRef<HTMLAnchorElement>(null);
  const ghostRef = useRef<HTMLDivElement>(null);
  const [docked, setDocked] = useState(false);
  const fadeIn = useRef(false);

  useEffect(() => {
    const wide = window.matchMedia(WIDE);
    const still = window.matchMedia(STILL);
    const root = document.documentElement;
    let isDocked = false;
    let flight: { start: number; from: () => Box; to: () => Box; natural: { width: number; height: number } } | null = null;
    let last: Box | null = null;
    let flightFrame = 0;
    let checkFrame = 0;

    function land() {
      flight = null;
      last = null;
      delete root.dataset.ctaFlying;
      if (ghostRef.current) ghostRef.current.style.visibility = "hidden";
    }

    function draw(now: number) {
      const ghost = ghostRef.current;
      if (!flight || !ghost) return land();
      const t = Math.min(1, (now - flight.start) / FLIGHT_MS);
      const box = between(flight.from(), flight.to(), easeInOut(t));
      last = box;
      const { width, height } = flight.natural;
      ghost.style.transform = `translate(${box.left}px, ${box.top}px) scale(${box.width / width}, ${box.height / height})`;
      ghost.style.visibility = "visible";
      if (t < 1) flightFrame = requestAnimationFrame(draw);
      else land();
    }

    function fly(toDock: boolean) {
      const hero = heroRef.current;
      const dock = dockRef.current;
      if (!hero || !dock || !ghostRef.current) return;
      cancelAnimationFrame(flightFrame);
      const source = toDock ? hero : dock;
      const target = toDock ? dock : hero;
      // Turning round mid-slide starts from wherever the ghost is now.
      const frozen = last;
      flight = {
        start: performance.now(),
        from: frozen ? () => frozen : () => boxOf(source),
        to: () => boxOf(target),
        natural: { width: hero.offsetWidth, height: hero.offsetHeight },
      };
      root.dataset.ctaFlying = "";
      draw(flight.start);
    }

    function check(initial: boolean) {
      const hero = heroRef.current;
      const header = headerRef.current;
      if (!hero || !header) return;
      const want = wide.matches && nextDocked(hero.getBoundingClientRect().top, header.getBoundingClientRect().bottom, isDocked);
      if (want === isDocked) return;
      isDocked = want;
      fadeIn.current = false;
      if (initial || !wide.matches) {
        cancelAnimationFrame(flightFrame);
        land();
      } else if (still.matches) {
        fadeIn.current = true;
      } else {
        fly(want);
      }
      setDocked(want);
    }

    const onScroll = () => {
      cancelAnimationFrame(checkFrame);
      checkFrame = requestAnimationFrame(() => check(false));
    };
    const onWide = () => check(false);

    check(true);
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    wide.addEventListener("change", onWide);
    return () => {
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
      wide.removeEventListener("change", onWide);
      cancelAnimationFrame(flightFrame);
      cancelAnimationFrame(checkFrame);
      land();
    };
  }, []);

  // Reduced motion: no travel, the button just fades in where it now lives.
  useEffect(() => {
    if (!fadeIn.current) return;
    fadeIn.current = false;
    (docked ? dockRef.current : heroRef.current)?.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 220, easing: "ease-out" });
  }, [docked]);

  const ghost = createPortal(
    <div
      ref={ghostRef}
      aria-hidden="true"
      inert
      className="pointer-events-none fixed left-0 top-0 z-50 origin-top-left [visibility:hidden]"
    >
      <CtaButton size="hero" className="shadow-[0_18px_40px_rgba(0,0,0,0.45)]" />
    </div>,
    document.body
  );

  return { docked, headerRef, heroRef, dockRef, ghost };
}
