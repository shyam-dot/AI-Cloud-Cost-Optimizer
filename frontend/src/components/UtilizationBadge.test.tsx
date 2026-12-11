import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { UtilizationBadge } from "@/components/UtilizationBadge";

describe("UtilizationBadge", () => {
  it("labels near-zero CPU as Idle", () => {
    render(<UtilizationBadge avgCpu={2} />);
    expect(screen.getByText("Idle")).toBeInTheDocument();
  });

  it("labels the boundary just under 10% as Idle (exclusive upper bound)", () => {
    render(<UtilizationBadge avgCpu={9.9} />);
    expect(screen.getByText("Idle")).toBeInTheDocument();
  });

  it("labels 10% exactly as Underutilized, not Idle", () => {
    render(<UtilizationBadge avgCpu={10} />);
    expect(screen.getByText("Underutilized")).toBeInTheDocument();
  });

  it("labels mid-range CPU as Underutilized", () => {
    render(<UtilizationBadge avgCpu={20} />);
    expect(screen.getByText("Underutilized")).toBeInTheDocument();
  });

  it("labels 30% exactly and above as Healthy", () => {
    render(<UtilizationBadge avgCpu={30} />);
    expect(screen.getByText("Healthy")).toBeInTheDocument();
  });

  it("labels high CPU as Healthy", () => {
    render(<UtilizationBadge avgCpu={75} />);
    expect(screen.getByText("Healthy")).toBeInTheDocument();
  });
});
