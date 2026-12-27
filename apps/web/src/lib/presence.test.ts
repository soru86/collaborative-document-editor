/** Presence label locked before the editor bar showed collaborators. */

import { describe, expect, it } from "vitest";

import { presenceLabel } from "./presence";

describe("presenceLabel", () => {
  it("returns empty copy when nobody is listed", () => {
    expect(presenceLabel([])).toBe("");
  });

  it("names one collaborator", () => {
    expect(presenceLabel(["Ben"])).toBe("Ben is here");
  });

  it("names two collaborators", () => {
    expect(presenceLabel(["Ava", "Ben"])).toBe("Ava and Ben are here");
  });
});
