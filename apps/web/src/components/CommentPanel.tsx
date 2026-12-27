/**
 * Comment panel: anyone who can open the document can add a comment.
 * Resolve and reopen sit on the thread. Delete is offered to the author
 * and the owner.
 */

import { Check, MessageSquareReply, RotateCcw, Send, Trash2 } from "lucide-react";
import { useState, type FormEvent } from "react";

import { commentBodySchema, type CommentPublic } from "../api/schemas";

type CommentPanelProps = {
  comments: CommentPublic[];
  currentUserId: string;
  relationship: "owner" | "shared";
  onAdd: (body: string, parentId?: string) => void;
  onResolve: (commentId: string, resolved: boolean) => void;
  onDelete: (commentId: string) => void;
};

export function CommentPanel({
  comments,
  currentUserId,
  relationship,
  onAdd,
  onResolve,
  onDelete,
}: CommentPanelProps) {
  const [body, setBody] = useState("");
  const [replyTo, setReplyTo] = useState<string | null>(null);
  const [fieldError, setFieldError] = useState("");
  const roots = comments.filter((comment) => comment.parent_id === null);

  function submit(event: FormEvent) {
    event.preventDefault();
    const parsed = commentBodySchema.safeParse(body);
    if (!parsed.success) {
      setFieldError(parsed.error.issues[0]?.message ?? "Enter a comment.");
      return;
    }
    setFieldError("");
    onAdd(parsed.data, replyTo ?? undefined);
    setBody("");
    setReplyTo(null);
  }

  return (
    <div className="comment-panel stack">
      <form onSubmit={submit}>
        <label htmlFor="new-comment">{replyTo ? "Reply" : "New comment"}</label>
        <textarea
          id="new-comment"
          aria-label="New comment"
          value={body}
          onChange={(event) => setBody(event.target.value)}
        />
        <button type="submit">
          <Send aria-hidden="true" />
          {replyTo ? "Reply" : "Comment"}
        </button>
        {replyTo ? (
          <button type="button" className="secondary" onClick={() => setReplyTo(null)}>
            Cancel reply
          </button>
        ) : null}
      </form>
      {fieldError ? <p className="field-error">{fieldError}</p> : null}
      {roots.length === 0 ? <p className="muted">No comments yet.</p> : null}
      <ul className="comment-list">
        {roots.map((comment) => {
          const replies = comments.filter((item) => item.parent_id === comment.id);
          const canDelete = relationship === "owner" || comment.author_id === currentUserId;
          return (
            <li key={comment.id} className={comment.resolved_at ? "resolved" : ""}>
              <strong>{comment.author_name}</strong>
              <p>{comment.body}</p>
              <div className="comment-actions">
                <button
                  type="button"
                  className="secondary"
                  onClick={() => onResolve(comment.id, comment.resolved_at === null)}
                >
                  {comment.resolved_at ? (
                    <RotateCcw aria-hidden="true" />
                  ) : (
                    <Check aria-hidden="true" />
                  )}
                  {comment.resolved_at ? "Reopen" : "Resolve"}
                </button>
                <button type="button" className="secondary" onClick={() => setReplyTo(comment.id)}>
                  <MessageSquareReply aria-hidden="true" />
                  Reply
                </button>
                {canDelete ? (
                  <button type="button" className="secondary" onClick={() => onDelete(comment.id)}>
                    <Trash2 aria-hidden="true" />
                    Delete
                  </button>
                ) : null}
              </div>
              {replies.map((reply) => (
                <div key={reply.id} className="comment-reply">
                  <strong>{reply.author_name}</strong>
                  <p>{reply.body}</p>
                </div>
              ))}
            </li>
          );
        })}
      </ul>
    </div>
  );
}
