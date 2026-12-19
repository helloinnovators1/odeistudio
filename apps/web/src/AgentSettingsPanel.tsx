import { useEffect, useState } from "react";
import "./agent-settings.css";

import { DEFAULT_AGENT_PREFERENCES, readAgentPreferences, saveAgentPreferences, type AgentPreferences } from "./agent-preferences";

export default function AgentSettingsPanel() {
  const [preferences, setPreferences] = useState<AgentPreferences>(readAgentPreferences);
  const [saved, setSaved] = useState(true);

  useEffect(() => {
    saveAgentPreferences(preferences);
    setSaved(true);
  }, [preferences]);

  useEffect(() => {
    const refresh = (event: Event) => {
      const incoming = (event as CustomEvent<AgentPreferences>).detail;
      if (!incoming) return;
      setPreferences(current => JSON.stringify(current) === JSON.stringify(incoming) ? current : incoming);
    };
    const refreshStorage = () => setPreferences(readAgentPreferences());
    window.addEventListener("odei:agent-preferences-changed", refresh);
    window.addEventListener("storage", refreshStorage);
    return () => {
      window.removeEventListener("odei:agent-preferences-changed", refresh);
      window.removeEventListener("storage", refreshStorage);
    };
  }, []);

  function update<K extends keyof AgentPreferences>(key: K, value: AgentPreferences[K]) {
    setSaved(false);
    setPreferences(current => ({ ...current, [key]: value }));
  }

  function toggle(key: "submitWithCtrlEnter" | "codeBlockWordWrap" | "autocomplete" | "autoApproveModeTransitions" | "importThirdPartyConfigs" | "webSearch" | "autoAcceptWebSearch" | "webFetch" | "waitForMcpAuthentication" | "syncSkillsForCloudAgents" | "requireApprovalForTools" | "requireApprovalForWorkspaceChanges", label: string, description: string, disabled = false) {
    const checked = Boolean(preferences[key]);
    const policyLocked = key === "autoApproveModeTransitions" || key === "autoAcceptWebSearch" || key === "requireApprovalForTools" || key === "requireApprovalForWorkspaceChanges";
    const locked = disabled || policyLocked;
    return <div className="agent-setting-row" key={key}>
      <div className="agent-setting-copy"><label htmlFor={key}>{label}</label><p>{description}</p></div>
      <button id={key} type="button" role="switch" aria-checked={checked} aria-disabled={locked} disabled={locked} title={locked ? "Unavailable until its runtime capability is implemented" : undefined} className={checked ? "agent-switch is-on" : "agent-switch"} onClick={() => update(key, !checked)}><span /></button>
    </div>;
  }

  return <div className="agent-settings">
    <div className="agent-settings-heading"><div><h2>Agent preferences</h2><p>Configure how NEXUS conversations, tools and approvals behave.</p></div><span className="agent-save-state">{saved ? "Saved locally · synced when signed in" : "Saving…"}</span></div>
    <section className="agent-settings-section"><h3>Conversation</h3>
      <div className="agent-setting-row"><div className="agent-setting-copy"><label htmlFor="agent-text-size">Text size</label><p>Adjust conversation text size.</p></div><select id="agent-text-size" value={preferences.textSize} onChange={e => update("textSize", e.target.value as AgentPreferences["textSize"])}><option value="small">Small</option><option value="default">Default</option><option value="large">Large</option></select></div>
      {toggle("submitWithCtrlEnter", "Submit with Ctrl + Enter", "Ctrl + Enter submits; Enter inserts a new line.")}
      <div className="agent-setting-row"><div className="agent-setting-copy"><label htmlFor="agent-default-model">Default model</label><p>Preferred model for new agent conversations. Availability depends on configured providers.</p></div><select id="agent-default-model" value={preferences.defaultModel} onChange={e => update("defaultModel", e.target.value as AgentPreferences["defaultModel"])}><option value="provider-default">Provider default</option><option value="local-first">Prefer local model</option><option value="cloud-first">Prefer cloud model</option></select></div>
      <div className="agent-setting-row"><div className="agent-setting-copy"><label htmlFor="agent-new-messages">New messages</label><p>How messages sent while the agent is working are handled.</p></div><select id="agent-new-messages" value={preferences.newMessages} onChange={e => update("newMessages", e.target.value as AgentPreferences["newMessages"])}><option value="steer">Steer current task</option><option value="queue">Add to queue</option><option value="interrupt">Interrupt current task</option></select></div>
      <div className="agent-setting-row"><div className="agent-setting-copy"><label htmlFor="agent-queued-messages">Messages sent from queue</label><p>Behavior when a queued message is submitted manually.</p></div><select id="agent-queued-messages" value={preferences.queuedMessages} onChange={e => update("queuedMessages", e.target.value as AgentPreferences["queuedMessages"])}><option value="interrupt">Interrupt current task</option><option value="queue">Keep in queue</option></select></div>
      {toggle("codeBlockWordWrap", "Code block word wrap", "Wrap long lines in Agent conversation code blocks.")}
      <div className="agent-setting-row"><div className="agent-setting-copy"><label htmlFor="agent-usage-summary">Usage summary</label><p>Usage metering is not yet connected to the chat panel.</p></div><select id="agent-usage-summary" disabled value={preferences.usageSummary} onChange={e => update("usageSummary", e.target.value as AgentPreferences["usageSummary"])}><option value="auto">Auto</option><option value="always">Always</option><option value="never">Never</option></select></div>
      {toggle("autocomplete", "Agent autocomplete", "Contextual prompt suggestions are not connected yet.", true)}
      {toggle("autoApproveModeTransitions", "Auto-approve mode transitions", "Agent-driven mode transitions are not exposed by the current API.", true)}
    </section>
    <section className="agent-settings-section"><h3>Third-party imports</h3>
      {toggle("importThirdPartyConfigs", "Include third-party plugins, skills and configs", "Import agent configurations from other tools. Imported tools remain subject to ODEI permissions.")}
    </section>
    <section className="agent-settings-section"><h3>Context and tools</h3>
      {toggle("webSearch", "Web search tool", "Allow the agent to search the web for relevant information.")}
      {toggle("autoAcceptWebSearch", "Auto-accept web search", "Automatic web-search approval is not enabled; server policy remains authoritative.", true)}
      {toggle("webFetch", "Web fetch tool", "Allow the agent to retrieve content from URLs.")}
      {toggle("waitForMcpAuthentication", "Wait for MCP authentication", "Per-user encrypted bearer credentials are supported for allowlisted servers; interactive OAuth and refresh are not implemented.", true)}
      {toggle("syncSkillsForCloudAgents", "Sync skills for cloud agents", "A durable cloud-sync worker is implemented; enable this only after the deployment configures its HTTPS endpoint and token.", true)}
    </section>
    <section className="agent-settings-section"><h3>Execution and approvals</h3>
      {toggle("requireApprovalForTools", "Require approval before write-capable tools", "Server-enforced for write-capable operations; this safeguard cannot be disabled here.", true)}
      {toggle("requireApprovalForWorkspaceChanges", "Require approval for workspace changes", "Server-enforced through the authenticated patch-review and apply-approval workflow.", true)}
      <p className="agent-settings-notice">Security boundary: preferences sync to your authenticated project profile. Server policy keeps automatic approvals disabled and requires tool and workspace-change approvals. These safeguards cannot be switched off from the client.</p>
    </section>
    <div className="agent-settings-footer"><button type="button" onClick={() => setPreferences(DEFAULT_AGENT_PREFERENCES)}>Restore defaults</button><span>Preferences version 1</span></div>
  </div>;
}
