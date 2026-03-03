"""HTTP fetching utilities for the browser package."""

import httpx

DEFAULT_TIMEOUT = 30.0  # seconds
USER_AGENT = "SelfDevelopingBrowser/0.1.0"


def fetch_url(url: str) -> str:
    """Fetch the given URL and return the response text (HTML content).

    Performs an HTTP GET request with a reasonable timeout and User-Agent header.

    Args:
        url: The URL to fetch.

    Returns:
        The response body as a string.

    Raises:
        httpx.HTTPStatusError: If the server returns a non-2xx status code.
        httpx.ConnectError: If a connection to the server cannot be established.
        httpx.TimeoutException: If the request times out.
        httpx.RequestError: For any other request-level errors (e.g. DNS failure).
    """
    headers = {"User-Agent": USER_AGENT}

    try:
        with httpx.Client(
            timeout=httpx.Timeout(DEFAULT_TIMEOUT),
            headers=headers,
            follow_redirects=True,
        ) as client:
            response = client.get(url)
            response.raise_for_status()
            return response.text
    except httpx.HTTPStatusError:
        # Re-raise HTTP status errors (4xx / 5xx) as-is so callers can inspect
        # the response object via the exception.
        raise
    except httpx.RequestError:
        # Covers ConnectError, TimeoutException, and other transport-level
        # problems.  Re-raise so callers can handle them.
        raise
