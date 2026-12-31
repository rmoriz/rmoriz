#!/usr/bin/env python3
"""Classify starred repositories into a learned taxonomy and write stars.json."""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "deepseek/deepseek-v4.1-flash-1214"
SAMPLE_SIZE = 500
BATCH_SIZE = 40
MAX_CATEGORIES = 24
MAX_TAGS = 4
RETRIES = 3

TAXONOMY_SYSTEM = """You design a compact thematic taxonomy for a software developer's GitHub stars.
Return ONLY valid JSON of the shape:
{"categories":[{"slug":"kebab-case","name":"Short Name","description":"one sentence"}]}
Rules:
- Produce 12 to 20 categories that together cover the whole sample.
- Slugs are lowercase kebab-case and short; names are human-readable.
- Themes should be about software, infrastructure, tooling, research or content.
- If a previous taxonomy is given, keep slugs stable where the theme persists;
  merge, rename, add or drop categories only when the sample justifies it."""

ASSIGNMENT_SYSTEM = """You sort GitHub starred repositories into a fixed taxonomy.
Return ONLY valid JSON of the shape:
{"assignments":[{"full_name":"owner/repo","category":"slug","tags":["tag","tag"]}]}
Rules:
- Every repository in the input appears exactly once.
- category must be exactly one slug from the given categories.
- tags are up to 4 short lowercase thematic labels; new tags are allowed.
- No prose, no markdown, only the JSON object."""


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def parse_json(text: str):
    """Decode JSON from a plain, fenced or prose-wrapped model answer."""
    if not isinstance(text, str):
        raise ValueError("model answer is not text")
    cleaned = text.strip()
    fenced = re.search(r"```(?:json)?\s*(.*?)```", cleaned, re.DOTALL)
    if fenced:
        cleaned = fenced.group(1).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass
    starts = [i for i in (cleaned.find("{"), cleaned.find("[")) if i >= 0]
    if not starts:
        raise ValueError("no JSON found in model answer")
    start = min(starts)
    end = max(cleaned.rfind("}"), cleaned.rfind("]"))
    if end <= start:
        raise ValueError("unterminated JSON in model answer")
    try:
        return json.loads(cleaned[start : end + 1])
    except json.JSONDecodeError as error:
        raise ValueError(f"invalid JSON in model answer: {error}") from error


def validate_taxonomy(obj) -> list[dict]:
    if not isinstance(obj, dict) or not isinstance(obj.get("categories"), list):
        raise ValueError("taxonomy must be an object with a categories list")
    categories: list[dict] = []
    seen: set[str] = set()
    for item in obj["categories"]:
        if not isinstance(item, dict):
            raise ValueError("taxonomy category is not an object")
        slug = slugify(str(item.get("slug") or item.get("name") or ""))
        if not slug:
            raise ValueError("taxonomy category has no slug")
        if slug in seen:
            continue
        name = " ".join(str(item.get("name") or slug).split()) or slug
        description = " ".join(str(item.get("description") or "").split())
        seen.add(slug)
        categories.append({"slug": slug, "name": name, "description": description})
    if len(categories) < 2:
        raise ValueError("taxonomy needs at least 2 categories")
    if len(categories) > MAX_CATEGORIES:
        raise ValueError(f"taxonomy has more than {MAX_CATEGORIES} categories")
    return categories


def validate_assignments(obj, batch_names: list[str], slugs: set[str]) -> dict[str, dict]:
    if not isinstance(obj, dict) or not isinstance(obj.get("assignments"), list):
        raise ValueError("assignments must be an object with an assignments list")
    by_name: dict[str, dict] = {}
    for item in obj["assignments"]:
        if not isinstance(item, dict):
            raise ValueError("assignment is not an object")
        name = str(item.get("full_name") or "").strip()
        if name:
            by_name[name] = item
    result: dict[str, dict] = {}
    for name in batch_names:
        item = by_name.get(name)
        if item is None:
            raise ValueError(f"missing assignment for {name}")
        category = slugify(str(item.get("category") or ""))
        if category not in slugs:
            raise ValueError(f"unknown category {category!r} for {name}")
        raw_tags = item.get("tags")
        tags: list[str] = []
        if isinstance(raw_tags, list):
            for raw in raw_tags:
                tag = slugify(str(raw or ""))
                if tag and tag not in tags:
                    tags.append(tag)
                if len(tags) >= MAX_TAGS:
                    break
        result[name] = {"category": category, "tags": tags}
    return result


