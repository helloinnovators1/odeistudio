"use strict";

const assert = require("node:assert/strict");
const test = require("node:test");
const { terminateTerminalSessions } = require("./workspace-lifecycle.cjs");

test("terminates and clears every terminal when the selected workspace changes", () => {
  const killed = [];
  const sessions = new Map([
    ["one", { kill: () => killed.push("one") }],
    ["two", { kill: () => killed.push("two") }],
  ]);
  assert.deepEqual(terminateTerminalSessions(sessions), { terminated: 2, failures: [] });
  assert.deepEqual(killed.sort(), ["one", "two"]);
  assert.equal(sessions.size, 0);
});

test("clears all terminal sessions even when an individual process cannot be killed", () => {
  const killed = [];
  const sessions = new Map([
    ["failed", { kill: () => { throw new Error("already exited"); } }],
    ["healthy", { kill: () => killed.push("healthy") }],
  ]);
  assert.deepEqual(terminateTerminalSessions(sessions), {
    terminated: 1, failures: ["failed"],
  });
  assert.deepEqual(killed, ["healthy"]);
  assert.equal(sessions.size, 0);
});

test("rejects an invalid terminal-session registry", () => {
  assert.throws(() => terminateTerminalSessions([]), /must be held in a Map/);
});
