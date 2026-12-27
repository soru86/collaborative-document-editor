"""HTML allowlist applied before a document is stored or returned.

Import (plain text, Markdown, Word) and the editor all end up as HTML.
One sanitizer means a reload cannot resurrect a tag the editor does not
support. Images, scripts, and inline styles are not in the allowlist:
version 1 is text formatting only, and an image would be a stored blob
this version does not render.
"""

import nh3

# Tags the editor can round-trip: paragraphs, the two heading levels,
# bold, italic, underline, and both list types. `b` and `i` are accepted
# because Mammoth emits them for some Word runs; they are rewritten
# mentally as strong/em by the editor on the next save.
ALLOWED_TAGS = {"p", "br", "h1", "h2", "strong", "b", "em", "i", "u", "ul", "ol", "li"}

# No attributes. `class`, `style`, and `href` are how unexpected markup
# would survive the allowlist.
ALLOWED_ATTRIBUTES: dict[str, set[str]] = {tag: set() for tag in ALLOWED_TAGS}


def sanitize_html(raw: str) -> str:
    """Return safe HTML, or an empty paragraph when nothing visible remains."""

    cleaned = nh3.clean(raw, tags=ALLOWED_TAGS, attributes=ALLOWED_ATTRIBUTES).strip()
    if cleaned == "":
        return "<p></p>"
    return cleaned
