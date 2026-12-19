import { describe, expect, it, vi } from "vitest";
import { deleteNexusImageAttachment, uploadNexusImageAttachment } from "./nexus-attachments";

const base = ["https://api.example.test", "org", "project", "conversation", "token"] as const;
const png = new File([new Uint8Array([137, 80, 78, 71, 13, 10, 26, 10])], "image.png", { type: "image/png" });

describe("NEXUS quarantined image transport", () => {
  it("uploads raw image bytes with scoped authorization and enforces quarantine", async () => {
    const fetcher = vi.fn().mockResolvedValue(new Response(JSON.stringify({
      attachment_id: "a".repeat(32), mime_type: "image/png", byte_size: png.size,
      sha256: "b".repeat(64), scan_status: "quarantined", model_usable: false,
    }), { status: 200 }));
    const result = await uploadNexusImageAttachment(...base, png, fetcher);
    expect(result.model_usable).toBe(false);
    expect(fetcher.mock.calls[0][1].method).toBe("POST");
    expect(fetcher.mock.calls[0][1].credentials).toBe("omit");
  });

  it("rejects unsupported types and oversized images before network access", async () => {
    const fetcher = vi.fn();
    await expect(uploadNexusImageAttachment(...base, new File(["<svg/>"], "x.svg", { type: "image/svg+xml" }), fetcher)).rejects.toThrow("JPEG, PNG");
    await expect(uploadNexusImageAttachment(...base, new File([new Uint8Array(10 * 1024 * 1024 + 1)], "x.png", { type: "image/png" }), fetcher)).rejects.toThrow("10 MiB");
    expect(fetcher).not.toHaveBeenCalled();
  });

  it("rejects a response that claims an attachment is model-usable", async () => {
    const fetcher = vi.fn().mockResolvedValue(new Response(JSON.stringify({
      attachment_id: "a".repeat(32), mime_type: "image/png", byte_size: png.size,
      sha256: "b".repeat(64), scan_status: "clean", model_usable: true,
    }), { status: 200 }));
    await expect(uploadNexusImageAttachment(...base, png, fetcher)).rejects.toThrow("invalid quarantined");
  });

  it("deletes only the scoped attachment and validates the confirmation", async () => {
    const id = "c".repeat(32);
    const fetcher = vi.fn().mockResolvedValue(new Response(JSON.stringify({ attachment_id: id, deleted: true }), { status: 200 }));
    await expect(deleteNexusImageAttachment(base[0], base[1], base[2], "conversation", id, "token", fetcher)).resolves.toBeUndefined();
    expect(fetcher.mock.calls[0][1].method).toBe("DELETE");
  });
});
