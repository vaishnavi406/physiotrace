import test from "node:test";
import assert from "node:assert/strict";
import { isTrusted, summarize, UNCLEAR_REASON } from "./summary.ts";

test("a session summary counts every rep and flags the Unclear ones", () => {
  const summary = summarize([
    { trusted: true, rom: 81.4 },
    { trusted: false, rom: 97.2 },
    { trusted: true, rom: 79.6 },
  ]);
  assert.deepEqual(summary, { reps: 3, trusted: 2, unclear: 1, roms: [81, 97, 80] });
});

test("a rep without a trust flag or ROM is never Trusted", () => {
  assert.equal(isTrusted({ trusted: null, rom: 80 }), false);
  assert.equal(isTrusted({ trusted: true, rom: null }), false);
  assert.deepEqual(summarize([]), { reps: 0, trusted: 0, unclear: 0, roms: [] });
});

test("the Unclear hint names both common causes: framing and light", () => {
  assert.equal(UNCLEAR_REASON, "Tracking was unclear. Make sure your whole body is visible and the room is well lit.");
});
