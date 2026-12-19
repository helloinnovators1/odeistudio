import { afterEach, describe, expect, it } from "vitest";
import {
  AGENT_PREFERENCES_KEY,
  DEFAULT_AGENT_PREFERENCES,
  readAgentPreferences,
  saveAgentPreferences,
} from "./agent-preferences";

const originalStorage = globalThis.localStorage;

afterEach(() => {
  Object.defineProperty(globalThis, "localStorage", {
    configurable: true, value: originalStorage,
  });
});

describe("NEXUS agent preferences", () => {
  it("returns secure defaults when no preferences are stored", () => {
    Object.defineProperty(globalThis, "localStorage", {
      configurable: true,
      value: { getItem: () => null, setItem: () => undefined },
    });
    expect(readAgentPreferences()).toEqual(DEFAULT_AGENT_PREFERENCES);
    expect(DEFAULT_AGENT_PREFERENCES.autoApproveModeTransitions).toBe(false);
    expect(DEFAULT_AGENT_PREFERENCES.requireApprovalForTools).toBe(true);
    expect(DEFAULT_AGENT_PREFERENCES.requireApprovalForWorkspaceChanges).toBe(true);
  });

  it("merges stored preferences with defaults for forward compatibility", () => {
    Object.defineProperty(globalThis, "localStorage", {
      configurable: true,
      value: { getItem: (key: string) => key === AGENT_PREFERENCES_KEY
        ? JSON.stringify({ textSize: "large", webSearch: false }) : null },
    });
    expect(readAgentPreferences()).toMatchObject({
      textSize: "large", webSearch: false,
      requireApprovalForTools: true,
      requireApprovalForWorkspaceChanges: true,
    });
  });

  it("fails safely when browser storage is unavailable or malformed", () => {
    Object.defineProperty(globalThis, "localStorage", {
      configurable: true,
      value: { getItem: () => "{not-json" },
    });
    expect(readAgentPreferences()).toEqual(DEFAULT_AGENT_PREFERENCES);
    Object.defineProperty(globalThis, "localStorage", {
      configurable: true,
      value: { getItem: () => { throw new Error("blocked"); } },
    });
    expect(readAgentPreferences()).toEqual(DEFAULT_AGENT_PREFERENCES);
  });

  it("does not throw when preference persistence is unavailable", () => {
    Object.defineProperty(globalThis, "localStorage", {
      configurable: true,
      value: { setItem: () => { throw new Error("quota"); } },
    });
    expect(() => saveAgentPreferences(DEFAULT_AGENT_PREFERENCES)).not.toThrow();
  });
});
