/**
 * Zod contracts locked before the client parsers existed.
 * Each schema names the matching Pydantic model in `apps/api/app/schemas.py`.
 */

import { describe, expect, it } from "vitest";

import {
  commentListSchema,
  commentSchema,
  documentDetailSchema,
  importFileSchema,
  loginSchema,
  shareEmailSchema,
  titleSchema,
  versionListSchema,
  versionSchema,
} from "./schemas";

describe("loginSchema", () => {
  it("rejects a bad email", () => {
    const result = loginSchema.safeParse({ email: "not-an-email", password: "FolioDemo123" });
    expect(result.success).toBe(false);
  });

  it("accepts a seeded demo account", () => {
    const result = loginSchema.safeParse({
      email: "ava@ajaia.test",
      password: "FolioDemo123",
    });
    expect(result.success).toBe(true);
  });
});

describe("titleSchema", () => {
  it("rejects an empty title", () => {
    expect(titleSchema.safeParse("").success).toBe(false);
    expect(titleSchema.safeParse("   ").success).toBe(false);
  });

  it("accepts a normal title", () => {
    expect(titleSchema.safeParse("Sprint notes").success).toBe(true);
  });
});

describe("shareEmailSchema", () => {
  it("rejects a bad email", () => {
    expect(shareEmailSchema.safeParse("ben").success).toBe(false);
  });
});

describe("importFileSchema", () => {
  it("rejects a disallowed extension", () => {
    const file = new File(["hello"], "notes.pdf", { type: "application/pdf" });
    expect(importFileSchema.safeParse(file).success).toBe(false);
  });

  it("rejects a file over 2 MB", () => {
    const file = new File([new Uint8Array(2 * 1024 * 1024 + 1)], "notes.txt", {
      type: "text/plain",
    });
    expect(importFileSchema.safeParse(file).success).toBe(false);
  });

  it("accepts a small markdown file", () => {
    const file = new File(["# Hi"], "notes.md", { type: "text/markdown" });
    expect(importFileSchema.safeParse(file).success).toBe(true);
  });
});

describe("documentDetailSchema", () => {
  it("rejects a payload that does not match the contract", () => {
    expect(documentDetailSchema.safeParse({ id: "nope" }).success).toBe(false);
  });
});

describe("commentSchema", () => {
  it("rejects a payload that does not match the contract", () => {
    expect(commentSchema.safeParse({ id: "nope" }).success).toBe(false);
    expect(commentListSchema.safeParse([{ body: "Hi" }]).success).toBe(false);
  });
});

describe("versionSchema", () => {
  it("rejects a payload that does not match the contract", () => {
    expect(versionSchema.safeParse({ id: "nope" }).success).toBe(false);
    expect(versionListSchema.safeParse([{ title: "Draft" }]).success).toBe(false);
  });
});