def compact_line(record: dict) -> str:
    topics = ",".join(record.get("topics") or [])
    description = " ".join(str(record.get("description") or "").split())[:160]
    return (
        f"- {record.get('full_name', '')} | {record.get('language') or '-'} | "
        f"{topics or '-'} | {record.get('stars', 0)} stars | {description}"
    )


def sample_records(records: list[dict], limit: int = SAMPLE_SIZE) -> list[dict]:
    ordered = sorted(records, key=lambda record: record.get("full_name", ""))
    if len(ordered) <= limit or limit <= 0:
        return ordered
    step = len(ordered) / limit
    return [ordered[int(i * step)] for i in range(limit)]


def build_taxonomy_messages(records: list[dict], previous: list[dict] | None) -> list[dict]:
    blocks = []
    if previous:
        blocks.append("Previous taxonomy JSON:\n" + json.dumps(previous, ensure_ascii=False))
    lines = [compact_line(record) for record in sample_records(records)]
    blocks.append("Sample of starred repositories (name | language | topics | stars | description):\n" + "\n".join(lines))
    return [
        {"role": "system", "content": TAXONOMY_SYSTEM},
        {"role": "user", "content": "\n\n".join(blocks)},
    ]


def build_assignment_messages(taxonomy: list[dict], batch: list[dict]) -> list[dict]:
    categories = "\n".join(
        f"- {category['slug']}: {category['name']} — {category['description']}" for category in taxonomy
    )
    lines = "\n".join(compact_line(record) for record in batch)
    return [
        {"role": "system", "content": ASSIGNMENT_SYSTEM},
        {
            "role": "user",
            "content": f"Categories:\n{categories}\n\nRepositories:\n{lines}",
        },
    ]


