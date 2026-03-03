# 🌐 Self-Developing Browser

A **terminal-based web browser** built in Python. It fetches web pages via HTTP and renders their HTML content as styled, readable text directly in your terminal — no GUI required.

Built and evolved by the [Evolutor](https://github.com/evolutor) framework.

---

## ✨ Features

- **Fetch web pages** over HTTP/HTTPS with automatic redirect following
- **Render HTML** as rich, styled terminal output (bold, italic, links, lists, headings, and more)
- **Smart content extraction** — strips `<script>`, `<style>`, `<head>`, and other non-visible elements
- **Link display** — shows hyperlink URLs inline alongside anchor text
- **List rendering** — supports both ordered (`1. 2. 3.`) and unordered (`•`) lists
- **Image alt text** — displays `[image: alt text]` for images with `alt` attributes
- **HTML entity decoding** — properly handles `&amp;`, `&#169;`, and other entities
- **Graceful error handling** — clear messages for network errors, timeouts, invalid URLs, and HTTP errors
- **Beautiful output** — pages are displayed inside a styled Rich panel with the page title

---

## 📦 Installation

### Prerequisites

- Python **3.10** or later

### Install from source

```bash
git clone https://github.com/your-username/self-developing-browser.git
cd self-developing-browser
pip install -e .
```

This installs the `browser` command-line tool in your environment.

---

## 🚀 Usage

### Browse a web page

```bash
browser browse https://example.com
```

This fetches the page at the given URL and renders it in your terminal:

```
╭──────────────── Example Domain ─────────────────╮
│                                                  │
│  Example Domain                                  │
│                                                  │
│  This domain is for use in illustrative examples │
│  in documents. You may use this domain in        │
│  literature without prior coordination or asking │
│  for permission.                                 │
│                                                  │
│  More information... (https://www.iana.org/...)   │
│                                                  │
╰──────────────────────────────────────────────────╯
```

### More examples

```bash
# Fetch a specific page
browser browse https://example.com/about

# Fetch a page with query parameters
browser browse "https://example.com/search?q=hello"

# Show help
browser --help

# Show help for the browse command
browser browse --help
```

### Error handling

The browser provides clear, human-readable error messages:

```bash
# Invalid URL (missing scheme)
$ browser browse example.com
Error: Invalid URL: example.com. Please provide a valid http:// or https:// URL.

# Non-existent server
$ browser browse https://nonexistent.invalid
Error: Could not connect to https://nonexistent.invalid. Check your network connection and the URL.

# Server error
$ browser browse https://httpstat.us/500
Error: Server returned HTTP 500 for https://httpstat.us/500.
```

---

## 📚 Dependencies

| Package | Purpose |
|---------|---------|
| [httpx](https://www.python-httpx.org/) | HTTP client for fetching web pages (supports redirects, timeouts, custom headers) |
| [rich](https://rich.readthedocs.io/) | Terminal formatting — styled text, panels, and colors |
| [typer](https://typer.tiangolo.com/) | CLI framework for building the command-line interface |

All dependencies are installed automatically via `pip install -e .`.

### Development dependencies

For running tests, you'll also need:

```bash
pip install pytest pytest-httpx
```

---

## 🏗️ Project Structure

```
self-developing-browser/
├── src/
│   └── browser/                  # Main package
│       ├── __init__.py           # Package metadata and version (0.1.0)
│       ├── cli.py                # CLI entry point (Typer app with `browse` command)
│       ├── fetcher.py            # HTTP fetching utilities (httpx-based)
│       └── renderer.py           # HTML-to-terminal rendering (Rich-based)
├── tests/
│   ├── __init__.py
│   ├── test_cli.py               # CLI command tests (URL validation, error handling)
│   ├── test_fetcher.py           # HTTP fetcher tests (responses, errors, redirects)
│   └── test_renderer.py         # Renderer tests (HTML parsing, styling, edge cases)
├── .benchmarks/                  # Performance benchmarks (empty)
├── .evolutor.toml                # Evolutor framework configuration
├── pyproject.toml                # Project build configuration (hatchling)
└── README.md                     # This file
```

### Module overview

#### `browser.cli` — Command-Line Interface

The CLI is built with [Typer](https://typer.tiangolo.com/) and exposes a single `browse` command. It:

1. Validates the provided URL (must be `http://` or `https://`)
2. Delegates fetching to `browser.fetcher`
3. Delegates rendering to `browser.renderer`
4. Catches and reports network errors with user-friendly messages

#### `browser.fetcher` — HTTP Fetcher

Handles all HTTP communication using [httpx](https://www.python-httpx.org/):

- Sends GET requests with a custom `User-Agent` header (`SelfDevelopingBrowser/0.1.0`)
- Follows redirects automatically
- Configurable timeout (default: 30 seconds)
- Raises typed exceptions for different failure modes (status errors, timeouts, connection errors)

#### `browser.renderer` — HTML Renderer

Converts raw HTML into styled terminal output using Python's built-in `html.parser` and [Rich](https://rich.readthedocs.io/):

- **Hidden elements**: Strips `<script>`, `<style>`, `<head>`, `<noscript>`, `<template>`
- **Block elements**: Adds line breaks around `<p>`, `<div>`, `<section>`, etc.
- **Headings**: Renders `<h1>`–`<h6>` in bold with spacing
- **Inline styles**: `<b>`/`<strong>` → bold, `<em>`/`<i>` → italic, `<code>` → cyan, etc.
- **Links**: Shows anchor text in blue underline, followed by the URL in parentheses
- **Lists**: Bullet points (`•`) for `<ul>`, numbered items for `<ol>`
- **Special elements**: `<br>` → newline, `<hr>` → horizontal rule, `<img>` → alt text
- **Output**: Wraps everything in a Rich `Panel` with the page `<title>` as the panel title

---

## 🧪 Running Tests

```bash
# Install dev dependencies
pip install pytest pytest-httpx

# Run all tests
pytest

# Run tests with verbose output
pytest -v

# Run a specific test file
pytest tests/test_renderer.py

# Run a specific test class
pytest tests/test_cli.py::TestBrowseSuccess
```

---

## 📄 License

This project is open source. See the repository for license details.
