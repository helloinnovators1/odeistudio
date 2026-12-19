export type AgentPreferences = {
  textSize: "small" | "default" | "large";
  submitWithCtrlEnter: boolean;
  defaultModel: "provider-default" | "local-first" | "cloud-first";
  newMessages: "steer" | "queue" | "interrupt";
  queuedMessages: "interrupt" | "queue";
  codeBlockWordWrap: boolean;
  usageSummary: "auto" | "always" | "never";
  autocomplete: boolean;
  autoApproveModeTransitions: boolean;
  importThirdPartyConfigs: boolean;
  webSearch: boolean;
  autoAcceptWebSearch: boolean;
  webFetch: boolean;
  waitForMcpAuthentication: boolean;
  syncSkillsForCloudAgents: boolean;
  requireApprovalForTools: boolean;
  requireApprovalForWorkspaceChanges: boolean;
};

export const AGENT_PREFERENCES_KEY = "odei.nexus.agent-preferences.v1";
export const DEFAULT_AGENT_PREFERENCES: AgentPreferences = {
  textSize: "default", submitWithCtrlEnter: false, defaultModel: "provider-default",
  newMessages: "steer", queuedMessages: "interrupt", codeBlockWordWrap: false,
  usageSummary: "auto", autocomplete: false, autoApproveModeTransitions: false,
  importThirdPartyConfigs: false, webSearch: true, autoAcceptWebSearch: false,
  webFetch: true, waitForMcpAuthentication: false, syncSkillsForCloudAgents: false,
  requireApprovalForTools: true, requireApprovalForWorkspaceChanges: true,
};

export function readAgentPreferences(): AgentPreferences {
  try {
    const raw = globalThis.localStorage?.getItem(AGENT_PREFERENCES_KEY);
    if (!raw) return DEFAULT_AGENT_PREFERENCES;
    const value = JSON.parse(raw) as Partial<AgentPreferences>;
    return { ...DEFAULT_AGENT_PREFERENCES, ...value };
  } catch {
    return DEFAULT_AGENT_PREFERENCES;
  }
}

export function saveAgentPreferences(value: AgentPreferences): void {
  try {
    globalThis.localStorage?.setItem(AGENT_PREFERENCES_KEY, JSON.stringify(value));
    if (typeof window !== "undefined") {
      window.dispatchEvent(new CustomEvent("odei:agent-preferences-changed", { detail: value }));
    }
  } catch {
    // The UI remains usable when browser storage is unavailable or full.
  }
}
