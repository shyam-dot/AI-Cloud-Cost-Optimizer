import { beforeEach, describe, expect, it, vi } from "vitest";

// colorForCategory keeps module-level state (a Map + a running slot index),
// so each test resets the module to get a fresh, isolated instance.
async function freshColorForCategory() {
  vi.resetModules();
  const mod = await import("@/lib/chartColors");
  return mod.colorForCategory;
}

beforeEach(() => {
  vi.resetModules();
});

describe("colorForCategory", () => {
  it("returns the same color for the same name on repeated calls", async () => {
    const colorForCategory = await freshColorForCategory();
    const first = colorForCategory("Virtual Machines");
    const second = colorForCategory("Virtual Machines");
    expect(first).toBe(second);
  });

  it("assigns distinct colors to distinct names, in first-seen order", async () => {
    const colorForCategory = await freshColorForCategory();
    const a = colorForCategory("Virtual Machines");
    const b = colorForCategory("Blob Storage");
    expect(a).not.toBe(b);
    expect(a).toBe("var(--chart-1)");
    expect(b).toBe("var(--chart-2)");
  });

  it("falls back to a muted overflow color past the 8 categorical slots", async () => {
    const colorForCategory = await freshColorForCategory();
    for (let i = 0; i < 8; i++) {
      colorForCategory(`category-${i}`);
    }
    const ninth = colorForCategory("category-8");
    expect(ninth).toBe("var(--chart-ink-muted)");
  });
});
