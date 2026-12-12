import { initialOf } from "../../lib/format";

/** A round initial standing in for the person using this install. */
export function Avatar({ name, size = 32 }: { name: string; size?: number }) {
  return (
    <span
      className="grid shrink-0 place-items-center rounded-full bg-ai-soft font-display text-ai"
      style={{ width: size, height: size, fontSize: Math.round(size * 0.45) }}
    >
      {initialOf(name)}
    </span>
  );
}
