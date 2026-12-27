/**
 * Import limits locked before the import control existed.
 * The accept list and the 2 MB ceiling are visible before a file is chosen.
 */

import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ImportLimits } from "./ImportLimits";

describe("ImportLimits", () => {
  it("shows the accepted types and the 2 MB limit", () => {
    render(<ImportLimits />);
    expect(screen.getByText(/\.txt, \.md, and \.docx/i)).toBeTruthy();
    expect(screen.getByText(/2 MB/i)).toBeTruthy();
  });
});
