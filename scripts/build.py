#!/usr/bin/env python3
"""Fetch the Miniconda repository index and emit structured JSON.

The Anaconda index (https://repo.anaconda.com/miniconda/) is a simple HTML
table with columns: Filename, Size, Last Modified, SHA256. Each filename
encodes the distribution, Python version, conda version, OS and architecture,
e.g. ``Miniconda3-py313_26.3.2-2-Windows-x86_64.exe``.

This script parses that table (stdlib only, no third-party deps), decodes each
filename into structured fields and writes ``site/data.json``. The static
``site/index.html`` page renders/sorts/filters that JSON in the browser.
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen

INDEX_URL = "https://repo.anaconda.com/miniconda/"
OUTPUT = Path(__file__).resolve().parent.parent / "site" / "data.json"

# Miniconda3-py313_26.3.2-2-Windows-x86_64.exe
# Miniconda3-latest-Linux-x86_64.sh
# Miniconda3-4.7.12-Linux-x86_64.sh        (older: no py prefix)
# Miniconda2-py27_4.8.3-Linux-x86_64.sh
FILENAME_RE = re.compile(
    r"^(?P<dist>Miniconda[23]?|Anaconda[23]?)"
    r"-(?P<ver>.+)"
    r"-(?P<os>Windows|MacOSX|Linux)"
    r"-(?P<arch>[^.]+)"
    r"\.(?P<ext>sh|exe|pkg|bat)$"
)
PY_RE = re.compile(r"^py(?P<major>\d)(?P<minor>\d+)_(?P<conda>.+)$")

_SIZE_UNITS = {"B": 1, "K": 1024, "M": 1024**2, "G": 1024**3, "T": 1024**4}


class IndexParser(HTMLParser):
    """Collect rows of (filename, size, last_modified, sha256) from the table."""

    def __init__(self) -> None:
        super().__init__()
        self.rows: list[list[str]] = []
        self._in_td = False
        self._cells: list[str] = []
        self._buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "tr":
            self._cells = []
        elif tag == "td":
            self._in_td = True
            self._buf = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "td":
            self._in_td = False
            self._cells.append("".join(self._buf).strip())
        elif tag == "tr" and len(self._cells) == 4:
            self.rows.append(self._cells)

    def handle_data(self, data: str) -> None:
        if self._in_td:
            self._buf.append(data)


def parse_size(text: str) -> int | None:
    """Convert a human size like '94.6M' to bytes."""
    text = text.strip()
    if not text:
        return None
    unit = text[-1]
    if unit in _SIZE_UNITS:
        try:
            return int(float(text[:-1]) * _SIZE_UNITS[unit])
        except ValueError:
            return None
    try:
        return int(text)
    except ValueError:
        return None


def version_key(version: str) -> list[int]:
    """Sortable key for a conda version, e.g. '26.3.2-2' -> [26, 3, 2, 2]."""
    return [int(n) for n in re.findall(r"\d+", version or "")]


def decode_filename(name: str) -> dict | None:
    """Decode a Miniconda installer filename into structured fields."""
    m = FILENAME_RE.match(name)
    if not m:
        return None
    ver = m.group("ver")
    python = None
    conda = None
    is_latest = ver == "latest"
    if not is_latest:
        pm = PY_RE.match(ver)
        if pm:
            python = f"{pm.group('major')}.{pm.group('minor')}"
            conda = pm.group("conda")
        else:
            conda = ver  # legacy filenames without a py prefix
    return {
        "distribution": m.group("dist"),
        "python": python,
        "conda": conda,
        "latest": is_latest,
        "os": m.group("os"),
        "arch": m.group("arch"),
        "ext": m.group("ext"),
    }


def fetch(url: str) -> str:
    req = Request(url, headers={"User-Agent": "miniconda-releases-bot"})
    with urlopen(req, timeout=60) as resp:  # noqa: S310 (trusted URL)
        return resp.read().decode("utf-8", errors="replace")


def build() -> dict:
    html = fetch(INDEX_URL)
    parser = IndexParser()
    parser.feed(html)

    files = []
    for filename, size, modified, sha256 in parser.rows:
        if filename in ("", "Parent Directory") or filename.endswith("/"):
            continue
        decoded = decode_filename(filename)
        if decoded is None:
            continue
        files.append(
            {
                "filename": filename,
                "url": INDEX_URL + filename,
                "size": parse_size(size),
                "size_human": size,
                "modified": modified,
                "sha256": sha256 or None,
                **decoded,
            }
        )

    files.sort(key=lambda f: f["modified"], reverse=True)

    # Resolve the newest conda release so clients don't have to parse versions.
    versioned = [f for f in files if f["conda"]]
    latest_conda = (
        max(versioned, key=lambda f: version_key(f["conda"]))["conda"]
        if versioned
        else None
    )
    latest_files = [f for f in files if f["conda"] == latest_conda] if latest_conda else []

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": INDEX_URL,
        "count": len(files),
        "latest": {"conda": latest_conda, "files": latest_files},
        "files": files,
    }


def main() -> int:
    data = build()
    if data["count"] == 0:
        print("error: parsed 0 installer files — refusing to overwrite", file=sys.stderr)
        return 1
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUTPUT} ({data['count']} files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
