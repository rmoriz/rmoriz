#!/usr/bin/env python3
"""Fetch and normalize every repository the authenticated user has starred."""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

API = "https://api.github.com/user/starred"
ACCEPT = "application/vnd.github.star+json"
AGENT = "rmoriz-stars-page"
RETRIES = 3


def normalize(item: dict) -> dict:
    """Reduce one API item (star wrapper or bare repository) to our record."""
    repo = item.get("repo") or item
    full_name = repo.get("full_name") or ""
    return {
        "full_name": full_name,
        "html_url": repo.get("html_url") or f"https://github.com/{full_name}",
        "description": " ".join((repo.get("description") or "").split()),
        "language": repo.get("language") or "",
        "topics": sorted(repo.get("topics") or []),
        "stars": int(repo.get("stargazers_count") or 0),
        "archived": bool(repo.get("archived")),
        "starred_at": item.get("starred_at") or repo.get("starred_at") or "",
        "pushed_at": repo.get("pushed_at") or "",
    }


def fetch_page(
    token: str, page: int, per_page: int = 100, opener=urllib.request.urlopen
) -> tuple[list[dict], bool]:
    """Fetch one page; return (items, has_next) using GitHub's Link header."""
    url = f"{API}?per_page={per_page}&page={page}"
    request = urllib.request.Request(
        url,
        headers={
            "Accept": ACCEPT,
            "Authorization": f"Bearer {token}",
            "User-Agent": AGENT,
        },
    )
    last_error: Exception | None = None
    for attempt in range(RETRIES):
        try:
            with opener(request, timeout=30) as response:
                body = response.read(2_000_000)
                link = response.headers.get("Link", "") if response.headers else ""
            items = json.loads(body)
            return items, 'rel="next"' in link
        except urllib.error.HTTPError as error:
            last_error = error
            if error.code not in (429, 500, 502, 503, 504) or attempt == RETRIES - 1:
                break
            time.sleep(2**attempt)
        except (urllib.error.URLError, OSError, json.JSONDecodeError) as error:
            last_error = error
            if attempt == RETRIES - 1:
                break
            time.sleep(2**attempt)
    raise RuntimeError(f"fetching starred repositories failed: {last_error}")


def fetch_all(token: str, fetch=fetch_page) -> list[dict]:
    """Walk all pages and return normalized records in API order."""
    records: list[dict] = []
    page = 1
    while True:
        items, has_next = fetch(token, page, 100)
        records.extend(normalize(item) for item in items)
        if not has_next or not items:
            return records
        page += 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        print("GITHUB_TOKEN or GH_TOKEN is required", file=sys.stderr)
        return 1
    try:
        records = fetch_all(token)
    except RuntimeError as error:
        print(error, file=sys.stderr)
        return 1
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(records, ensure_ascii=False, indent=1) + "\n")
    print(f"fetched {len(records)} starred repositories", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
