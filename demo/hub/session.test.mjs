// SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
// SPDX-License-Identifier: GPL-3.0-or-later
//
// The session's timing with a simulated clock: node --test demo/hub/session.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { startSession } from "./session.js";

// A clock that runs the timers in order up to a given time.
function clock() {
  const timers = [];
  const happened = [];
  return {
    setTimer: (fn, ms) => timers.push({ fn, ms }),
    runUntil(ms) {
      timers.sort((a, b) => a.ms - b.ms);
      while (timers.length && timers[0].ms <= ms) timers.shift().fn();
    },
    happened,
  };
}

function session(seconds) {
  const c = clock();
  startSession({
    seconds,
    warningSeconds: 30,
    setTimer: c.setTimer,
    warn: () => c.happened.push("warn"),
    end: () => c.happened.push("end"),
  });
  return c;
}

test("warning 30 s before the end, then the end", () => {
  const c = session(300);
  c.runUntil(269_999);
  assert.deepEqual(c.happened, []);
  c.runUntil(270_000);
  assert.deepEqual(c.happened, ["warn"]);
  c.runUntil(299_999);
  assert.deepEqual(c.happened, ["warn"]);
  c.runUntil(300_000);
  assert.deepEqual(c.happened, ["warn", "end"]);
});

test("less than 30 s left: warning at once, end on time", () => {
  const c = session(10);
  c.runUntil(0);
  assert.deepEqual(c.happened, ["warn"]);
  c.runUntil(10_000);
  assert.deepEqual(c.happened, ["warn", "end"]);
});

test("time already over: warning and end at once", () => {
  const c = session(-5);
  c.runUntil(0);
  assert.deepEqual(c.happened, ["warn", "end"]);
});
