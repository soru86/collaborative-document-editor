/**
 * Autosave copy locked before the editor existed.
 * The visible states are Saving…, Saved, and Couldn't save — Retry.
 */

import { describe, expect, it } from "vitest";

import { saveStateLabel } from "./saveState";

describe("saveStateLabel", () => {
  it("returns the product copy for each save state", () => {
    expect(saveStateLabel("saving")).toBe("Saving…");
    expect(saveStateLabel("saved")).toBe("Saved");
    expect(saveStateLabel("error")).toBe("Couldn't save — Retry");
  });
});
