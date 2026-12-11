import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ActionBadge } from "@/components/ActionBadge";

describe("ActionBadge", () => {
  it("renders a human-readable label for each known action", () => {
    render(<ActionBadge action="stop" />);
    expect(screen.getByText("Stop")).toBeInTheDocument();
  });

  it("renders distinct labels for rightsize and the two downgrade actions", () => {
    const { rerender } = render(<ActionBadge action="rightsize" />);
    expect(screen.getByText("Rightsize")).toBeInTheDocument();

    rerender(<ActionBadge action="downgrade_storage" />);
    expect(screen.getByText("Downgrade storage")).toBeInTheDocument();

    rerender(<ActionBadge action="downgrade_database" />);
    expect(screen.getByText("Downgrade database")).toBeInTheDocument();
  });

  it("renders the Delete label for delete", () => {
    render(<ActionBadge action="delete" />);
    expect(screen.getByText("Delete")).toBeInTheDocument();
  });
});
