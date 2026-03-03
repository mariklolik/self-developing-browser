"""CLI entry point for the browser package."""

from __future__ import annotations

import typer
from rich.console import Console

import httpx

from browser import fetcher, renderer

app = typer.Typer(
    name="browser",
    help="A self-developing terminal browser.",
    add_completion=False,
)

_console = Console(stderr=True)


def _is_valid_url(url: str) -> bool:
    """Return True if *url* looks like a valid HTTP(S) URL."""
    try:
        parsed = httpx.URL(url)
        return parsed.scheme in ("http", "https") and bool(parsed.host)
    except (httpx.InvalidURL, Exception):
        return False


def _browse_impl(url: str) -> None:
    """Core browse logic: validate, fetch, and render *url*."""
    # Validate URL before attempting a network request.
    if not _is_valid_url(url):
        _console.print(
            f"[bold red]Error:[/bold red] Invalid URL: [yellow]{url}[/yellow]. "
            "Please provide a valid http:// or https:// URL."
        )
        raise typer.Exit(code=1)

    try:
        html = fetcher.fetch_url(url)
    except httpx.HTTPStatusError as exc:
        _console.print(
            f"[bold red]Error:[/bold red] Server returned "
            f"HTTP {exc.response.status_code} for [yellow]{url}[/yellow]."
        )
        raise typer.Exit(code=1)
    except httpx.TimeoutException:
        _console.print(
            f"[bold red]Error:[/bold red] Request to [yellow]{url}[/yellow] "
            "timed out. Please try again later."
        )
        raise typer.Exit(code=1)
    except httpx.ConnectError:
        _console.print(
            f"[bold red]Error:[/bold red] Could not connect to "
            f"[yellow]{url}[/yellow]. Check your network connection and the URL."
        )
        raise typer.Exit(code=1)
    except httpx.InvalidURL:
        _console.print(
            f"[bold red]Error:[/bold red] Invalid URL: [yellow]{url}[/yellow]. "
            "Please provide a valid http:// or https:// URL."
        )
        raise typer.Exit(code=1)
    except httpx.RequestError as exc:
        _console.print(
            f"[bold red]Error:[/bold red] Network error while fetching "
            f"[yellow]{url}[/yellow]: {exc}"
        )
        raise typer.Exit(code=1)
    except Exception as exc:  # pragma: no cover – unexpected errors
        _console.print(
            f"[bold red]Error:[/bold red] An unexpected error occurred: {exc}"
        )
        raise typer.Exit(code=1)

    renderer.render_html(html)


@app.command("browse")
def browse(
    url: str = typer.Argument(..., help="The URL to fetch and render."),
) -> None:
    """Fetch a URL and render its HTML content in the terminal."""
    _browse_impl(url)


# A second hidden command so Typer treats the app as a multi-command group,
# which enables the ``browser browse <URL>`` subcommand syntax.
@app.command("version", hidden=True)
def _version() -> None:
    """Print package version."""
    from browser import __version__

    _console.print(f"browser {__version__}")
