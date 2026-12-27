/** Restore closes the room with 4400 so y-websocket does not reconnect a stale Y.Doc. */

export const COLLAB_RESET_CLOSE = 4400;

export function isCollabResetClose(code: number | undefined): boolean {
  return code === COLLAB_RESET_CLOSE;
}
