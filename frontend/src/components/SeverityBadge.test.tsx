import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { SeverityBadge } from "@/components/SeverityBadge";

describe("SeverityBadge", () => {
  it("renders the Critical label for critical severity", () => {
    render(<SeverityBadge severity="critical" />);
    expect(screen.getByText("Critical")).toBeInTheDocument();
  });

  it("renders the Serious label for serious severity", () => {
    render(<SeverityBadge severity="serious" />);
    expect(screen.getByText("Serious")).toBeInTheDocument();
  });

  it("renders the Warning label for warning severity", () => {
    render(<SeverityBadge severity="warning" />);
    expect(screen.getByText("Warning")).toBeInTheDocument();
  });
});
