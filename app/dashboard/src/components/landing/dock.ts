// The hero's call to action moves into the header once it reaches the header, and back once there is room.
// Pure helpers, kept apart from React so they can be tested without a browser.

/** The button docks when its slot comes this close to the header's bottom edge (px). */
export const DOCK_GAP = 8;
/** It goes back to the hero only once its slot is this far below the header (px), so it never flickers at the line. */
export const UNDOCK_GAP = 40;
/** How long the slide between the two places takes (ms). */
export const FLIGHT_MS = 620;

export interface Box {
  left: number;
  top: number;
  width: number;
  height: number;
}

/** Whether the button belongs in the header, given where the hero slot is now and where it was. */
export function nextDocked(slotTop: number, headerBottom: number, docked: boolean): boolean {
  return slotTop < headerBottom + (docked ? UNDOCK_GAP : DOCK_GAP);
}

/** Slow start, slow finish: the button glides rather than jumps. */
export function easeInOut(t: number): number {
  const x = Math.min(1, Math.max(0, t));
  return x < 0.5 ? 4 * x * x * x : 1 - (-2 * x + 2) ** 3 / 2;
}

/** The box at progress t (0..1, already eased) between two boxes. */
export function between(from: Box, to: Box, t: number): Box {
  const mix = (a: number, b: number) => a + (b - a) * t;
  return {
    left: mix(from.left, to.left),
    top: mix(from.top, to.top),
    width: mix(from.width, to.width),
    height: mix(from.height, to.height),
  };
}
