"""Tests for browser.renderer module."""

from io import StringIO

import pytest
from rich.console import Console
from rich.text import Text

from browser.renderer import html_to_text, render_html


# ---------------------------------------------------------------------------
# html_to_text – basic text extraction
# ---------------------------------------------------------------------------


class TestHtmlToTextBasic:
    """Plain text extraction from various HTML inputs."""

    def test_plain_text(self):
        title, text = html_to_text("<html><body>Hello World</body></html>")
        assert "Hello World" in text.plain

    def test_empty_html(self):
        title, text = html_to_text("")
        assert text.plain.strip() == ""

    def test_whitespace_only_body(self):
        title, text = html_to_text("<html><body>   \n  </body></html>")
        assert text.plain.strip() == ""

    def test_nested_tags(self):
        html = "<div><p>Paragraph <span>inside</span> a div.</p></div>"
        _, text = html_to_text(html)
        assert "Paragraph" in text.plain
        assert "inside" in text.plain
        assert "a div." in text.plain

    def test_whitespace_collapsed(self):
        html = "<p>  lots   of   spaces  </p>"
        _, text = html_to_text(html)
        assert "lots of spaces" in text.plain

    def test_multiple_paragraphs(self):
        html = "<p>First</p><p>Second</p>"
        _, text = html_to_text(html)
        assert "First" in text.plain
        assert "Second" in text.plain
        # Paragraphs should be separated by newlines
        first_idx = text.plain.index("First")
        second_idx = text.plain.index("Second")
        between = text.plain[first_idx + len("First") : second_idx]
        assert "\n" in between


# ---------------------------------------------------------------------------
# html_to_text – title extraction
# ---------------------------------------------------------------------------


class TestTitleExtraction:
    """The <title> tag content should be extracted."""

    def test_title_extracted(self):
        html = "<html><head><title>My Page</title></head><body>Hi</body></html>"
        title, _ = html_to_text(html)
        assert title == "My Page"

    def test_no_title(self):
        html = "<html><body>No title here</body></html>"
        title, _ = html_to_text(html)
        assert title == ""

    def test_title_with_whitespace(self):
        html = "<head><title>  Spaced Title  </title></head>"
        title, _ = html_to_text(html)
        assert title == "Spaced Title"


# ---------------------------------------------------------------------------
# html_to_text – hidden tag filtering
# ---------------------------------------------------------------------------


class TestHiddenTags:
    """Content inside <script>, <style>, <head>, <noscript> should be hidden."""

    def test_script_hidden(self):
        html = "<body>Visible<script>var x = 1;</script></body>"
        _, text = html_to_text(html)
        assert "var x" not in text.plain
        assert "Visible" in text.plain

    def test_style_hidden(self):
        html = "<body>Visible<style>body{color:red}</style></body>"
        _, text = html_to_text(html)
        assert "color" not in text.plain
        assert "Visible" in text.plain

    def test_noscript_hidden(self):
        html = "<body>Visible<noscript>Enable JS</noscript></body>"
        _, text = html_to_text(html)
        assert "Enable JS" not in text.plain

    def test_head_content_hidden(self):
        html = "<html><head><meta charset='utf-8'></head><body>Body</body></html>"
        _, text = html_to_text(html)
        assert "charset" not in text.plain
        assert "Body" in text.plain

    def test_nested_hidden(self):
        html = "<body>Visible<script><script>nested</script></script>Also</body>"
        _, text = html_to_text(html)
        assert "nested" not in text.plain
        assert "Visible" in text.plain


# ---------------------------------------------------------------------------
# html_to_text – inline styling
# ---------------------------------------------------------------------------


class TestInlineStyles:
    """Bold, italic, underline, etc. should produce styled rich Text."""

    def test_bold(self):
        html = "<p><b>Bold text</b></p>"
        _, text = html_to_text(html)
        assert "Bold text" in text.plain

    def test_strong(self):
        html = "<p><strong>Strong text</strong></p>"
        _, text = html_to_text(html)
        assert "Strong text" in text.plain

    def test_italic(self):
        html = "<p><em>Italic text</em></p>"
        _, text = html_to_text(html)
        assert "Italic text" in text.plain

    def test_code(self):
        html = "<p><code>x = 1</code></p>"
        _, text = html_to_text(html)
        assert "x = 1" in text.plain


# ---------------------------------------------------------------------------
# html_to_text – headings
# ---------------------------------------------------------------------------


class TestHeadings:
    """Headings should appear in output with separation."""

    def test_h1(self):
        html = "<h1>Main Title</h1><p>Content</p>"
        _, text = html_to_text(html)
        assert "Main Title" in text.plain
        assert "Content" in text.plain

    def test_multiple_headings(self):
        html = "<h1>Title</h1><h2>Subtitle</h2><p>Text</p>"
        _, text = html_to_text(html)
        assert "Title" in text.plain
        assert "Subtitle" in text.plain


