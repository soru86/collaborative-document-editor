/**
 * Import limits stay visible before the file picker opens: `.txt`, `.md`,
 * `.docx`, and 2 MB. Word images, tables, and comments are dropped.
 */

import { FileUp } from "lucide-react";

export function ImportLimits() {
  return (
    <p className="import-limits">
      <FileUp aria-hidden="true" />
      <span>
        Import a .txt, .md, and .docx file up to 2 MB. Word images, tables, and
        comments are dropped.
      </span>
    </p>
  );
}
