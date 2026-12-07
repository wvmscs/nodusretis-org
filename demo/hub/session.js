// SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
// SPDX-License-Identifier: GPL-3.0-or-later
//
// The timing of the visitor's session, apart from the page so that a test runs it with a
// simulated clock (session.test.mjs, `node --test`, no browser, no lab).

/**
 * Plans the warning and the end of a session.
 * seconds: time left; warningSeconds: how long before the end the warning comes;
 * setTimer(fn, ms): the clock (setTimeout in the page); warn(), end(): what happens.
 * Less time left than the warning: the warning comes at once.
 */
export function startSession({ seconds, warningSeconds, setTimer, warn, end }) {
  const left = Math.max(0, seconds) * 1000;
  setTimer(warn, Math.max(0, left - warningSeconds * 1000));
  setTimer(end, left);
}