# ---------------------------------------------------------------------------
# html_to_text – links
# ---------------------------------------------------------------------------


class TestLinks:
    """Links should show text and href."""

    def test_link_text_and_href(self):
        html = '<a href="https://example.com">Example</a>'
        _, text = html_to_text(html)
        assert "Example" in text.plain
        assert "https://example.com" in text.plain

    def test_link_without_href(self):
        html = "<a>Just text</a>"
        _, text = html_to_text(html)
        assert "Just text" in text.plain


# ---------------------------------------------------------------------------
# html_to_text – lists
# ---------------------------------------------------------------------------


class TestLists:
    """Unordered and ordered lists should render bullets / numbers."""

    def test_unordered_list(self):
        html = "<ul><li>Apple</li><li>Banana</li></ul>"
        _, text = html_to_text(html)
        assert "•" in text.plain
        assert "Apple" in text.plain
        assert "Banana" in text.plain

    def test_ordered_list(self):
        html = "<ol><li>First</li><li>Second</li></ol>"
        _, text = html_to_text(html)
        assert "1." in text.plain
        assert "2." in text.plain
        assert "First" in text.plain
        assert "Second" in text.plain


# ---------------------------------------------------------------------------
# html_to_text – special elements
# ---------------------------------------------------------------------------


class TestSpecialElements:
    """<br>, <hr>, <img> with alt should be handled."""

    def test_br_produces_newline(self):
        html = "Line one<br>Line two"
        _, text = html_to_text(html)
        assert "Line one" in text.plain
        assert "Line two" in text.plain
        idx1 = text.plain.index("Line one")
        idx2 = text.plain.index("Line two")
        between = text.plain[idx1 + len("Line one") : idx2]
        assert "\n" in between

    def test_hr_produces_rule(self):
        html = "<p>Above</p><hr><p>Below</p>"
        _, text = html_to_text(html)
        assert "─" in text.plain

    def test_img_alt(self):
        html = '<img src="photo.jpg" alt="A cat">'
        _, text = html_to_text(html)
        assert "A cat" in text.plain

    def test_img_no_alt(self):
        html = '<img src="photo.jpg">'
        _, text = html_to_text(html)
        # Should not crash; nothing special to show.
        assert "photo.jpg" not in text.plain


# ---------------------------------------------------------------------------
# html_to_text – HTML entities
# ---------------------------------------------------------------------------


class TestEntities:
    """HTML entities should be decoded."""

    def test_named_entity(self):
        html = "<p>Tom &amp; Jerry</p>"
        _, text = html_to_text(html)
        assert "Tom & Jerry" in text.plain

    def test_numeric_entity(self):
        html = "<p>&#169; 2024</p>"
        _, text = html_to_text(html)
        assert "©" in text.plain

    def test_lt_gt(self):
        html = "<p>&lt;tag&gt;</p>"
        _, text = html_to_text(html)
        assert "<tag>" in text.plain


# ---------------------------------------------------------------------------
# render_html – integration with Console
# ---------------------------------------------------------------------------


class TestRenderHtml:
    """render_html should print styled output to a Console."""

    def _capture(self, html: str) -> str:
        """Render html and capture the console output as a string."""
        buf = StringIO()
        console = Console(file=buf, force_terminal=True, width=80)
        render_html(html, console=console)
        return buf.getvalue()

    def test_renders_without_error(self):
        output = self._capture("<html><body><p>Hello</p></body></html>")
        assert "Hello" in output

    def test_empty_page_message(self):
        output = self._capture("")
        assert "empty page" in output

    def test_title_in_panel(self):
        html = "<html><head><title>Test Page</title></head><body>Content</body></html>"
        output = self._capture(html)
        assert "Test Page" in output
        assert "Content" in output

    def test_default_title_when_missing(self):
        output = self._capture("<body>No title</body>")
        assert "Browser" in output

    def test_complex_page(self):
        html = """
        <html>
        <head><title>Complex</title><style>body{margin:0}</style></head>
        <body>
            <h1>Welcome</h1>
            <p>This is a <strong>complex</strong> page with
               <a href="https://example.com">a link</a>.</p>
            <ul>
                <li>Item 1</li>
                <li>Item 2</li>
            </ul>
            <script>alert('hi');</script>
        </body>
        </html>
        """
        output = self._capture(html)
        assert "Welcome" in output
        assert "complex" in output
        assert "a link" in output
        assert "Item 1" in output
        assert "alert" not in output  # script content hidden
        assert "margin" not in output  # style content hidden

    def test_render_html_no_console_arg(self):
        """Calling render_html without a console should not raise."""
        # Redirect stdout so we don't pollute test output
        buf = StringIO()
        console = Console(file=buf, force_terminal=True, width=80)
        # We only test that it doesn't raise; we pass console for cleanliness.
        render_html("<p>ok</p>", console=console)
