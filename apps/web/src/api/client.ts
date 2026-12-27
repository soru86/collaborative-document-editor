/**
 * Browser API client. Every successful payload is parsed with Zod so a
 * drifted response becomes an error state instead of a half-rendered page.
 */

import {
  commentListSchema,
  commentSchema,
  documentDetailSchema,
  documentListSchema,
  errorResponseSchema,
  userPublicSchema,
  versionListSchema,
  type CommentPublic,
  type DocumentDetail,
  type DocumentSummary,
  type UserPublic,
  type VersionPublic,
} from "./schemas";
import type { LoginPath, OpenApiUser } from "./contract";

export type LoginOperation = LoginPath;
export type GeneratedUser = OpenApiUser;

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

async function parseError(response: Response): Promise<ApiError> {
  const payload: unknown = await response.json().catch(() => null);
  const parsed = errorResponseSchema.safeParse(payload);
  if (parsed.success) {
    return new ApiError(response.status, parsed.data.error.code, parsed.data.error.message);
  }
  if (response.status === 422) {
    return new ApiError(422, "validation_error", "Check the highlighted fields.");
  }
  return new ApiError(response.status, "request_failed", "The request could not be completed.");
}

async function request(path: string, init?: RequestInit): Promise<Response> {
  const response = await fetch(path, {
    credentials: "include",
    ...init,
    headers: {
      ...(init?.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...init?.headers,
    },
  });
  if (!response.ok) {
    throw await parseError(response);
  }
  return response;
}

export async function login(email: string, password: string): Promise<UserPublic> {
  const response = await request("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
  return userPublicSchema.parse(await response.json());
}

export async function logout(): Promise<void> {
  await request("/api/auth/logout", { method: "POST" });
}

export async function currentUser(): Promise<UserPublic> {
  const response = await request("/api/auth/me");
  return userPublicSchema.parse(await response.json());
}

export async function listDocuments(): Promise<DocumentSummary[]> {
  const response = await request("/api/documents");
  return documentListSchema.parse(await response.json());
}

export async function createDocument(): Promise<DocumentDetail> {
  const response = await request("/api/documents", {
    method: "POST",
    body: JSON.stringify({}),
  });
  return documentDetailSchema.parse(await response.json());
}

export async function getDocument(id: string): Promise<DocumentDetail> {
  const response = await request(`/api/documents/${id}`);
  return documentDetailSchema.parse(await response.json());
}

export async function updateDocument(
  id: string,
  patch: { title?: string; content_html?: string },
): Promise<DocumentDetail> {
  const response = await request(`/api/documents/${id}`, {
    method: "PATCH",
    body: JSON.stringify(patch),
  });
  return documentDetailSchema.parse(await response.json());
}

export async function deleteDocument(id: string): Promise<void> {
  await request(`/api/documents/${id}`, { method: "DELETE" });
}

export async function importDocument(file: File): Promise<DocumentDetail> {
  const body = new FormData();
  body.append("file", file);
  const response = await request("/api/documents/import", {
    method: "POST",
    body,
  });
  return documentDetailSchema.parse(await response.json());
}

export async function shareDocument(id: string, email: string): Promise<void> {
  await request(`/api/documents/${id}/shares`, {
    method: "POST",
    body: JSON.stringify({ email }),
  });
}

export async function revokeShare(id: string, userId: string): Promise<void> {
  await request(`/api/documents/${id}/shares/${userId}`, { method: "DELETE" });
}

export async function listComments(id: string): Promise<CommentPublic[]> {
  const response = await request(`/api/documents/${id}/comments`);
  return commentListSchema.parse(await response.json());
}

export async function createComment(
  id: string,
  body: string,
  parentId?: string,
): Promise<CommentPublic> {
  const response = await request(`/api/documents/${id}/comments`, {
    method: "POST",
    body: JSON.stringify(parentId ? { body, parent_id: parentId } : { body }),
  });
  return commentSchema.parse(await response.json());
}

export async function setCommentResolved(
  id: string,
  commentId: string,
  resolved: boolean,
): Promise<CommentPublic> {
  const response = await request(`/api/documents/${id}/comments/${commentId}`, {
    method: "PATCH",
    body: JSON.stringify({ resolved }),
  });
  return commentSchema.parse(await response.json());
}

export async function deleteComment(id: string, commentId: string): Promise<void> {
  await request(`/api/documents/${id}/comments/${commentId}`, { method: "DELETE" });
}

export async function listVersions(id: string): Promise<VersionPublic[]> {
  const response = await request(`/api/documents/${id}/versions`);
  return versionListSchema.parse(await response.json());
}

export async function restoreVersion(id: string, versionId: string): Promise<DocumentDetail> {
  const response = await request(`/api/documents/${id}/versions/${versionId}/restore`, {
    method: "POST",
  });
  return documentDetailSchema.parse(await response.json());
}

export function collabSocketUrl(documentId: string): string {
  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  return `${protocol}//${window.location.host}/api/documents/${documentId}/collab`;
}
