/**
 * Library grouping rule: owner documents under Yours, shared documents
 * under Shared with you. The API already tags each item with `relationship`.
 */

import type { DocumentSummary } from "../api/schemas";

export function groupLibrary(documents: DocumentSummary[]): {
  yours: DocumentSummary[];
  shared: DocumentSummary[];
} {
  return {
    yours: documents.filter((item) => item.relationship === "owner"),
    shared: documents.filter((item) => item.relationship === "shared"),
  };
}
