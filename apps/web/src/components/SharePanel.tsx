/**
 * Share panel rule: only the owner can grant or remove access. A shared
 * user can already see the document, so the form is omitted and the copy
 * says who may change access.
 */

import { UserMinus, UserPlus } from "lucide-react";
import { useState, type FormEvent } from "react";

import { shareEmailSchema, type SharePublic } from "../api/schemas";

type SharePanelProps = {
  relationship: "owner" | "shared";
  shares: SharePublic[] | null;
  onShare: (email: string) => void;
  onRevoke: (userId: string) => void;
  error?: string;
};

export function SharePanel({
  relationship,
  shares,
  onShare,
  onRevoke,
  error,
}: SharePanelProps) {
  const [email, setEmail] = useState("");
  const [fieldError, setFieldError] = useState("");

  if (relationship !== "owner") {
    return <p>Only the owner can change who has access.</p>;
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    const parsed = shareEmailSchema.safeParse(email);
    if (!parsed.success) {
      setFieldError("Enter a valid email address.");
      return;
    }
    setFieldError("");
    onShare(parsed.data);
    setEmail("");
  }

  return (
    <div className="share-panel">
      <form onSubmit={submit}>
        <label htmlFor="share-email">Share by email</label>
        <input
          id="share-email"
          type="email"
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          autoComplete="off"
        />
        <button type="submit">
          <UserPlus aria-hidden="true" />
          Share
        </button>
      </form>
      {fieldError ? <p className="field-error">{fieldError}</p> : null}
      {error ? <p className="field-error">{error}</p> : null}
      <ul>
        {(shares ?? []).map((share) => (
          <li key={share.user_id}>
            <span>
              {share.name} ({share.email})
            </span>
            <button type="button" onClick={() => onRevoke(share.user_id)}>
              <UserMinus aria-hidden="true" />
              Remove
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
