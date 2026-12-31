# Starred Repositories Page Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Generate a searchable, thematically grouped GitHub Pages site of all starred repositories from an own Python pipeline, refreshed monthly by a GitHub Action.

**Architecture:** `scripts/stars_fetch.py` fetches and normalizes all stars via REST; `scripts/stars_classify.py` runs a two-step LLM taxonomy/assignment pass and writes `docs/stars/stars.json`; static `docs/stars/` files render the page client-side. A monthly workflow runs the pipeline and commits changes.

**Tech Stack:** Python 3.12 stdlib (urllib, unittest), plain HTML/CSS/JS, GitHub Actions, GitHub Pages, OpenAI-compatible chat completions (GitHub Models by default).

**Spec:** `docs/superpowers/specs/2026-12-31-stars-page-design.md`

## Global Constraints

- No third-party Python or JavaScript dependencies.
- All user-provided text is rendered via `textContent`, never `innerHTML`.
- Classification failure keeps the previous `docs/stars/stars.json` untouched.
- Existing `recent.py` workflow and tests remain working.
- Deterministic output ordering: category slug, then stars desc, then full name.
- No tracking, external fonts, CDNs, or network requests except `stars.json` and repo links.

## Review Focus

- Missing/malformed LLM JSON or unknown category slug in one batch → abort without overwriting prior output.
- Repos with empty description, no topics, or no language → still rendered and searchable.
- Render-only mode with new unstarred/starred repos → unstarred dropped, new ones land in "Unsorted".
- Very large category or 4,600+ cards → no layout breakage; filters/search stay responsive.
- GitHub API pagination/auth failure → non-zero exit, no partial data committed.

---

### Task 1: Fetch and normalize starred repositories

**Files:**
- Create: `scripts/stars_fetch.py`
- Test: `tests/test_stars_fetch.py`

**Interfaces:**
- `normalize(item: dict) -> dict` returns `{full_name, html_url, description, language, topics, stars, archived, starred_at, pushed_at}`.
- `fetch_page(token: str, page: int, per_page: int = 100) -> tuple[list[dict], bool]` returns items and `has_next` from the `Link` header.
- `fetch_all(token: str, fetch=fetch_page) -> list[dict]` loops pages and normalizes; raises on HTTP failure after retries.
- CLI: `python3 scripts/stars_fetch.py --out PATH`; token from `GITHUB_TOKEN` or `GH_TOKEN`.

- [ ] Write failing tests for normalize, pagination, and HTTP error handling.
- [ ] Implement fetch/normalize with retries on 429/5xx.
- [ ] Run tests and commit.

### Task 2: Classify with LLM taxonomy and batches

**Files:**
- Create: `scripts/stars_classify.py`
- Test: `tests/test_stars_classify.py`

**Interfaces:**
- `parse_json(text: str) -> Any` strips code fences and decodes JSON.
- `validate_taxonomy(obj) -> list[dict]` requires `categories` list of 2–24 objects with slug/name/description, slug normalized to `[a-z0-9-]+`, deduped.
- `validate_assignments(obj, batch_names, slugs) -> dict[str, dict]` requires every name present, known slug, tags as list (max 4, deduped lowercase strings), category fallback retried then raises.
- `sample_records(records, limit=500) -> list[dict]` deterministic evenly-spaced sample sorted by full_name.
- `build_taxonomy_messages(records, previous) -> list[dict]` and `build_assignment_messages(taxonomy, batch) -> list[dict]`.
- `call_llm(messages, env=os.environ, opener=urllib.request.urlopen) -> str` POSTs to `${STARS_LLM_BASE_URL:-https://models.github.ai/inference}/chat/completions`, model `${STARS_LLM_MODEL:-openai/gpt-4.1-mini}`, bearer from `STARS_LLM_API_KEY`/`OPENAI_API_KEY`/`GITHUB_TOKEN`, retries 3 on 429/5xx.
- `classify(records, call, previous_taxonomy=None, batch_size=80) -> dict` returns `{taxonomy, repos}` where repos carry `category` and `tags`.
- `assemble(records, classification, generated_at: str) -> dict` deterministic sorted output.
- `render_only(records, previous: dict) -> dict` carries prior category/tags by full_name, new records to `unsorted`, drops unstarred, adds unsorted taxonomy entry when needed.
- CLI: `python3 scripts/stars_classify.py --input PATH --output PATH [--render-only]`.

- [ ] Write failing tests for parsing, validation, taxonomy rejection, batch retry/failure, deterministic ordering, render-only merge.
- [ ] Implement classification module and CLI.
- [ ] Run tests and commit.

### Task 3: Static GitHub Pages site

**Files:**
- Create: `docs/stars/index.html`, `docs/stars/style.css`, `docs/stars/app.js`, `docs/.nojekyll`

**Interfaces:**
- `app.js` fetches `./stars.json`; renders header stats, search input, category nav, sort/select filters, tag chips, grouped repo cards.
- URL hash-free client-side state only; accessible labels; `textContent` rendering.

- [ ] Build page and verify locally with a generated fixture and via a headless/browser check.
- [ ] Commit.

### Task 4: Workflow, README link, docs, Pages enablement

**Files:**
- Create: `.github/workflows/stars.yml`
- Modify: `README.md`
- Create: `docs/stars/stars.json` initial real dataset (generated)

Workflow: schedule monthly + `workflow_dispatch` with `mode` (`full`/`render-only`), permissions `contents: write`, `models: read`, runs tests, fetch, classify, commit changed JSON.

- [ ] Add workflow and README section linking `https://rmoriz.github.io/rmoriz/stars/`.
- [ ] Run unit tests, generate real data, push, enable Pages from `/docs` on `main`.
- [ ] Verify page serves live and commit.
