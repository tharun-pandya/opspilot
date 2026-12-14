import { beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError, getConfig, getHealth, uploadDocument } from "../api/client";

describe("api client", () => {
  beforeEach(() => {
    vi.unstubAllGlobals();
  });

  it("returns parsed JSON on success", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      text: async () => JSON.stringify({ status: "ok" }),
    }));
    expect(await getHealth()).toEqual({ status: "ok" });
    expect(await getConfig()).toEqual({ status: "ok" });
  });

  it("throws ApiError with the server detail", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({
      ok: false,
      status: 409,
      text: async () => JSON.stringify({ detail: "Duplicate order_id: ORD-00001" }),
    }));
    await expect(getHealth()).rejects.toMatchObject({
      name: "ApiError",
      status: 409,
      message: "Duplicate order_id: ORD-00001",
    });
  });

  it("reports a network failure", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("offline")));
    await expect(getHealth()).rejects.toThrow("Cannot reach the API");
  });

  it("sends uploads as FormData", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      text: async () => "{}",
    });
    vi.stubGlobal("fetch", fetchMock);
    const file = new File(["x"], "a.png", { type: "image/png" });
    await uploadDocument(file);
    const options = fetchMock.mock.calls[0][1];
    expect(options.method).toBe("POST");
    expect(options.body).toBeInstanceOf(FormData);
    expect(options.body.get("file")).toBe(file);
  });

  it("exposes the error class", () => {
    expect(new ApiError("bad", 400).status).toBe(400);
  });
});
