"use strict";

function terminateTerminalSessions(terminals) {
  if (!(terminals instanceof Map)) {
    throw new TypeError("Terminal sessions must be held in a Map");
  }
  let terminated = 0;
  const failures = [];
  for (const [id, terminal] of terminals) {
    try {
      terminal.kill();
      terminated += 1;
    } catch {
      failures.push(id);
    } finally {
      terminals.delete(id);
    }
  }
  return { terminated, failures };
}

module.exports = { terminateTerminalSessions };