def call_llm(messages: list[dict], env=None, opener=urllib.request.urlopen) -> str:
    env = os.environ if env is None else env
    base = (env.get("STARS_LLM_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
    model = env.get("STARS_LLM_MODEL") or DEFAULT_MODEL
    key = (
        env.get("STARS_LLM_API_KEY")
        or env.get("OPENROUTER_API_KEY")
        or env.get("OPENAI_API_KEY")
        or env.get("GITHUB_TOKEN")
    )
    if not key:
        raise RuntimeError(
            "no LLM API key: set STARS_LLM_API_KEY, OPENROUTER_API_KEY, OPENAI_API_KEY or GITHUB_TOKEN"
        )
    payload = json.dumps(
        {
            "model": model,
            "messages": messages,
            "temperature": 0,
            "max_tokens": 4096,
            "response_format": {"type": "json_object"},
        }
    ).encode()
    request = urllib.request.Request(
        f"{base}/chat/completions",
        data=payload,
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "rmoriz-stars-page",
        },
        method="POST",
    )
    last_error: Exception | None = None
    for attempt in range(RETRIES):
        try:
            with opener(request, timeout=180) as response:
                body = response.read(2_000_000)
            data = json.loads(body)
            content = data["choices"][0]["message"]["content"]
            if not isinstance(content, str):
                raise ValueError("model content is not a string")
            return content
        except urllib.error.HTTPError as error:
            last_error = error
            if error.code not in (429, 500, 502, 503, 504) or attempt == RETRIES - 1:
                break
            time.sleep(2**attempt)
        except (urllib.error.URLError, OSError, json.JSONDecodeError, KeyError, IndexError, TypeError, ValueError) as error:
            last_error = error
            if attempt == RETRIES - 1:
                break
            time.sleep(2**attempt)
    raise RuntimeError(f"LLM request failed: {last_error}")


def _validated_call(call, messages: list[dict], validator):
    """Run the model, parse and validate; one retry on a bad answer."""
    last_error: Exception | None = None
    for _ in range(2):
        try:
            return validator(parse_json(call(messages)))
        except Exception as error:  # noqa: BLE001 - provider and parse errors share retry
            last_error = error
    raise ValueError(f"model answer failed validation after retry: {last_error}")


def _assign_batch(call, taxonomy: list[dict], slugs: set[str], batch: list[dict]) -> dict[str, dict]:
    """Classify one batch, splitting it when the model keeps omitting entries."""
    names = [record["full_name"] for record in batch]
    try:
        return _validated_call(
            call,
            build_assignment_messages(taxonomy, batch),
            lambda obj: validate_assignments(obj, names, slugs),
        )
    except Exception as error:  # noqa: BLE001 - retry once as a smaller batch
        if len(batch) <= 1:
            raise
        middle = len(batch) // 2
        left = _assign_batch(call, taxonomy, slugs, batch[:middle])
        right = _assign_batch(call, taxonomy, slugs, batch[middle:])
        if not left or not right:
            raise error
        return {**left, **right}


def classify(
    records: list[dict],
    call,
    previous_taxonomy: list[dict] | None = None,
    batch_size: int = BATCH_SIZE,
    workers: int = 1,
) -> dict:
    taxonomy = _validated_call(
        call,
        build_taxonomy_messages(records, previous_taxonomy),
        validate_taxonomy,
    )
    slugs = {category["slug"] for category in taxonomy}
    size = max(1, batch_size)
    batches = [records[start : start + size] for start in range(0, len(records), size)]
    if workers > 1 and len(batches) > 1:
        with concurrent.futures.ThreadPoolExecutor(max_workers=min(workers, len(batches))) as pool:
            results = list(pool.map(lambda batch: _assign_batch(call, taxonomy, slugs, batch), batches))
    else:
        results = [_assign_batch(call, taxonomy, slugs, batch) for batch in batches]
    repos: list[dict] = []
    for batch, assigned in zip(batches, results):
        for record in batch:
            repos.append({**record, **assigned[record["full_name"]]})
    return {"taxonomy": taxonomy, "repos": repos}


def assemble(records: list[dict], classification: dict, generated_at: str) -> dict:
    classified = {item["full_name"]: item for item in classification.get("repos", [])}
    repos = []
    for record in records:
        item = classified.get(record["full_name"], {})
        category = item.get("category") or "unsorted"
        tags = list(item.get("tags") or [])
        repos.append({**record, "category": category, "tags": tags})
    repos.sort(key=lambda record: (record["category"], -int(record.get("stars", 0)), record["full_name"]))
    return {
        "generated_at": generated_at,
        "taxonomy": classification.get("taxonomy", []),
        "repos": repos,
    }


def render_only(records: list[dict], previous: dict, generated_at: str) -> dict:
    previous_repos = {item["full_name"]: item for item in previous.get("repos", [])}
    taxonomy = [dict(category) for category in previous.get("taxonomy", [])]
    repos = []
    needs_unsorted = False
    for record in records:
        old = previous_repos.get(record["full_name"])
        if old:
            category = old.get("category") or "unsorted"
            tags = list(old.get("tags") or [])
        else:
            category = "unsorted"
            tags = []
            needs_unsorted = True
        repos.append({**record, "category": category, "tags": tags})
    if needs_unsorted and not any(category.get("slug") == "unsorted" for category in taxonomy):
        taxonomy.append(
            {
                "slug": "unsorted",
                "name": "Unsorted",
                "description": "Newly starred repositories not yet classified.",
            }
        )
    repos.sort(key=lambda record: (record["category"], -int(record.get("stars", 0)), record["full_name"]))
    return {"generated_at": generated_at, "taxonomy": taxonomy, "repos": repos}


def write_json_atomic(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    os.replace(temporary, path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--render-only", action="store_true")
    parser.add_argument("--batch-size", type=int, default=BATCH_SIZE)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args(argv)

    records = json.loads(args.input.read_text())
    previous = None
    if args.output.exists():
        previous = json.loads(args.output.read_text())
    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

    try:
        if args.render_only:
            if previous is None:
                raise RuntimeError(f"cannot render-only without existing {args.output}")
            data = render_only(records, previous, now)
        else:
            previous_taxonomy = previous.get("taxonomy") if previous else None
            classification = classify(
                records, call_llm, previous_taxonomy, args.batch_size, args.workers
            )
            data = assemble(records, classification, now)
    except Exception as error:  # noqa: BLE001 - keep previous output on any failure
        print(f"classification failed, keeping previous output: {error}", file=sys.stderr)
        return 1

    write_json_atomic(args.output, data)
    print(
        f"wrote {len(data['repos'])} repositories in {len(data['taxonomy'])} categories to {args.output}",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
