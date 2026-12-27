/**
 * History panel: snapshots are listed newest first. Preview is read-only.
 * Restore writes that snapshot back as the live document.
 */

import { RotateCcw } from "lucide-react";

import type { VersionPublic } from "../api/schemas";
import { relativeTime } from "../lib/relativeTime";

type HistoryPanelProps = {
  versions: VersionPublic[];
  preview: VersionPublic | null;
  onPreview: (version: VersionPublic) => void;
  onRestore: (versionId: string) => void;
};

export function HistoryPanel({ versions, preview, onPreview, onRestore }: HistoryPanelProps) {
  if (versions.length === 0) {
    return <p className="muted">No saved versions yet.</p>;
  }

  return (
    <div className="history-panel stack">
      <ul className="history-list">
        {versions.map((version) => (
          <li key={version.id}>
            <button type="button" className="secondary" onClick={() => onPreview(version)}>
              <strong>{version.title}</strong>
              <span>
                {version.created_by_name} · {relativeTime(version.created_at)}
              </span>
            </button>
          </li>
        ))}
      </ul>
      {preview ? (
        <div className="history-preview">
          <p className="muted">Preview</p>
          <div className="paper" dangerouslySetInnerHTML={{ __html: preview.content_html }} />
          <button type="button" onClick={() => onRestore(preview.id)}>
            <RotateCcw aria-hidden="true" />
            Restore
          </button>
        </div>
      ) : null}
    </div>
  );
}
