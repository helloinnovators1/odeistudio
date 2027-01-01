import { useEffect, useRef, useState } from "react";
import "./downloads-dialog.css";

interface ReleaseAsset {
  name: string;
  browser_download_url: string;
  size: number;
  content_type: string;
}
interface StudioRelease {
  name: string;
  tag_name: string;
  published_at: string | null;
  html_url: string;
  body: string | null;
  assets: ReleaseAsset[];
}
interface Props { onClose: () => void; }

const RELEASES_URL = "https://api.github.com/repos/helloinnovators1/odeistudio/releases?per_page=8";
const RELEASE_PAGE = "https://github.com/helloinnovators1/odeistudio/releases";

export function formatDownloadSize(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes <= 0) return "Size unavailable";
  const units = ["B", "KB", "MB", "GB"];
  let value = bytes;
  let unit = 0;
  while (value >= 1024 && unit < units.length - 1) { value /= 1024; unit += 1; }
  return value.toFixed(unit === 0 ? 0 : 1) + " " + units[unit];
}
export function downloadPlatformFor(name: string): string {
  const value = name.toLowerCase();
  if (value.endsWith(".exe")) return "Windows";
  if (value.endsWith(".dmg")) return "macOS";
  if (value.endsWith(".appimage")) return "Linux";
  if (value.includes("sha256")) return "Checksums";
  return "Other asset";
}
export function isOfficialReleaseAssetUrl(value: string): boolean {
  try {
    const url = new URL(value);
    return url.protocol === "https:" && url.hostname === "github.com"
      && url.pathname.startsWith("/helloinnovators1/odeistudio/releases/download/");
  } catch { return false; }
}
export function isOfficialReleasePageUrl(value: string): boolean {
  try {
    const url = new URL(value);
    return url.protocol === "https:" && url.hostname === "github.com"
      && url.pathname.startsWith("/helloinnovators1/odeistudio/releases/");
  } catch { return false; }
}
export function isInstallerAsset(name: string): boolean {
  return /\.(exe|dmg|appimage)$/i.test(name);
}

export default function DownloadsDialog({ onClose }: Props) {
  const dialogRef = useRef<HTMLElement | null>(null);
  const [releases, setReleases] = useState<StudioRelease[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const previousFocus = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    const dialog = dialogRef.current;
    const closeButton = dialog?.querySelector<HTMLButtonElement>('button[aria-label="Close downloads"]');
    closeButton?.focus();

    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.preventDefault();
        onClose();
        return;
      }
      if (event.key !== "Tab" || !dialog) return;
      const focusable = Array.from(dialog.querySelectorAll<HTMLElement>(
        'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])',
      )).filter((element) => !element.hasAttribute("hidden") && element.getAttribute("aria-hidden") !== "true");
      if (focusable.length === 0) {
        event.preventDefault();
        dialog.focus();
        return;
      }
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (event.shiftKey && (document.activeElement === first || !dialog.contains(document.activeElement))) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && (document.activeElement === last || !dialog.contains(document.activeElement))) {
        event.preventDefault();
        first.focus();
      }
    };

    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("keydown", onKeyDown);
      previousFocus?.focus();
    };
  }, [onClose]);

  useEffect(() => {
    const controller = new AbortController();
    void fetch(RELEASES_URL, {
      headers: { Accept: "application/vnd.github+json" },
      signal: controller.signal,
    }).then(async (response) => {
      if (!response.ok) throw new Error(response.status === 403
        ? "GitHub is rate-limiting release lookups. Open the releases page to retry."
        : "Release information is temporarily unavailable.");
      const payload: unknown = await response.json();
      if (!Array.isArray(payload)) throw new Error("GitHub returned an unexpected release response.");
      const valid = payload.filter((item): item is StudioRelease =>
        Boolean(item && typeof item === "object" && typeof item.tag_name === "string"
          && typeof item.html_url === "string" && isOfficialReleasePageUrl(item.html_url) && Array.isArray(item.assets)),
      );
      setReleases(valid);
    }).catch((cause: unknown) => {
      if (cause instanceof DOMException && cause.name === "AbortError") return;
      setError(cause instanceof Error ? cause.message : "Could not load published releases.");
    }).finally(() => setLoading(false));
    return () => controller.abort();
  }, []);

  return (
    <div className="studio-dialog-backdrop downloads-backdrop" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose(); }}>
      <section ref={dialogRef} tabIndex={-1} className="studio-feature-dialog downloads-dialog" role="dialog" aria-modal="true" aria-labelledby="studio-downloads-title">
        <div className="studio-dialog-heading">
          <div><strong id="studio-downloads-title">ODEI Studio downloads</strong><small>Official desktop installers and release verification files</small></div>
          <button type="button" aria-label="Close downloads" onClick={onClose}>×</button>
        </div>
        <div className="downloads-platforms" aria-label="Supported desktop package formats">
          <span><b>Windows</b><small>NSIS · x64</small></span>
          <span><b>macOS</b><small>DMG · Intel / Apple Silicon</small></span>
          <span><b>Linux</b><small>AppImage · x64</small></span>
        </div>
        {loading && <p className="downloads-state" role="status">Checking official GitHub releases…</p>}
        {!loading && error && <p className="downloads-state downloads-error" role="alert">{error}</p>}
        {!loading && !error && releases.length === 0 && <div className="downloads-empty">
          <strong>No public installer release has been published yet.</strong>
          <p>The desktop packages are being prepared and verified. When a release is published, the signed or unsigned installers and SHA-256 checksums will appear here automatically.</p>
        </div>}
        {releases.map((release) => (
          <article className="downloads-release" key={release.tag_name}>
            <div className="downloads-release-heading"><strong>{release.name || "ODEI Studio " + release.tag_name}</strong><span>{release.tag_name}</span></div>
            <small>{release.published_at ? new Date(release.published_at).toLocaleDateString() : "Release date unavailable"}</small>
            {release.assets.filter((asset) => (isInstallerAsset(asset.name) || /sha256/i.test(asset.name)) && isOfficialReleaseAssetUrl(asset.browser_download_url)).map((asset) => (
              <a className="downloads-asset" key={asset.name} href={asset.browser_download_url} target="_blank" rel="noreferrer">
                <span><b>{asset.name}</b><small>{downloadPlatformFor(asset.name)} · {formatDownloadSize(asset.size)}</small></span><span>Download ↗</span>
              </a>
            ))}
            <a className="downloads-release-notes" href={release.html_url} target="_blank" rel="noreferrer">View release notes and all assets ↗</a>
          </article>
        ))}
        <div className="downloads-footer">
          <span>Only assets published by the official ODEI Studio GitHub repository are listed.</span>
          <a href={RELEASE_PAGE} target="_blank" rel="noreferrer">All releases ↗</a>
        </div>
      </section>
    </div>
  );
}
