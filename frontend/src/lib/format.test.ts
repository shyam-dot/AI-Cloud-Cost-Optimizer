import { describe, expect, it } from "vitest";

import { formatCurrency, formatNumber } from "@/lib/format";

describe("formatCurrency", () => {
  it("formats a whole rupee amount with the currency symbol", () => {
    expect(formatCurrency(1000)).toContain("1,000");
    expect(formatCurrency(1000)).toContain("₹");
  });

  it("uses Indian digit grouping for large numbers", () => {
    // 1,234,567 groups as 12,34,567 under en-IN.
    expect(formatCurrency(1234567)).toContain("12,34,567");
  });

  it("drops fractional paise (maximumFractionDigits: 0)", () => {
    expect(formatCurrency(99.9)).not.toContain(".");
  });

  it("formats zero without throwing", () => {
    expect(formatCurrency(0)).toContain("0");
  });
});

describe("formatNumber", () => {
  it("formats an integer with Indian digit grouping", () => {
    expect(formatNumber(160)).toBe("160");
    expect(formatNumber(100000)).toBe("1,00,000");
  });
});
