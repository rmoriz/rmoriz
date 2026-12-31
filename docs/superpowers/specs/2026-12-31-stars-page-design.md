# Starred repositories page — design

## Intent

Make the ~4,600 GitHub stars of `rmoriz` usable: grouped by theme, searchable,
kept current automatically, and reachable from the profile README through a
single link. The page lives in the profile repository (`rmoriz/rmoriz`) and is
served by GitHub Pages from `docs/`.

## Goals

- A static, dependency-free page under `docs/stars/` that lists every starred
  repository grouped by learned categories and tags.
- Full-text search, category/tag/language filters and sorting in the browser.
- A scheduled GitHub Action (monthly) that refetches all stars, reclassifies
  them from scratch against a newly learned taxonomy, and commits the result.
- Classification code, tests and workflow live in this repository, in the
  style of `scripts/recent.py` and `tests/test_recent.py`.
- The profile README gets only a short link to the page, no star list.

## Non-goals

- Writing to native GitHub Star Lists.
- A build step, JavaScript framework, or external CDN assets on the page.
- Incremental-only classification as the primary mode: the monthly run
  reclassifies the whole corpus so categories and tags can evolve.

## Approaches considered

1. **`STARS.md` in the repo** — zero infrastructure, but thousands of entries
   as one Markdown file without real filtering. Rejected.
2. **Off-the-shelf action (e.g. starsmith)** — rejected: unwanted dependency,
   not owned here, and the user wants an own implementation. Its grouping by
   language is also not thematic enough.
3. **GitHub Pages static page + own Python pipeline** — chosen. Serves a real
   searchable UI, keeps data machine-readable, and fits the existing
   cron/action pattern.

Classification uses an LLM because a rule list cannot learn new themes; the
result is stored in `docs/stars/stars.json` so the page never calls an LLM.

## Architecture

### Data flow

1. `scripts/stars_fetch.py` — fetch `rmoriz`'s public starred repositories
   via `/users/rmoriz/starred` (REST, paginated, `GITHUB_TOKEN` for rate
   limit only, so private stars never reach the public page), normalize to compact records:
   `full_name`, `html_url`, `description`, `language`, `topics`, `stars`,
   `archived`, `starred_at`, `pushed_at`.
2. `scripts/stars_classify.py` — two-step LLM pass over the compact catalog:
   - **Taxonomy**: build a prompt from the previous taxonomy (if any) plus a
     deterministic sample of starred records; ask for 12–20 thematic
     categories (`slug`, `name`, `description`) covering the corpus, keeping
     stable slugs where a theme still exists and adding/merging as needed.
   - **Assignment**: send records in batches; each item gets exactly one
     category slug and up to 4 free-form tags. Validate returned slugs; a
     failed batch is retried once and then aborts the run (previous file kept).
3. Output `docs/stars/stars.json`:
   `{"generated_at": ..., "taxonomy": [...], "repos": [...]}` sorted
   deterministically by category, then stars descending, then name.
4. `docs/stars/index.html`, `app.js`, `style.css` — read `stars.json` at load,
   render grouped list, search, category/tag/language filters, sorting.
   Everything user-visible is rendered with `textContent` (no `innerHTML`).

### LLM access

OpenAI-compatible chat completions endpoint. Defaults to OpenRouter
(`https://openrouter.ai/api/v1`) with model `deepseek/deepseek-v4.1-flash-1214` and the
`OPENROUTER_API_KEY` secret (workflow wires it to `STARS_LLM_API_KEY`).
Overridable via `STARS_LLM_BASE_URL`, `STARS_LLM_MODEL` and
`STARS_LLM_API_KEY`; other accepted key variables are `OPENROUTER_API_KEY`,
`OPENAI_API_KEY` and `GITHUB_TOKEN`. If no API key is available, the script
fails with a clear message.

Prompts request strict JSON; parsing tolerant of code fences, then validated.
Retries: 3 attempts per request with backoff on 429/5xx.

### Workflow

`.github/workflows/stars.yml`:
- `schedule` monthly (cron) + `workflow_dispatch` (optional `mode`: `full`
  default, or `render-only` to refetch metadata and reuse existing
  classification for existing repos).
- checkout, Python 3.12, run fetch → classify → write, run tests, commit and
  push `docs/stars/stars.json` only when changed.
- permissions: `contents: write`, `models: read`; concurrency group `stars`.

### Page behavior

- Header: title, count, last generated date, search box.
- Category navigation and optional tag / language filters; sorting by stars
  (default), name, recently starred, recently pushed.
- Repo rows: link, description, language, stars, tags, archived badge.
- Responsive, light/dark via `prefers-color-scheme`, no external requests.

### Profile README

Add a short "Starred repositories" section linking to
`https://rmoriz.github.io/rmoriz/stars/` (and nothing else).

## Testing

`unittest` tests mirroring `tests/test_recent.py`: fetch normalization,
batching/sampling, JSON extraction, slug validation and fallback on malformed
LLM output, deterministic ordering, render-only merge preserving old
classifications, and workflow presence not needed. Page smoke-tested by
opening it locally against fake `stars.json`.

## Decisions left to implementation

Exact batch size (around 80–100 records), prompt wording, visual details of the
page, and how many sample records feed the taxonomy step (around 500).
