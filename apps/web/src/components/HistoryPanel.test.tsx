/**
 * History panel rule locked before the sheet existed.
 * A saved snapshot can be previewed and restored.
 */

import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { HistoryPanel } from "./HistoryPanel";

const version = {
  id: "11111111-1111-1111-1111-111111111111",
  title: "Draft",
  content_html: "<p>First save</p>",
  created_by_name: "Ava",
  created_at: "2026-12-27T12:00:00Z",
};

describe("HistoryPanel", () => {
  it("lists a snapshot and offers restore", () => {
    render(
      <HistoryPanel
        versions={[version]}
        preview={version}
        onPreview={() => undefined}
        onRestore={() => undefined}
      />,
    );
    expect(screen.getByText("Draft")).toBeTruthy();
    expect(screen.getByText(/Ava/)).toBeTruthy();
    expect(screen.getByRole("button", { name: "Restore" })).toBeTruthy();
  });
});
