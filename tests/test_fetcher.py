"""Tests for browser.fetcher module."""

import httpx
import pytest

from browser.fetcher import DEFAULT_TIMEOUT, USER_AGENT, fetch_url


def test_fetch_url_returns_html(httpx_mock):
    """fetch_url should return the response text on a 200 OK response."""
    httpx_mock.add_response(
        url="https://example.com",
        text="<html><body>Hello</body></html>",
    )

    result = fetch_url("https://example.com")
    assert result == "<html><body>Hello</body></html>"


def test_fetch_url_sends_user_agent(httpx_mock):
    """fetch_url should send the custom User-Agent header."""
    httpx_mock.add_response(url="https://example.com", text="ok")

    fetch_url("https://example.com")

    request = httpx_mock.get_request()
    assert request is not None
    assert request.headers["user-agent"] == USER_AGENT


def test_fetch_url_raises_on_404(httpx_mock):
    """fetch_url should raise HTTPStatusError on a 404 response."""
    httpx_mock.add_response(url="https://example.com/missing", status_code=404)

    with pytest.raises(httpx.HTTPStatusError) as exc_info:
        fetch_url("https://example.com/missing")

    assert exc_info.value.response.status_code == 404


def test_fetch_url_raises_on_500(httpx_mock):
    """fetch_url should raise HTTPStatusError on a 500 response."""
    httpx_mock.add_response(url="https://example.com/error", status_code=500)

    with pytest.raises(httpx.HTTPStatusError) as exc_info:
        fetch_url("https://example.com/error")

    assert exc_info.value.response.status_code == 500


def test_fetch_url_raises_on_connect_error(httpx_mock):
    """fetch_url should raise ConnectError when the connection fails."""
    httpx_mock.add_exception(
        httpx.ConnectError("Connection refused"),
        url="https://unreachable.invalid",
    )

    with pytest.raises(httpx.ConnectError):
        fetch_url("https://unreachable.invalid")


def test_fetch_url_raises_on_timeout(httpx_mock):
    """fetch_url should raise TimeoutException when the request times out."""
    httpx_mock.add_exception(
        httpx.ReadTimeout("Read timed out"),
        url="https://slow.invalid",
    )

    with pytest.raises(httpx.TimeoutException):
        fetch_url("https://slow.invalid")


def test_fetch_url_follows_redirects(httpx_mock):
    """fetch_url should follow redirects and return the final response text."""
    httpx_mock.add_response(
        url="https://example.com/old",
        status_code=301,
        headers={"Location": "https://example.com/new"},
    )
    httpx_mock.add_response(
        url="https://example.com/new",
        text="<html>Redirected</html>",
    )

    result = fetch_url("https://example.com/old")
    assert result == "<html>Redirected</html>"


def test_default_timeout_is_reasonable():
    """The default timeout should be a positive number of seconds."""
    assert DEFAULT_TIMEOUT > 0
    assert DEFAULT_TIMEOUT <= 60
