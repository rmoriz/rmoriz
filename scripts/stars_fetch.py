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

API = "https://api.github.com/users/{user}/starred"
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
    token: str | None,
    page: int,
    per_page: int = 100,
    opener=urllib.request.urlopen,
    user: str = "rmoriz",
) -> tuple[list[dict], bool]:
    """Fetch one public starred page; return (items, has_next)."""
    url = f"{API.format(user=user)}?per_page={per_page}&page={page}"
    headers = {"Accept": ACCEPT, "User-Agent": AGENT}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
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


def fetch_all(token: str | None, fetch=fetch_page, user: str = "rmoriz") -> list[dict]:
    """Walk all pages and return normalized records in API order."""
    records: list[dict] = []
    page = 1
    while True:
        items, has_next = fetch(token, page, 100, user=user)
        records.extend(normalize(item) for item in items)
        if not has_next or not items:
            return records
        page += 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--user", default="rmoriz")
    args = parser.parse_args(argv)
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    try:
        records = fetch_all(token, user=args.user)
    except RuntimeError as error:
        print(error, file=sys.stderr)
        return 1
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(records, ensure_ascii=False, indent=1) + "\n")
    print(f"fetched {len(records)} starred repositories", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
