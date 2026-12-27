/**
 * Library grouping: cards under Yours and Shared with you. Import limits
 * stay visible before the file picker. A bad file stays on this screen.
 */

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  BookOpen,
  FilePlus,
  FileText,
  LogOut,
  Upload,
  UserRound,
  Users,
} from "lucide-react";
import { useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import {
  ApiError,
  createDocument,
  currentUser,
  importDocument,
  listDocuments,
  logout,
} from "../api/client";
import { importFileSchema, type DocumentSummary } from "../api/schemas";
import { ImportLimits } from "../components/ImportLimits";
import { groupLibrary } from "../lib/library";
import { relativeTime } from "../lib/relativeTime";

function DocumentCard({ document }: { document: DocumentSummary }) {
  return (
    <Link className="doc-card" to={`/documents/${document.id}`}>
      <span className="doc-card-main">
        <span className="doc-icon">
          <FileText aria-hidden="true" />
        </span>
        <span>
          <strong>{document.title}</strong>
          <div className="muted">{relativeTime(document.updated_at)}</div>
        </span>
      </span>
      <span className="badge">
        {document.relationship === "owner" ? (
          <UserRound aria-hidden="true" />
        ) : (
          <Users aria-hidden="true" />
        )}
        {document.relationship === "owner" ? "Owner" : "Shared"}
      </span>
    </Link>
  );
}

export function LibraryPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const fileInput = useRef<HTMLInputElement>(null);
  const [importError, setImportError] = useState("");
  const me = useQuery({ queryKey: ["me"], queryFn: currentUser });
  const library = useQuery({ queryKey: ["documents"], queryFn: listDocuments });

  const create = useMutation({
    mutationFn: createDocument,
    onSuccess: (document) => navigate(`/documents/${document.id}`),
  });

  async function onFile(file: File | undefined) {
    if (!file) {
      return;
    }
    const parsed = importFileSchema.safeParse(file);
    if (!parsed.success) {
      setImportError(parsed.error.issues[0]?.message ?? "That file cannot be imported.");
      return;
    }
    setImportError("");
    try {
      const document = await importDocument(file);
      await queryClient.invalidateQueries({ queryKey: ["documents"] });
      navigate(`/documents/${document.id}`);
    } catch (error) {
      setImportError(error instanceof ApiError ? error.message : "That file could not be imported.");
    }
  }

  const grouped = groupLibrary(library.data ?? []);

  return (
    <div className="app-frame">
      <aside className="app-sidebar">
        <div className="brand">
          <BookOpen aria-hidden="true" />
          Folio
        </div>
        <div className="sidebar-actions">
          <button type="button" onClick={() => create.mutate()} disabled={create.isPending}>
            <FilePlus aria-hidden="true" />
            New document
          </button>
          <button type="button" className="secondary" onClick={() => fileInput.current?.click()}>
            <Upload aria-hidden="true" />
            Import
          </button>
          <input
            ref={fileInput}
            type="file"
            hidden
            accept=".txt,.md,.docx,text/plain,text/markdown,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            onChange={(event) => {
              void onFile(event.target.files?.[0]);
              event.target.value = "";
            }}
          />
        </div>
        <ImportLimits />
        <div className="sidebar-user">
          <div>
            <strong>{me.data?.name}</strong>
            <div className="muted">{me.data?.email}</div>
          </div>
          <button
            type="button"
            className="secondary"
            onClick={() => {
              void logout().then(() => {
                queryClient.clear();
                navigate("/sign-in");
              });
            }}
          >
            <LogOut aria-hidden="true" />
            Sign out
          </button>
        </div>
      </aside>
      <main className="app-main">
        <div className="library-header">
          <div>
            <h1>Documents</h1>
            <p className="muted">Open a draft, or start a new one from the sidebar.</p>
          </div>
        </div>
        {importError ? <p className="banner-error">{importError}</p> : null}
        {library.isError ? (
          <p className="banner-error">The library could not be loaded. Is the API running?</p>
        ) : null}
        {library.isLoading ? <p>Loading library…</p> : null}
        {!library.isLoading && (library.data?.length ?? 0) === 0 ? (
          <p className="muted">No documents yet. Create one or import a file.</p>
        ) : null}
        <section className="library-group">
          <h2>Yours</h2>
          <div className="doc-list">
            {grouped.yours.length === 0 ? <p className="muted">Nothing here yet.</p> : null}
            {grouped.yours.map((document) => (
              <DocumentCard key={document.id} document={document} />
            ))}
          </div>
        </section>
        <section className="library-group">
          <h2>Shared with you</h2>
          <div className="doc-list">
            {grouped.shared.length === 0 ? <p className="muted">Nothing shared yet.</p> : null}
            {grouped.shared.map((document) => (
              <DocumentCard key={document.id} document={document} />
            ))}
          </div>
        </section>
      </main>
    </div>
  );
}
