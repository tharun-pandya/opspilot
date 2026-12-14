import { describe, expect, it } from "vitest";
import { formatMinutes, formatPlanMinute, jobColor } from "../utils/format";

describe("formatting", () => {
  it("formats plan minutes", () => {
    expect(formatPlanMinute(0, "2026-03-02")).toBe("Day 1, 08:00 (2 Mar)");
    expect(formatPlanMinute(479, "2026-03-02")).toBe("Day 1, 15:59 (2 Mar)");
    expect(formatPlanMinute(480, "2026-03-02")).toBe("Day 2, 08:00 (3 Mar)");
    expect(formatPlanMinute(1000, "2026-03-02")).toBe("Day 3, 08:40 (4 Mar)");
  });

  it("formats durations", () => {
    expect(formatMinutes(45)).toBe("45 min");
    expect(formatMinutes(150)).toBe("2 h 30 min");
  });

  it("gives a stable colour per order", () => {
    expect(jobColor("ORD-00012")).toBe(jobColor("ORD-00012"));
    expect(jobColor("ORD-00012")).toMatch(/^hsl\(/);
  });
});
