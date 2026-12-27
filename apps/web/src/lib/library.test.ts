/**
 * Library grouping locked before the library screen existed.
 * An owner document renders under Yours. A shared document renders under
 * Shared with you.
 */

import { describe, expect, it } from "vitest";

import { groupLibrary } from "./library";

const owned = {
  id: "11111111-1111-1111-1111-111111111111",
  title: "Mine",
  relationship: "owner" as const,
  owner_name: "Ava",
  updated_at: "2026-12-27T12:00:00Z",
};

const shared = {
  id: "22222222-2222-2222-2222-222222222222",
  title: "Theirs",
  relationship: "shared" as const,
  owner_name: "Ava",
  updated_at: "2026-12-27T13:00:00Z",
};

describe("groupLibrary", () => {
  it("puts owner documents under Yours and shared documents under Shared with you", () => {
    const grouped = groupLibrary([owned, shared]);
    expect(grouped.yours.map((item) => item.title)).toEqual(["Mine"]);
    expect(grouped.shared.map((item) => item.title)).toEqual(["Theirs"]);
  });
});
