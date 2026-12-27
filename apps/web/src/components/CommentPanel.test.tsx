/**
 * Comment panel rule locked before the sheet existed.
 * Anyone who can open the document can add a comment. Resolve is visible
 * on an open thread.
 */

import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { CommentPanel } from "./CommentPanel";

const openComment = {
  id: "11111111-1111-1111-1111-111111111111",
  document_id: "22222222-2222-2222-2222-222222222222",
  parent_id: null,
  body: "Please tighten the intro.",
  author_id: "33333333-3333-3333-3333-333333333333",
  author_name: "Ava",
  resolved_at: null,
  created_at: "2026-12-27T12:00:00Z",
};

describe("CommentPanel", () => {
  it("shows the composer and an open comment", () => {
    render(
      <CommentPanel
        comments={[openComment]}
        currentUserId={openComment.author_id}
        relationship="owner"
        onAdd={() => undefined}
        onResolve={() => undefined}
        onDelete={() => undefined}
      />,
    );
    expect(screen.getByLabelText("New comment")).toBeTruthy();
    expect(screen.getByText("Please tighten the intro.")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Resolve" })).toBeTruthy();
  });
});
