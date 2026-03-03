"""Tests for browser.cli module."""

from unittest.mock import MagicMock, patch

import httpx
import pytest
from typer import Exit
from typer.testing import CliRunner

from browser.cli import _is_valid_url, app, browse

runner = CliRunner()


# ---------------------------------------------------------------------------
# URL validation helper
# ---------------------------------------------------------------------------


class TestIsValidUrl:
    """Tests for the _is_valid_url helper."""

    def test_valid_https_url(self):
        assert _is_valid_url("https://example.com") is True

    def test_valid_http_url(self):
        assert _is_valid_url("http://example.com") is True

    def test_valid_url_with_path(self):
        assert _is_valid_url("https://example.com/page") is True

    def test_valid_url_with_query(self):
        assert _is_valid_url("https://example.com/search?q=hello") is True

    def test_invalid_no_scheme(self):
        assert _is_valid_url("example.com") is False

    def test_invalid_ftp_scheme(self):
        assert _is_valid_url("ftp://files.example.com") is False

    def test_invalid_empty_string(self):
        assert _is_valid_url("") is False

    def test_invalid_just_scheme(self):
        assert _is_valid_url("https://") is False

    def test_invalid_random_text(self):
        assert _is_valid_url("not a url at all") is False


# ---------------------------------------------------------------------------
# browse command – success path
# ---------------------------------------------------------------------------


class TestBrowseSuccess:
    """Tests for the happy path of the browse command."""

    @patch("browser.cli.renderer")
    @patch("browser.cli.fetcher")
    def test_browse_fetches_and_renders(self, mock_fetcher, mock_renderer):
        """browse should call fetch_url then render_html on success."""
        mock_fetcher.fetch_url.return_value = "<html><body>Hello</body></html>"

        result = runner.invoke(app, ["browse", "https://example.com"])

        assert result.exit_code == 0
        mock_fetcher.fetch_url.assert_called_once_with("https://example.com")
        mock_renderer.render_html.assert_called_once_with(
            "<html><body>Hello</body></html>"
        )

    @patch("browser.cli.renderer")
    @patch("browser.cli.fetcher")
    def test_browse_passes_html_to_renderer(self, mock_fetcher, mock_renderer):
        """The exact HTML from fetcher should be forwarded to renderer."""
        html = "<html><head><title>Test</title></head><body><p>Content</p></body></html>"
        mock_fetcher.fetch_url.return_value = html

        result = runner.invoke(app, ["browse", "https://example.com/page"])

        assert result.exit_code == 0
        mock_renderer.render_html.assert_called_once_with(html)


# ---------------------------------------------------------------------------
# browse command – invalid URL
# ---------------------------------------------------------------------------


class TestBrowseInvalidUrl:
    """Tests for the browse command with invalid URLs."""

    def test_invalid_url_no_scheme(self):
        result = runner.invoke(app, ["browse", "example.com"])
        assert result.exit_code == 1
        assert "Invalid URL" in result.output

    def test_invalid_url_empty_string(self):
        result = runner.invoke(app, ["browse", ""])
        assert result.exit_code == 1
        assert "Invalid URL" in result.output

    def test_invalid_url_random_text(self):
        result = runner.invoke(app, ["browse", "not-a-url"])
        assert result.exit_code == 1
        assert "Invalid URL" in result.output

    def test_invalid_url_ftp_scheme(self):
        result = runner.invoke(app, ["browse", "ftp://files.example.com/data"])
        assert result.exit_code == 1
        assert "Invalid URL" in result.output


# ---------------------------------------------------------------------------
# browse command – HTTP status errors
# ---------------------------------------------------------------------------


