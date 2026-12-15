import { useMemo, useState } from "react";
import deployment from "../../../deploy/odei-deployment.json";
import modelMatrix from "../../../docs/ODEI_MODEL_PROVIDER_CAPABILITY_MATRIX.json";

type ProviderId = keyof typeof deployment.providers;
type ModelProvider = (typeof modelMatrix.providers)[number];
const labels: Record<string,string> = { vercel:"Vercel", "namecheap-shared":"Namecheap · Shared", "bluehost-shared":"Bluehost · Shared", "namecheap-vps":"Namecheap · VPS", "bluehost-vps":"Bluehost · VPS", "docker-host":"Docker host", kubernetes:"Kubernetes" };
const readable = (value:string) => value.replaceAll("-"," ");
const status = (value:string) => value === "implemented" ? "Implemented" : value === "implemented-with-contract-validation" ? "Implemented · contract validated" : value.includes("partial") ? "Partial · device acceptance required" : value.includes("not-implemented") ? "Not implemented" : value.includes("not-independently") ? "Unvalidated endpoint" : readable(value);

export default function DeploymentReadinessPanel() {
  const [provider,setProvider] = useState<ProviderId>("vercel");
  const profile = deployment.providers[provider];
  const models = modelMatrix.providers as ModelProvider[];
  const groups = useMemo(() => ({
    native:models.filter((m) => m.adapter === "native" && m.status === "implemented"),
    compatible:models.filter((m) => m.adapter === "compatible-endpoint" || m.adapter === "protocol-compatible"),
    local:models.filter((m) => m.adapter === "desktop-local"),
    missing:models.filter((m) => m.status === "not-implemented"),
  }),[models]);
  return <section className="deployment-readiness" aria-labelledby="deployment-readiness-title">
    <div className="deployment-readiness-intro"><div><h2 id="deployment-readiness-title">Deployment & model infrastructure</h2><p>Operate hosting and model infrastructure online through the MAC control plane. Discover capabilities, prepare changes, execute authorized provider operations, verify health and recover safely. Disconnected providers remain plan-ready until an account adapter is connected.</p></div><span className="readiness-state">Online control plane · Provider connection required</span></div>
    <div className="readiness-section"><h3>Hosting readiness</h3><label htmlFor="deployment-provider">Deployment target</label><select id="deployment-provider" value={provider} onChange={(e) => setProvider(e.target.value as ProviderId)}>{Object.keys(deployment.providers).map((id) => <option key={id} value={id}>{labels[id] ?? id}</option>)}</select>
      <div className="readiness-profile"><div><span>Role</span><strong>{profile.role === "web-frontend" ? "Static web frontend" : "API and worker runtime"}</strong></div><div><span>Mode</span><strong>{readable(profile.deployment_mode)}</strong></div><div><span>Account</span><strong>Not connected · online actions await adapter authorization</strong></div></div>
      <ul className="readiness-capabilities">{profile.capabilities.map((c) => <li key={c}>{readable(c)}</li>)}</ul>
      {profile.limitations.map((item) => <p className="readiness-warning" key={item}>{readable(item)}</p>)}
      <p className="readiness-note">{profile.role === "web-frontend" ? "This profile prepares only the public web frontend. Host the authenticated API and persistent NEXUS workers separately." : "Runtime targets require a verified host plan, transaction-capable database, identity provider, server-side secret manager, durable queue, persistent worker supervision and isolated OCI execution."}</p>
      <p className="readiness-note">Build: <code>{deployment.application.web.build_command}</code> · Output: <code>{deployment.application.web.output_directory}</code></p>
    </div>
    <div className="readiness-section"><h3>AI provider and model readiness</h3><p>Model visibility is not proof of operational support. Each model requires server-side credentials and a successful provider-specific staging probe.</p>
      <div className="model-readiness-groups"><div><strong>Native adapters</strong><span>{groups.native.map((m) => m.id).join(", ") || "None"}</span></div><div><strong>Compatible endpoints</strong><span>{groups.compatible.map((m) => m.id).join(", ") || "None"}</span></div><div><strong>Local runtime</strong><span>{groups.local.map((m) => m.id).join(", ") || "None"}</span></div><div><strong>Adapter gaps</strong><span>{groups.missing.map((m) => m.id).join(", ") || "None"}</span></div></div>
      <div className="model-readiness-table" role="table" aria-label="AI provider adapter status"><div className="model-readiness-row model-readiness-header" role="row"><span role="columnheader">Provider</span><span role="columnheader">Adapter</span><span role="columnheader">Readiness</span></div>{models.map((m) => <div className="model-readiness-row" role="row" key={m.id}><span role="cell">{m.id}</span><span role="cell">{m.adapter}</span><span role="cell">{status(m.status)}</span></div>)}</div>
      <p className="readiness-note">Unknown capabilities remain disabled. Cloud fallback requires explicit consent. Custom endpoints require HTTPS except approved loopback development targets. Credentials remain server-side and never enter VITE variables.</p>
    </div>
    <div className="readiness-footer"><span>Online execution is gated by a verified provider adapter, scoped credentials and an approved environment revision.</span><button type="button" disabled title="The selected provider has no connected, verified deployment adapter">Provider connection not configured</button></div>
  </section>;
}
