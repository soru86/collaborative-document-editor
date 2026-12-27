/**
 * Client-side contracts. Each schema names the matching Pydantic model
 * in `apps/api/app/schemas.py`.
 */

import { z } from "zod";

const emailSchema = z
  .string()
  .trim()
  .toLowerCase()
  .regex(/^[^@\s]+@[^@\s]+\.[^@\s]+$/, "Enter a valid email address.");

/** Matches Pydantic `LoginRequest`. */
export const loginSchema = z.object({
  email: emailSchema,
  password: z.string().min(1, "Enter the password."),
});

/** Matches the title field on `DocumentCreate` and `DocumentUpdate`. */
export const titleSchema = z
  .string()
  .trim()
  .min(1, "Enter a title.")
  .max(200, "Title must be 200 characters or fewer.");

/** Matches Pydantic `ShareCreate`. */
export const shareEmailSchema = emailSchema;

const ALLOWED_EXTENSIONS = [".txt", ".md", ".docx"] as const;
const MAX_UPLOAD_BYTES = 2 * 1024 * 1024;

/** Matches the import handler: extension and 2 MB ceiling. */
export const importFileSchema = z.custom<File>((value) => value instanceof File).superRefine(
  (file, ctx) => {
    const name = file.name.toLowerCase();
    const allowed = ALLOWED_EXTENSIONS.some((ext) => name.endsWith(ext));
    if (!allowed) {
      ctx.addIssue({
        code: "custom",
        message: "Use a .txt, .md, or .docx file. Other types are not imported.",
      });
    }
    if (file.size > MAX_UPLOAD_BYTES) {
      ctx.addIssue({
        code: "custom",
        message: "Files must be 2 MB or smaller.",
      });
    }
    if (file.size === 0) {
      ctx.addIssue({
        code: "custom",
        message: "That file is empty.",
      });
    }
  },
);

/** Matches Pydantic `UserPublic`. */
export const userPublicSchema = z.object({
  id: z.string().uuid(),
  email: z.string(),
  name: z.string(),
});

/** Matches Pydantic `DocumentSummary`. */
export const documentSummarySchema = z.object({
  id: z.string().uuid(),
  title: z.string(),
  relationship: z.enum(["owner", "shared"]),
  owner_name: z.string(),
  updated_at: z.string(),
});

const sharePublicSchema = z.object({
  user_id: z.string().uuid(),
  email: z.string(),
  name: z.string(),
});

const attachmentPublicSchema = z.object({
  id: z.string().uuid(),
  filename: z.string(),
  byte_size: z.number(),
});

/** Matches Pydantic `DocumentDetail`. */
export const documentDetailSchema = z.object({
  id: z.string().uuid(),
  title: z.string(),
  content_html: z.string(),
  relationship: z.enum(["owner", "shared"]),
  owner_id: z.string().uuid(),
  owner_name: z.string(),
  updated_at: z.string(),
  shares: z.array(sharePublicSchema).nullable(),
  attachments: z.array(attachmentPublicSchema),
});

export const documentListSchema = z.array(documentSummarySchema);

/** Matches Pydantic `CommentPublic`. */
export const commentSchema = z.object({
  id: z.string().uuid(),
  document_id: z.string().uuid(),
  parent_id: z.string().uuid().nullable(),
  body: z.string(),
  author_id: z.string().uuid(),
  author_name: z.string(),
  resolved_at: z.string().nullable(),
  created_at: z.string(),
});

export const commentListSchema = z.array(commentSchema);

/** Matches Pydantic `CommentCreate`. */
export const commentBodySchema = z
  .string()
  .trim()
  .min(1, "Enter a comment.")
  .max(2000, "Comment must be 2000 characters or fewer.");

/** Matches Pydantic `VersionPublic`. */
export const versionSchema = z.object({
  id: z.string().uuid(),
  title: z.string(),
  content_html: z.string(),
  created_by_name: z.string(),
  created_at: z.string(),
});

export const versionListSchema = z.array(versionSchema);

export const errorResponseSchema = z.object({
  error: z.object({
    code: z.string(),
    message: z.string(),
  }),
});

export type UserPublic = z.infer<typeof userPublicSchema>;
export type DocumentSummary = z.infer<typeof documentSummarySchema>;
export type DocumentDetail = z.infer<typeof documentDetailSchema>;
export type SharePublic = z.infer<typeof sharePublicSchema>;
export type CommentPublic = z.infer<typeof commentSchema>;
export type VersionPublic = z.infer<typeof versionSchema>;
