/**
 * Share panel rule locked before the sheet existed.
 * Only the owner sees share controls. A shared user can edit, not reshare.
 */

import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { SharePanel } from "./SharePanel";

describe("SharePanel", () => {
  it("lets the owner grant access", () => {
    render(
      <SharePanel
        relationship="owner"
        shares={[]}
        onShare={() => undefined}
        onRevoke={() => undefined}
      />,
    );
    expect(screen.getByLabelText("Share by email")).toBeTruthy();
  });

  it("hides share controls from a shared user", () => {
    render(
      <SharePanel
        relationship="shared"
        shares={null}
        onShare={() => undefined}
        onRevoke={() => undefined}
      />,
    );
    expect(screen.queryByLabelText("Share by email")).toBeNull();
    expect(screen.getByText("Only the owner can change who has access.")).toBeTruthy();
  });
});
