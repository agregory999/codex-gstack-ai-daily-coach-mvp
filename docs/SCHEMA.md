# Lesson Schema (v1 draft)

```json
{
  "lesson_schema_version": "1",
  "id": "2026-06-03-abc123",
  "title": "Lesson of the Day",
  "who_for": "Solutions Engineer",
  "time_minutes": 35,
  "learning_abstract": "This lesson turns source material into a practical workflow...",
  "distilled_points": ["From blog: ..."],
  "steps": ["..."],
  "success_check": "...",
  "deep_dive_links": ["https://..."],
  "source_provenance": [
    {"title": "...", "url": "https://...", "freshness": "2026-06-03"}
  ]
}
```

## Generate Request (v1)

```json
{
  "role": "Solutions Engineer",
  "topic": "github collaboration",
  "topics": ["skill design", "team workflows"],
  "source_links": ["https://example.com/blog/building-skills"],
  "custom_prompt": "Explain how easy it is to create GitHub Pages from existing projects and show how Sphinx can be set up and automated on commits.",
  "lesson_depth": "deep",
  "complexity": "advanced"
}
```
