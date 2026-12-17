import { useEffect, useState } from "react";
import "./agent-settings.css";

export type AgentPreferences = {
  textSize: "small" | "default" | "large";
  submitWithCtrlEnter: boolean;
  defaultModel: string;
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

const STORAGE_KEY = "odei.nexus.agent-preferences.v1";
const defaults: AgentPreferences = {
  textSize: "default", submitWithCtrlEnter: false, defaultModel: "provider-default",
  newMessages: "steer", queuedMessages: "interrupt", codeBlockWordWrap: false,
  usageSummary: "auto", autocomplete: true, autoApproveModeTransitions: false,
  importThirdPartyConfigs: false, webSearch: true, autoAcceptWebSearch: false,
  webFetch: true, waitForMcpAuthentication: true, syncSkillsForCloudAgents: false,
  requireApprovalForTools: true, requireApprovalForWorkspaceChanges: true,
};

function readPreferences(): AgentPreferences {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return defaults;
    const parsed = JSON.parse(raw) as Partial<AgentPreferences>;
    return { ...defaults, ...parsed };
  } catch { return defaults; }
}

export default function AgentSettingsPanel() {
  const [preferences, setPreferences] = useState<AgentPreferences>(readPreferences);
  const [saved, setSaved] = useState(true);

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(preferences));
    window.dispatchEvent(new CustomEvent("odei:agent-preferences-changed", { detail: preferences }));
    setSaved(true);
  }, [preferences]);

  function update<K extends keyof AgentPreferences>(key: K, value: AgentPreferences[K]) {
    setSaved(false);
    setPreferences(current => ({ ...current, [key]: value }));
  }

  function toggle(key: "submitWithCtrlEnter" | "codeBlockWordWrap" | "autocomplete" | "autoApproveModeTransitions" | "importThirdPartyConfigs" | "webSearch" | "autoAcceptWebSearch" | "webFetch" | "waitForMcpAuthentication" | "syncSkillsForCloudAgents" | "requireApprovalForTools" | "requireApprovalForWorkspaceChanges", label: string, description: string) {
    const checked = Boolean(preferences[key]);
    return <div className="agent-setting-row" key={key}>
      <div className="agent-setting-copy"><label htmlFor={key}>{label}</label><p>{description}</p></div>
      <button id={key} type="button" role="switch" aria-checked={checked} className={checked ? "agent-switch is-on" : "agent-switch"} onClick={() => update(key, !checked)}><span /></button>
    </div>;
  }

  return <div className="agent-settings">
    <div className="agent-settings-heading"><div><h2>Agent preferences</h2><p>Configure how NEXUS conversations, tools and approvals behave.</p></div><span className="agent-save-state">{saved ? "Saved in this browser" : "Saving…"}</span></div>
    <section className="agent-settings-section"><h3>Conversation</h3>
      <div className="agent-setting-row"><div className="agent-setting-copy"><label htmlFor="agent-text-size">Text size</label><p>Adjust conversation text size.</p></div><select id="agent-text-size" value={preferences.textSize} onChange={e => update("textSize", e.target.value as AgentPreferences["textSize"])}><option value="small">Small</option><option value="default">Default</option><option value="large">Large</option></select></div>
      {toggle("submitWithCtrlEnter", "Submit with Ctrl + Enter", "Ctrl + Enter submits; Enter inserts a new line.")}
      <div className="agent-setting-row"><div className="agent-setting-copy"><label htmlFor="agent-default-model">Default model</label><p>Preferred model for new agent conversations. Availability depends on configured providers.</p></div><select id="agent-default-model" value={preferences.defaultModel} onChange={e => update("defaultModel", e.target.value)}><option value="provider-default">Provider default</option><option value="local-first">Local first</option><option value="cloud-first">Cloud first</option></select></div>
      <div className="agent-setting-row"><div className="agent-setting-copy"><label htmlFor="agent-new-messages">New messages</label><p>How messages sent while the agent is working are handled.</p></div><select id="agent-new-messages" value={preferences.newMessages} onChange={e => update("newMessages", e.target.value as AgentPreferences["newMessages"])}><option value="steer">Steer current task</option><option value="queue">Add to queue</option><option value="interrupt">Interrupt current task</option></select></div>
      <div className="agent-setting-row"><div className="agent-setting-copy"><label htmlFor="agent-queued-messages">Messages sent from queue</label><p>Behavior when a queued message is submitted manually.</p></div><select id="agent-queued-messages" value={preferences.queuedMessages} onChange={e => update("queuedMessages", e.target.value as AgentPreferences["queuedMessages"])}><option value="interrupt">Interrupt current task</option><option value="queue">Keep in queue</option></select></div>
      {toggle("codeBlockWordWrap", "Code block word wrap", "Wrap long lines in Agent conversation code blocks.")}
      <div className="agent-setting-row"><div className="agent-setting-copy"><label htmlFor="agent-usage-summary">Usage summary</label><p>When to show usage information at the bottom of the chat pane.</p></div><select id="agent-usage-summary" value={preferences.usageSummary} onChange={e => update("usageSummary", e.target.value as AgentPreferences["usageSummary"])}><option value="auto">Auto</option><option value="always">Always</option><option value="never">Never</option></select></div>
      {toggle("autocomplete", "Agent autocomplete", "Show contextual suggestions while prompting Agent.")}
      {toggle("autoApproveModeTransitions", "Auto-approve mode transitions", "Allow transitions between Ask, Plan, Debug and Agent without asking.")}
    </section>
    <section className="agent-settings-section"><h3>Third-party imports</h3>
      {toggle("importThirdPartyConfigs", "Include third-party plugins, skills and configs", "Import agent configurations from other tools. Imported tools remain subject to ODEI permissions.")}
    </section>
    <section className="agent-settings-section"><h3>Context and tools</h3>
      {toggle("webSearch", "Web search tool", "Allow the agent to search the web for relevant information.")}
      {toggle("autoAcceptWebSearch", "Auto-accept web search", "Skip individual approval for web searches.")}
      {toggle("webFetch", "Web fetch tool", "Allow the agent to retrieve content from URLs.")}
      {toggle("waitForMcpAuthentication", "Wait for MCP authentication", "Keep the agent waiting while an MCP connection requires sign-in.")}
      {toggle("syncSkillsForCloudAgents", "Sync skills for cloud agents", "Allow eligible local skills to be synchronized to cloud-agent workspaces.")}
    </section>
    <section className="agent-settings-section"><h3>Execution and approvals</h3>
      {toggle("requireApprovalForTools", "Require approval before tool execution", "Keep tool execution gated until an authorized approval is recorded.")}
      {toggle("requireApprovalForWorkspaceChanges", "Require approval for workspace changes", "Require review before proposed file changes can be applied.")}
      <p className="agent-settings-notice">Security boundary: these preferences are saved locally for the current browser. Tool permissions and approvals must also be enforced by the NEXUS API; changing a switch here does not grant server-side authorization.</p>
    </section>
    <div className="agent-settings-footer"><button type="button" onClick={() => setPreferences(defaults)}>Restore defaults</button><span>Preferences version 1</span></div>
  </div>;
}