class TestBrowseHttpStatusError:
    """Tests for HTTP status error handling."""

    @patch("browser.cli.fetcher")
    def test_404_error(self, mock_fetcher):
        response = httpx.Response(404, request=httpx.Request("GET", "https://example.com/missing"))
        mock_fetcher.fetch_url.side_effect = httpx.HTTPStatusError(
            "Not Found", request=response.request, response=response
        )

        result = runner.invoke(app, ["browse", "https://example.com/missing"])

        assert result.exit_code == 1
        assert "404" in result.output

    @patch("browser.cli.fetcher")
    def test_500_error(self, mock_fetcher):
        response = httpx.Response(500, request=httpx.Request("GET", "https://example.com/error"))
        mock_fetcher.fetch_url.side_effect = httpx.HTTPStatusError(
            "Server Error", request=response.request, response=response
        )

        result = runner.invoke(app, ["browse", "https://example.com/error"])

        assert result.exit_code == 1
        assert "500" in result.output

    @patch("browser.cli.fetcher")
    def test_403_error(self, mock_fetcher):
        response = httpx.Response(403, request=httpx.Request("GET", "https://example.com/secret"))
        mock_fetcher.fetch_url.side_effect = httpx.HTTPStatusError(
            "Forbidden", request=response.request, response=response
        )

        result = runner.invoke(app, ["browse", "https://example.com/secret"])

        assert result.exit_code == 1
        assert "403" in result.output


# ---------------------------------------------------------------------------
# browse command – timeout errors
# ---------------------------------------------------------------------------


class TestBrowseTimeout:
    """Tests for timeout error handling."""

    @patch("browser.cli.fetcher")
    def test_timeout_error(self, mock_fetcher):
        mock_fetcher.fetch_url.side_effect = httpx.ReadTimeout(
            "Read timed out"
        )

        result = runner.invoke(app, ["browse", "https://slow.example.com"])

        assert result.exit_code == 1
        assert "timed out" in result.output

    @patch("browser.cli.fetcher")
    def test_connect_timeout(self, mock_fetcher):
        mock_fetcher.fetch_url.side_effect = httpx.ConnectTimeout(
            "Connect timed out"
        )

        result = runner.invoke(app, ["browse", "https://slow.example.com"])

        assert result.exit_code == 1
        assert "timed out" in result.output


# ---------------------------------------------------------------------------
# browse command – connection errors
# ---------------------------------------------------------------------------


class TestBrowseConnectionError:
    """Tests for connection error handling."""

    @patch("browser.cli.fetcher")
    def test_connect_error(self, mock_fetcher):
        mock_fetcher.fetch_url.side_effect = httpx.ConnectError(
            "Connection refused"
        )

        result = runner.invoke(app, ["browse", "https://unreachable.example.com"])

        assert result.exit_code == 1
        assert "Could not connect" in result.output


# ---------------------------------------------------------------------------
# browse command – general request errors
# ---------------------------------------------------------------------------


class TestBrowseRequestError:
    """Tests for general request error handling."""

    @patch("browser.cli.fetcher")
    def test_generic_request_error(self, mock_fetcher):
        mock_fetcher.fetch_url.side_effect = httpx.RequestError(
            "DNS resolution failed",
            request=httpx.Request("GET", "https://nonexistent.invalid"),
        )

        result = runner.invoke(app, ["browse", "https://nonexistent.invalid"])

        assert result.exit_code == 1
        assert "Network error" in result.output

    @patch("browser.cli.fetcher")
    def test_invalid_url_from_httpx(self, mock_fetcher):
        mock_fetcher.fetch_url.side_effect = httpx.InvalidURL(
            "Invalid URL"
        )

        result = runner.invoke(app, ["browse", "https://valid-looking.example.com"])

        assert result.exit_code == 1
        assert "Invalid URL" in result.output


# ---------------------------------------------------------------------------
# browse command – no arguments
# ---------------------------------------------------------------------------


class TestBrowseNoArgs:
    """Tests for missing arguments."""

    def test_no_url_argument(self):
        result = runner.invoke(app, ["browse"])
        assert result.exit_code != 0


# ---------------------------------------------------------------------------
# app structure
# ---------------------------------------------------------------------------


class TestAppStructure:
    """Tests for the Typer app configuration."""

    def test_app_is_typer_instance(self):
        import typer
        assert isinstance(app, typer.Typer)

    def test_help_flag(self):
        result = runner.invoke(app, ["--help"])
        assert result.exit_code == 0
        assert "browse" in result.output.lower() or "url" in result.output.lower()

    def test_browse_help(self):
        result = runner.invoke(app, ["browse", "--help"])
        # Might show help if browse is a subcommand, or may not exist as
        # explicit subcommand if it's the default. Either way, shouldn't crash.
        assert result.exit_code == 0
