import assert from "node:assert/strict";
import { test } from "node:test";
import { between, DOCK_GAP, easeInOut, nextDocked, UNDOCK_GAP } from "../src/components/landing/dock.ts";

const HEADER = 68;

test("the button stays in the hero while its slot is clear of the header", () => {
  assert.equal(nextDocked(HEADER + DOCK_GAP + 1, HEADER, false), false);
});

test("the button docks once its slot reaches the header", () => {
  assert.equal(nextDocked(HEADER + DOCK_GAP - 1, HEADER, false), true);
  assert.equal(nextDocked(-200, HEADER, false), true);
});

test("a docked button stays docked just below the line, so it does not flicker", () => {
  assert.equal(nextDocked(HEADER + DOCK_GAP + 10, HEADER, true), true);
});

test("a docked button returns once there is room in the hero", () => {
  assert.equal(nextDocked(HEADER + UNDOCK_GAP, HEADER, true), false);
});

test("the slide starts slow, passes the middle at half, and ends exactly", () => {
  assert.equal(easeInOut(0), 0);
  assert.equal(easeInOut(0.5), 0.5);
  assert.equal(easeInOut(1), 1);
  assert.ok(easeInOut(0.1) < 0.1);
  assert.equal(easeInOut(2), 1);
});

test("between gives the start box, the end box, and the midpoint", () => {
  const from = { left: 400, top: 500, width: 190, height: 52 };
  const to = { left: 1000, top: 12, width: 170, height: 44 };
  assert.deepEqual(between(from, to, 0), from);
  assert.deepEqual(between(from, to, 1), to);
  assert.deepEqual(between(from, to, 0.5), { left: 700, top: 256, width: 180, height: 48 });
});
