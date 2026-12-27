/** Restore close-code rule locked before the editor reloaded after History restore. */

import { describe, expect, it } from "vitest";

import { isCollabResetClose } from "./collabReset";

describe("isCollabResetClose", () => {
  it("treats the restore close code as a room reset", () => {
    expect(isCollabResetClose(4400)).toBe(true);
  });

  it("leaves ordinary disconnects alone", () => {
    expect(isCollabResetClose(1000)).toBe(false);
    expect(isCollabResetClose(undefined)).toBe(false);
  });
});
