"""HTML-to-terminal rendering utilities for the browser package."""

from __future__ import annotations

from html.parser import HTMLParser
from typing import List, Optional, Tuple

from rich.console import Console
from rich.panel import Panel
from rich.text import Text

# Tags whose content should be completely hidden from rendered output.
_HIDDEN_TAGS = frozenset({"script", "style", "head", "noscript", "template"})

# Block-level tags that should produce line breaks around their content.
_BLOCK_TAGS = frozenset(
    {
        "p",
        "div",
        "section",
        "article",
        "aside",
        "main",
        "header",
        "footer",
        "nav",
        "blockquote",
        "pre",
        "figure",
        "figcaption",
        "details",
        "summary",
        "table",
        "tr",
        "ul",
        "ol",
        "dl",
        "dt",
        "dd",
        "form",
        "fieldset",
        "address",
        "hgroup",
    }
)

# Heading tags – rendered with bold styling.
_HEADING_TAGS = frozenset({"h1", "h2", "h3", "h4", "h5", "h6"})

# Inline emphasis tags mapped to rich style strings.
_INLINE_STYLE_MAP = {
    "b": "bold",
    "strong": "bold",
    "i": "italic",
    "em": "italic",
    "u": "underline",
    "s": "strike",
    "del": "strike",
    "mark": "on yellow",
    "code": "bold cyan",
}


class _HTMLToTextParser(HTMLParser):
    """A streaming HTML parser that converts HTML into a list of styled text
    segments.

    Each segment is a ``(text, style)`` tuple where *style* is a rich style
    string (or empty string for unstyled text).
    """

    def __init__(self) -> None:
        super().__init__()
        self.segments: List[Tuple[str, str]] = []
        self._style_stack: List[str] = []
        self._hidden_depth: int = 0
        self._list_stack: List[str] = []  # "ul" or "ol"
        self._ol_counters: List[int] = []
        self._in_pre: bool = False
        self._title: str = ""
        self._in_title: bool = False

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _current_style(self) -> str:
        """Return the combined rich style from the current stack, excluding
        internal ``__href__:`` markers."""
        real = [s for s in self._style_stack if not s.startswith("__href__:")]
        return " ".join(real) if real else ""

    def _append(self, text: str, extra_style: str = "") -> None:
        if self._hidden_depth > 0 and not self._in_title:
            return
        style = self._current_style()
        if extra_style:
            style = f"{style} {extra_style}".strip()
        self.segments.append((text, style))

    def _append_newline(self) -> None:
        """Append a newline segment (for block boundaries)."""
        if self._hidden_depth > 0:
            return
        self.segments.append(("\n", ""))

    # ------------------------------------------------------------------
    # HTMLParser callbacks
    # ------------------------------------------------------------------

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        tag = tag.lower()

        # Track title – note: <title> lives inside <head> which is hidden,
        # but we still want to capture it via _in_title.
        if tag == "title":
            self._in_title = True
            return

        # Hidden content
        if tag in _HIDDEN_TAGS:
            self._hidden_depth += 1
            return

        if self._hidden_depth > 0:
            return

        # Block-level tags: ensure a newline before the block.
        if tag in _BLOCK_TAGS or tag in _HEADING_TAGS:
            self._append_newline()

        # Headings – push bold style
        if tag in _HEADING_TAGS:
            self._style_stack.append("bold")

        # Inline style tags
        if tag in _INLINE_STYLE_MAP:
            self._style_stack.append(_INLINE_STYLE_MAP[tag])

        # Links – push style and optionally store href
        if tag == "a":
            href = dict(attrs).get("href", "")
            self._style_stack.append("underline blue")
            if href:
                self._style_stack.append(f"__href__:{href}")

        # Line break
        if tag == "br":
            self._append_newline()

        # Horizontal rule
        if tag == "hr":
            self._append_newline()
            self._append("─" * 40, "dim")
            self._append_newline()

        # Lists
        if tag in ("ul", "ol"):
            self._list_stack.append(tag)
            if tag == "ol":
                self._ol_counters.append(0)
            self._append_newline()

        if tag == "li":
            if self._list_stack:
                if self._list_stack[-1] == "ol":
                    self._ol_counters[-1] += 1
                    self._append(f"  {self._ol_counters[-1]}. ", "bold")
                else:
                    self._append("  • ", "bold")
            else:
                self._append("  • ", "bold")

        # Preformatted text
        if tag == "pre":
            self._in_pre = True
            self._append_newline()

        # Images – show alt text
        if tag == "img":
            alt = dict(attrs).get("alt", "")
            if alt:
                self._append(f"[image: {alt}]", "dim italic")

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()

        # Title
        if tag == "title":
            self._in_title = False
            return

        # Hidden content
        if tag in _HIDDEN_TAGS:
            self._hidden_depth = max(0, self._hidden_depth - 1)
            return

        if self._hidden_depth > 0:
            return

        # Links – pop href marker and style, optionally show URL
        if tag == "a":
            href = ""
            if self._style_stack and self._style_stack[-1].startswith(
                "__href__:"
            ):
                href = self._style_stack.pop().removeprefix("__href__:")
            if (
                self._style_stack
                and self._style_stack[-1] == "underline blue"
            ):
                self._style_stack.pop()
            if href:
                self._append(f" ({href})", "dim")

        # Headings
        if tag in _HEADING_TAGS:
            if self._style_stack and self._style_stack[-1] == "bold":
                self._style_stack.pop()
            self._append_newline()

        # Inline styles
        if tag in _INLINE_STYLE_MAP:
            expected = _INLINE_STYLE_MAP[tag]
            if self._style_stack and self._style_stack[-1] == expected:
                self._style_stack.pop()

        # Block-level closing
        if tag in _BLOCK_TAGS:
            self._append_newline()

        # Lists
        if tag in ("ul", "ol"):
            if self._list_stack and self._list_stack[-1] == tag:
                self._list_stack.pop()
            if tag == "ol" and self._ol_counters:
                self._ol_counters.pop()

        if tag == "li":
            self._append_newline()

        # Preformatted text
        if tag == "pre":
            self._in_pre = False
            self._append_newline()

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self._title += data
            return

        if self._hidden_depth > 0:
            return

        if self._in_pre:
            self._append(data)
        else:
            # Collapse whitespace for normal text
            collapsed = " ".join(data.split())
            if collapsed:
                self._append(collapsed)

    def handle_entityref(self, name: str) -> None:
        from html import unescape

        char = unescape(f"&{name};")
        self.handle_data(char)

    def handle_charref(self, name: str) -> None:
        from html import unescape

        char = unescape(f"&#{name};")
        self.handle_data(char)


