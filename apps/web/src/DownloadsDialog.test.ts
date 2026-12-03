import { describe, expect, it } from "vitest";
import { downloadPlatformFor, formatDownloadSize, isInstallerAsset, isOfficialReleaseAssetUrl, isOfficialReleasePageUrl } from "./DownloadsDialog";

describe("Studio download metadata helpers", () => {
  it("recognizes the desktop installer formats", () => {
    expect(isInstallerAsset("ODEI-Studio-Setup.exe")).toBe(true);
    expect(isInstallerAsset("ODEI-Studio-arm64.dmg")).toBe(true);
    expect(isInstallerAsset("ODEI-Studio-x64.AppImage")).toBe(true);
    expect(isInstallerAsset("SHA256SUMS.txt")).toBe(false);
  });

  it("labels each supported desktop platform", () => {
    expect(downloadPlatformFor("Studio.exe")).toBe("Windows");
    expect(downloadPlatformFor("Studio.dmg")).toBe("macOS");
    expect(downloadPlatformFor("Studio.AppImage")).toBe("Linux");
    expect(downloadPlatformFor("SHA256SUMS.txt")).toBe("Checksums");
  });

  it("formats release asset sizes without throwing on invalid values", () => {
    expect(formatDownloadSize(0)).toBe("Size unavailable");
    expect(formatDownloadSize(1024)).toBe("1.0 KB");
    expect(formatDownloadSize(1048576)).toBe("1.0 MB");
    expect(formatDownloadSize(Number.NaN)).toBe("Size unavailable");
  });

  it("accepts only HTTPS release asset URLs from the official repository", () => {
    expect(isOfficialReleaseAssetUrl("https://github.com/helloinnovators1/odeistudio/releases/download/v1/Studio.exe")).toBe(true);
    expect(isOfficialReleaseAssetUrl("http://github.com/helloinnovators1/odeistudio/releases/download/v1/Studio.exe")).toBe(false);
    expect(isOfficialReleaseAssetUrl("https://evil.example/helloinnovators1/odeistudio/releases/download/v1/Studio.exe")).toBe(false);
    expect(isOfficialReleaseAssetUrl("https://github.com/other/repo/releases/download/v1/Studio.exe")).toBe(false);
    expect(isOfficialReleasePageUrl("https://github.com/helloinnovators1/odeistudio/releases/tag/v1")).toBe(true);
    expect(isOfficialReleasePageUrl("https://evil.example/helloinnovators1/odeistudio/releases/tag/v1")).toBe(false);
  });
});
