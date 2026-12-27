"""Turn stored HTML into the Yjs XML TipTap Collaboration expects.

The first editor used to seed an empty room from HTML. Two editors opening
together both saw an empty fragment and both inserted, which duplicated the
document. The room now seeds once on the server before anyone syncs.
"""

from html.parser import HTMLParser
from typing import Any

from pycrdt import XmlElement, XmlFragment, XmlText

BLOCK_TAGS = {
    "p": "paragraph",
    "h1": "heading",
    "h2": "heading",
    "ul": "bulletList",
    "ol": "orderedList",
    "li": "listItem",
}
MARK_TAGS = {
    "strong": "bold",
    "b": "bold",
    "em": "italic",
    "i": "italic",
    "u": "underline",
}


class _HtmlToYjs(HTMLParser):
    """Walk sanitized HTML and append TipTap nodes to a Y.XmlFragment."""

    def __init__(self, fragment: XmlFragment) -> None:
        super().__init__(convert_charrefs=True)
        self._fragment = fragment
        self._stack: list[XmlElement | XmlFragment] = [fragment]
        self._marks: list[str] = []
        self._text: XmlText | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in MARK_TAGS:
            self._marks.append(MARK_TAGS[tag])
            return
        if tag == "br":
            self._append_break()
            return
        node_name = BLOCK_TAGS.get(tag)
        if node_name is None:
            return
        attributes: dict[str, str] = {}
        if tag == "h1":
            attributes["level"] = "1"
        elif tag == "h2":
            attributes["level"] = "2"
        elif tag == "ol":
            attributes["start"] = "1"
        element = XmlElement(node_name, attributes)
        self._parent().children.append(element)
        self._stack.append(element)
        self._text = None

    def handle_endtag(self, tag: str) -> None:
        if tag in MARK_TAGS:
            mark = MARK_TAGS[tag]
            if mark in self._marks:
                self._marks.reverse()
                self._marks.remove(mark)
                self._marks.reverse()
            return
        if tag in BLOCK_TAGS and len(self._stack) > 1:
            self._stack.pop()
            self._text = None

    def handle_data(self, data: str) -> None:
        if data == "":
            return
        parent = self._parent()
        if isinstance(parent, XmlFragment):
            paragraph = XmlElement("paragraph")
            parent.children.append(paragraph)
            self._stack.append(paragraph)
            parent = paragraph
        if self._text is None:
            self._text = XmlText()
            parent.children.append(self._text)
        attrs: dict[str, dict[str, str]] | None = {mark: {} for mark in self._marks} or None
        self._text.insert(len(self._text), data, attrs)

    def _append_break(self) -> None:
        parent = self._parent()
        if isinstance(parent, XmlFragment):
            paragraph = XmlElement("paragraph")
            parent.children.append(paragraph)
            self._stack.append(paragraph)
            parent = paragraph
        parent.children.append(XmlElement("hardBreak"))
        self._text = None

    def _parent(self) -> XmlElement | XmlFragment:
        return self._stack[-1]


def seed_ydoc_from_html(ydoc: Any, html: str) -> None:
    """Fill the default fragment from HTML when the room has no content yet."""

    fragment = ydoc.get("default", type=XmlFragment)
    if len(fragment.children) > 0:
        return
    parser = _HtmlToYjs(fragment)
    parser.feed(html or "<p></p>")
    parser.close()
    if len(fragment.children) == 0:
        fragment.children.append(XmlElement("paragraph"))
