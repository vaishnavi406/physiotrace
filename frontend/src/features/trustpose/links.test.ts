import { test } from "node:test";
import assert from "node:assert/strict";
import { splitLinks } from "./links.ts";

test("finds a pasted demo video link", () => {
  assert.deepEqual(splitLinks("Watch first: https://www.pexels.com/video/123/. Raise slowly."), [
    { text: "Watch first: " },
    { url: "https://www.pexels.com/video/123/", host: "pexels.com" },
    { text: ". Raise slowly." },
  ]);
});

test("plain text and other schemes stay text", () => {
  assert.deepEqual(splitLinks("Keep the arm straight."), [{ text: "Keep the arm straight." }]);
  assert.deepEqual(splitLinks("javascript:alert(1)"), [{ text: "javascript:alert(1)" }]);
});
