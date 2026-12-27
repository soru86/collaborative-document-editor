/**
 * Generated OpenAPI types. Runtime parsing still goes through Zod in
 * `schemas.ts`. The generated file is committed and checked for drift.
 */

import type { components, paths } from "./schema";

export type OpenApiUser = components["schemas"]["UserPublic"];
export type OpenApiDocumentDetail = components["schemas"]["DocumentDetail"];
export type OpenApiDocumentSummary = components["schemas"]["DocumentSummary"];
export type LoginPath = paths["/api/auth/login"];
