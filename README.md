# codex-gstack-ai-daily-coach-mvp

Daily AI learning coach MVP with:
- Chrome extension for "Lesson of the Day"
- Admin API for curation/publish/rollback
- Lesson generator pipeline

## Project Structure

- `extension/` Chrome extension UI and local caching behavior
- `src/admin_api/` Backend APIs for generate/validate/publish/rollback
- `src/lesson_generator/` Content generation and markdown output
- `tests/` Python API and generator tests
- `docs/` Architecture, schema, runbooks
- `GSTACK-PROGRESS.md` Stage tracker for implementation progress

## Quick Start

1. Create venv and install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
```

2. Run API:

```bash
uvicorn admin_api.main:app --reload
```

3. Generate draft lesson via CLI:

```bash
python -m lesson_generator.cli --role "Solutions Engineer" --topic "github collaboration" --complexity beginner
```

Generate a richer lesson from multiple topics and a blog link:

```bash
python -m lesson_generator.cli \
  --role "Solutions Engineer" \
  --topic "github collaboration" \
  --extra-topic "skill design" \
  --extra-topic "team workflows" \
  --source-link "https://example.com/blog/building-skills" \
  --prompt "Explain how easy it is to create GitHub Pages from existing projects and show how Sphinx can auto-publish docs on commits." \
  --lesson-depth deep \
  --complexity advanced
```

Generate via API (includes source-link distillation):

```bash
curl -s -X POST http://localhost:8000/admin/lesson/generate \
  -H "x-admin-token: change-me" \
  -H "Content-Type: application/json" \
  -d '{
    "role":"Solutions Engineer",
    "topic":"github collaboration",
    "topics":["skill design","team workflows"],
    "source_links":["https://example.com/blog/building-skills"],
    "custom_prompt":"Explain how easy it is to create GitHub Pages from existing projects and show how Sphinx can auto-publish docs on commits.",
    "lesson_depth":"deep",
    "complexity":"advanced"
  }'
```

When `source_links` are provided, the generator fetches each link and distills
key points into `distilled_points` for the lesson. Add `custom_prompt` to steer
the summary and exercises toward your exact objective.

4. Run Python tests:

```bash
pytest
```

## OCI Hackathon Publishing

Set these environment variables when you want publish/rollback to sync artifacts to OCI:

```bash
export OCI_UPLOAD_ENABLED=true
export OCI_PROFILE=ANDGRE-5678
export OCI_NAMESPACE=idxhxzdpc23m
export OCI_BUCKET=hackathon-ai-daily-lesson
export OCI_PUBLISHED_PREFIX=published
```

The extension is preconfigured to read from your PAR URL:

- `published/manifest.json`
- `published/<lesson-id>.json`

## Extension Features

- Wider popup layout for longer lessons and abstracts.
- Displays:
  - lesson title
  - learning abstract
  - distilled source insights
  - deep-dive links
  - actionable steps
  - trust card with schema, source count, and lesson ID
- Retry button reloads the current manifest lesson.
- `Random Previous Lesson` button reads PAR listing under `published/history/`
  and loads a random prior published lesson (if available).
  It needs at least two published lessons (current + one prior history entry).
- Offline fallback uses cached last-good lesson payload.

## MVP Scope (Locked)

- Versioned lesson schema and publish-time validation
- Lesson lifecycle states: draft -> validated -> published -> archived
- Extension resilience: cache last-good lesson + stale banner + retry
- Test matrix: contract, integration, extension render states, E2E happy path
- OCI least-privilege policy and key-rotation runbook