def html_to_text(html: str) -> Tuple[str, Text]:
    """Parse *html* and return ``(title, rich_text)``.

    Extracts readable text from raw HTML, stripping tags, suppressing hidden
    elements (``<script>``, ``<style>``, ``<head>``, ``<noscript>``), and
    applying inline rich styles for bold, italic, links, etc.

    Args:
        html: Raw HTML string.

    Returns:
        A tuple of ``(title, rich_text)`` where *title* is the content of the
        ``<title>`` element (empty string if absent) and *rich_text* is a
        :class:`rich.text.Text` object with inline styles applied.
    """
    parser = _HTMLToTextParser()
    parser.feed(html)

    rich_text = Text()
    for content, style in parser.segments:
        rich_text.append(content, style=style if style else None)

    title = parser._title.strip()
    return title, rich_text


def render_html(html: str, *, console: Optional[Console] = None) -> None:
    """Render raw HTML content as readable styled text in the terminal.

    The function parses the HTML, extracts readable text (stripping scripts,
    styles, and other non-visible elements), applies rich styling for inline
    formatting, and prints the result inside a :class:`rich.panel.Panel`.

    Args:
        html: Raw HTML string to render.
        console: Optional :class:`rich.console.Console` instance. A default
            one is created if not supplied.
    """
    if console is None:
        console = Console()

    title, rich_text = html_to_text(html)

    # Determine if the page has visible content.
    display_text = rich_text.plain.strip()
    if not display_text:
        console.print(
            Panel(
                "(empty page)",
                title=title or "Browser",
                border_style="dim",
            )
        )
        return

    # Trim leading/trailing newlines while preserving rich styles.
    plain = rich_text.plain
    start = 0
    while start < len(plain) and plain[start] in ("\n", "\r"):
        start += 1
    end = len(plain)
    while end > start and plain[end - 1] in ("\n", "\r"):
        end -= 1

    if start > 0 or end < len(plain):
        stripped = rich_text[start:end]
    else:
        stripped = rich_text

    panel = Panel(
        stripped,
        title=title or "Browser",
        border_style="green",
        padding=(1, 2),
    )
    console.print(panel)
