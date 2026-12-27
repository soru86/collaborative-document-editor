/**
 * Editor save states, live collaboration, comments, history, and sharing.
 * Autosave waits 800ms after the last edit. A missing document is shown as
 * not found, matching the API's 404 rule.
 */

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Collaboration from "@tiptap/extension-collaboration";
import CollaborationCaret from "@tiptap/extension-collaboration-caret";
import { EditorContent, useEditor } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import Underline from "@tiptap/extension-underline";
import {
  ArrowLeft,
  Bold,
  Check,
  Heading1,
  Heading2,
  History,
  Italic,
  List,
  ListOrdered,
  LoaderCircle,
  MessageSquare,
  Pilcrow,
  Share2,
  Trash2,
  Underline as UnderlineIcon,
  Users,
  X,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { WebsocketProvider } from "y-websocket";
import * as Y from "yjs";

import {
  ApiError,
  createComment,
  currentUser,
  deleteComment,
  deleteDocument,
  getDocument,
  listComments,
  listVersions,
  restoreVersion,
  revokeShare,
  setCommentResolved,
  shareDocument,
  updateDocument,
} from "../api/client";
import { titleSchema, type VersionPublic } from "../api/schemas";
import { CommentPanel } from "../components/CommentPanel";
import { HistoryPanel } from "../components/HistoryPanel";
import { SharePanel } from "../components/SharePanel";
import { isCollabResetClose } from "../lib/collabReset";
import { presenceLabel } from "../lib/presence";
import { saveStateLabel, type SaveState } from "../lib/saveState";

// Autosave waits for a short pause so a burst of keystrokes becomes one PATCH.
const AUTOSAVE_MS = 800;
const CARET_COLORS = ["#9a3412", "#1d4ed8", "#047857", "#7c3aed", "#be123c"];

function caretColor(userId: string): string {
  let hash = 0;
  for (const char of userId) {
    hash = (hash + char.charCodeAt(0)) % CARET_COLORS.length;
  }
  return CARET_COLORS[hash] ?? "#9a3412";
}

function collabServerUrl(documentId: string): string {
  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  return `${protocol}//${window.location.host}/api/documents/${documentId}`;
}

export function EditorPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const documentId = id ?? "";
  const me = useQuery({ queryKey: ["me"], queryFn: currentUser });
  const loaded = useQuery({
    queryKey: ["document", documentId],
    queryFn: () => getDocument(documentId),
    enabled: documentId.length > 0,
  });
  const comments = useQuery({
    queryKey: ["comments", documentId],
    queryFn: () => listComments(documentId),
    enabled: documentId.length > 0 && loaded.isSuccess,
    refetchInterval: 3000,
  });
  const versions = useQuery({
    queryKey: ["versions", documentId],
    queryFn: () => listVersions(documentId),
    enabled: documentId.length > 0 && loaded.isSuccess,
  });
  const [title, setTitle] = useState("");
  const [saveState, setSaveState] = useState<SaveState>("idle");
  const [shareOpen, setShareOpen] = useState(false);
  const [commentsOpen, setCommentsOpen] = useState(false);
  const [historyOpen, setHistoryOpen] = useState(false);
  const [preview, setPreview] = useState<VersionPublic | null>(null);
  const [shareError, setShareError] = useState("");
  const [peers, setPeers] = useState<string[]>([]);
  const [collabEpoch, setCollabEpoch] = useState(0);
  const timer = useRef<number | null>(null);
  const latestHtml = useRef("<p></p>");
  const hydratedId = useRef<string | null>(null);
  const seeded = useRef(false);

  const [session, setSession] = useState<{ ydoc: Y.Doc; provider: WebsocketProvider } | null>(
    null,
  );

  useEffect(() => {
    if (!documentId) {
      return;
    }
    // Create the room in an effect so React StrictMode remounts get a live
    // Y.Doc and socket instead of a destroyed memoized instance.
    const ydoc = new Y.Doc();
    const provider = new WebsocketProvider(collabServerUrl(documentId), "collab", ydoc);
    setSession({ ydoc, provider });
    return () => {
      provider.destroy();
      ydoc.destroy();
      setSession(null);
    };
  }, [documentId, collabEpoch]);

  const ydoc = session?.ydoc ?? null;
  const provider = session?.provider ?? null;

  useEffect(() => {
    if (!provider) {
      return;
    }
    const onClose = (event: CloseEvent | null) => {
      if (!isCollabResetClose(event?.code)) {
        return;
      }
      // Restore dropped the room. Tear down this Y.Doc so a reconnect
      // cannot push the pre-restore text back over the snapshot.
      if (timer.current !== null) {
        window.clearTimeout(timer.current);
        timer.current = null;
      }
      hydratedId.current = null;
      seeded.current = false;
      void queryClient.invalidateQueries({ queryKey: ["document", documentId] }).then(() => {
        setCollabEpoch((value) => value + 1);
      });
    };
    provider.on("connection-close", onClose);
    return () => {
      provider.off("connection-close", onClose);
    };
  }, [documentId, provider, queryClient]);

  useEffect(() => {
    if (!provider || !me.data) {
      return;
    }
    const awareness = provider.awareness;
    const refresh = () => {
      const names: string[] = [];
      awareness.getStates().forEach((state, clientId) => {
        if (clientId === awareness.clientID) {
          return;
        }
        const user = state.user as { name?: string } | undefined;
        if (user?.name) {
          names.push(user.name);
        }
      });
      setPeers(names);
    };
    awareness.on("change", refresh);
    refresh();
    return () => {
      awareness.off("change", refresh);
    };
  }, [me.data, provider]);

  const editor = useEditor(
    {
      extensions: [
        StarterKit.configure({
          heading: { levels: [1, 2] },
          undoRedo: false,
        }),
        Underline,
        ...(ydoc ? [Collaboration.configure({ document: ydoc })] : []),
        ...(provider && me.data
          ? [
              CollaborationCaret.configure({
                provider,
                user: { name: me.data.name, color: caretColor(me.data.id) },
              }),
            ]
          : []),
      ],
      immediatelyRender: false,
      onUpdate: ({ editor: instance }) => {
        latestHtml.current = instance.getHTML();
        scheduleSave();
      },
    },
    [provider, ydoc, me.data?.id],
  );

  useEffect(() => {
    if (!loaded.data || !editor || !provider || !ydoc) {
      return;
    }
    if (hydratedId.current === `${loaded.data.id}:${collabEpoch}`) {
      return;
    }
    const seed = () => {
      if (seeded.current) {
        return;
      }
      seeded.current = true;
      hydratedId.current = `${loaded.data.id}:${collabEpoch}`;
      setTitle(loaded.data.title);
      latestHtml.current = loaded.data.content_html;
      if (ydoc.getXmlFragment("default").length === 0) {
        editor.commands.setContent(loaded.data.content_html);
      } else {
        latestHtml.current = editor.getHTML();
      }
    };
    if (provider.synced) {
      seed();
      return;
    }
    provider.on("sync", seed);
    return () => {
      provider.off("sync", seed);
    };
  }, [collabEpoch, editor, loaded.data, provider, ydoc]);

  useEffect(() => {
    seeded.current = false;
  }, [collabEpoch, documentId]);

  async function persist(patch: { title?: string; content_html?: string }) {
    setSaveState("saving");
    try {
      const saved = await updateDocument(documentId, patch);
      queryClient.setQueryData(["document", documentId], saved);
      await queryClient.invalidateQueries({ queryKey: ["versions", documentId] });
      setSaveState("saved");
    } catch {
      setSaveState("error");
    }
  }

  function scheduleSave() {
    if (timer.current !== null) {
      window.clearTimeout(timer.current);
    }
    timer.current = window.setTimeout(() => {
      void persist({ content_html: latestHtml.current });
    }, AUTOSAVE_MS);
  }

  const share = useMutation({
    mutationFn: (email: string) => shareDocument(documentId, email),
    onSuccess: async () => {
      setShareError("");
      await queryClient.invalidateQueries({ queryKey: ["document", documentId] });
    },
    onError: (error: unknown) => {
      setShareError(error instanceof ApiError ? error.message : "Could not share.");
    },
  });

  if (loaded.isLoading || me.isLoading || !session) {
    return (
      <p className="shell save-status">
        <LoaderCircle className="spin" aria-hidden="true" />
        Opening document…
      </p>
    );
  }
  if (loaded.isError || !loaded.data || !me.data) {
    return (
      <main className="shell stack">
        <p>Document not found.</p>
        <Link to="/">Back to library</Link>
      </main>
    );
  }

  const document = loaded.data;
  const here = presenceLabel(peers);
  const railOpen = commentsOpen || historyOpen;

  return (
    <main className="editor-app">
      <div className="editor-top">
        <Link className="back-link" to="/">
          <ArrowLeft aria-hidden="true" />
          Library
        </Link>
        <input
          className="title-input"
          aria-label="Document title"
          value={title}
          onChange={(event) => {
            const next = event.target.value;
            setTitle(next);
            const parsed = titleSchema.safeParse(next);
            if (parsed.success) {
              void persist({ title: parsed.data });
            }
          }}
          onBlur={() => {
            const parsed = titleSchema.safeParse(title);
            if (!parsed.success) {
              setTitle(document.title);
            }
          }}
        />
        {saveState === "error" ? (
          <button
            type="button"
            className="save-status error"
            onClick={() => {
              void persist({ content_html: latestHtml.current, title });
            }}
          >
            {saveStateLabel(saveState)}
          </button>
        ) : saveState !== "idle" ? (
          <span className="save-status">
            {saveState === "saving" ? (
              <LoaderCircle className="spin" aria-hidden="true" />
            ) : (
              <Check aria-hidden="true" />
            )}
            {saveStateLabel(saveState)}
          </span>
        ) : null}
        {here ? (
          <span className="presence">
            <Users aria-hidden="true" />
            {here}
          </span>
        ) : null}
        <div className="editor-actions">
          <button
            type="button"
            className="secondary"
            onClick={() => {
              setCommentsOpen((open) => !open);
              setHistoryOpen(false);
              setPreview(null);
            }}
          >
            <MessageSquare aria-hidden="true" />
            Comments
          </button>
          <button
            type="button"
            className="secondary"
            onClick={() => {
              setHistoryOpen((open) => !open);
              setCommentsOpen(false);
            }}
          >
            <History aria-hidden="true" />
            History
          </button>
          <button type="button" className="secondary" onClick={() => setShareOpen(true)}>
            <Share2 aria-hidden="true" />
            Share
          </button>
          {document.relationship === "owner" ? (
            <button
              type="button"
              className="danger"
              onClick={() => {
                void deleteDocument(documentId).then(() => navigate("/"));
              }}
            >
              <Trash2 aria-hidden="true" />
              Delete
            </button>
          ) : null}
        </div>
      </div>
      <div className="toolbar">
        <button
          type="button"
          className={editor?.isActive("bold") ? "active" : ""}
          onClick={() => editor?.chain().focus().toggleBold().run()}
          aria-label="Bold"
          title="Bold"
        >
          <Bold aria-hidden="true" />
        </button>
        <button
          type="button"
          className={editor?.isActive("italic") ? "active" : ""}
          onClick={() => editor?.chain().focus().toggleItalic().run()}
          aria-label="Italic"
          title="Italic"
        >
          <Italic aria-hidden="true" />
        </button>
        <button
          type="button"
          className={editor?.isActive("underline") ? "active" : ""}
          onClick={() => editor?.chain().focus().toggleUnderline().run()}
          aria-label="Underline"
          title="Underline"
        >
          <UnderlineIcon aria-hidden="true" />
        </button>
        <span className="toolbar-rule" />
        <button
          type="button"
          className={editor?.isActive("paragraph") ? "active" : ""}
          onClick={() => editor?.chain().focus().setParagraph().run()}
          aria-label="Paragraph"
          title="Paragraph"
        >
          <Pilcrow aria-hidden="true" />
        </button>
        <button
          type="button"
          className={editor?.isActive("heading", { level: 1 }) ? "active" : ""}
          onClick={() => editor?.chain().focus().toggleHeading({ level: 1 }).run()}
          aria-label="Heading 1"
          title="Heading 1"
        >
          <Heading1 aria-hidden="true" />
        </button>
        <button
          type="button"
          className={editor?.isActive("heading", { level: 2 }) ? "active" : ""}
          onClick={() => editor?.chain().focus().toggleHeading({ level: 2 }).run()}
          aria-label="Heading 2"
          title="Heading 2"
        >
          <Heading2 aria-hidden="true" />
        </button>
        <span className="toolbar-rule" />
        <button
          type="button"
          className={editor?.isActive("bulletList") ? "active" : ""}
          onClick={() => editor?.chain().focus().toggleBulletList().run()}
          aria-label="Bullets"
          title="Bullets"
        >
          <List aria-hidden="true" />
        </button>
        <button
          type="button"
          className={editor?.isActive("orderedList") ? "active" : ""}
          onClick={() => editor?.chain().focus().toggleOrderedList().run()}
          aria-label="Numbers"
          title="Numbers"
        >
          <ListOrdered aria-hidden="true" />
        </button>
      </div>
      <div className={railOpen ? "editor-body with-rail" : "editor-body"}>
        <div className="canvas-wrap">
          <div className="paper">
            <EditorContent editor={editor} />
          </div>
        </div>
        {commentsOpen ? (
          <aside className="side-rail" role="dialog" aria-label="Comments">
            <div className="side-rail-header">
              <strong>
                <MessageSquare aria-hidden="true" />
                Comments
              </strong>
              <button
                type="button"
                className="ghost"
                aria-label="Close"
                onClick={() => setCommentsOpen(false)}
              >
                <X aria-hidden="true" />
              </button>
            </div>
            <div className="side-rail-body">
              <CommentPanel
                comments={comments.data ?? []}
                currentUserId={me.data.id}
                relationship={document.relationship}
                onAdd={(body, parentId) => {
                  void createComment(documentId, body, parentId).then(() =>
                    queryClient.invalidateQueries({ queryKey: ["comments", documentId] }),
                  );
                }}
                onResolve={(commentId, resolved) => {
                  void setCommentResolved(documentId, commentId, resolved).then(() =>
                    queryClient.invalidateQueries({ queryKey: ["comments", documentId] }),
                  );
                }}
                onDelete={(commentId) => {
                  void deleteComment(documentId, commentId).then(() =>
                    queryClient.invalidateQueries({ queryKey: ["comments", documentId] }),
                  );
                }}
              />
            </div>
          </aside>
        ) : null}
        {historyOpen ? (
          <aside className="side-rail" role="dialog" aria-label="Version history">
            <div className="side-rail-header">
              <strong>
                <History aria-hidden="true" />
                History
              </strong>
              <button
                type="button"
                className="ghost"
                aria-label="Close"
                onClick={() => {
                  setHistoryOpen(false);
                  setPreview(null);
                }}
              >
                <X aria-hidden="true" />
              </button>
            </div>
            <div className="side-rail-body">
              <HistoryPanel
                versions={versions.data ?? []}
                preview={preview}
                onPreview={setPreview}
                onRestore={(versionId) => {
                  if (timer.current !== null) {
                    window.clearTimeout(timer.current);
                    timer.current = null;
                  }
                  void restoreVersion(documentId, versionId).then(async (saved) => {
                    queryClient.setQueryData(["document", documentId], saved);
                    await queryClient.invalidateQueries({ queryKey: ["versions", documentId] });
                    setTitle(saved.title);
                    latestHtml.current = saved.content_html;
                    setPreview(null);
                    setHistoryOpen(false);
                    hydratedId.current = null;
                    setCollabEpoch((value) => value + 1);
                  });
                }}
              />
            </div>
          </aside>
        ) : null}
      </div>
      {shareOpen ? (
        <div
          className="dialog-backdrop"
          role="dialog"
          aria-label="Share document"
          onClick={() => setShareOpen(false)}
        >
          <div className="dialog-card" onClick={(event) => event.stopPropagation()}>
            <header>
              <strong>
                <Share2 aria-hidden="true" />
                Share
              </strong>
              <button
                type="button"
                className="ghost"
                aria-label="Close"
                onClick={() => setShareOpen(false)}
              >
                <X aria-hidden="true" />
              </button>
            </header>
            <SharePanel
              relationship={document.relationship}
              shares={document.shares}
              error={shareError}
              onShare={(email) => share.mutate(email)}
              onRevoke={(userId) => {
                void revokeShare(documentId, userId).then(() =>
                  queryClient.invalidateQueries({ queryKey: ["document", documentId] }),
                );
              }}
            />
          </div>
        </div>
      ) : null}
    </main>
  );
}
