/** Visible autosave copy. The editor never invents a fourth label. */

export type SaveState = "idle" | "saving" | "saved" | "error";

export function saveStateLabel(state: Exclude<SaveState, "idle">): string {
  if (state === "saving") {
    return "Saving…";
  }
  if (state === "saved") {
    return "Saved";
  }
  return "Couldn't save — Retry";
}
