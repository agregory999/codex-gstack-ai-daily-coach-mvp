"""Integration tests for admin API lesson lifecycle."""

import json
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from admin_api.main import app
import lesson_generator.generator as generator_module


client = TestClient(app)
HEADERS = {"x-admin-token": "change-me"}


@pytest.fixture(autouse=True)
def _isolated_data_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Force tests to use isolated temp data and default admin token."""

    monkeypatch.setenv("DATA_ROOT", str(tmp_path / "data"))
    monkeypatch.setenv("ADMIN_TOKEN", "change-me")


def _publish_lesson(topic: str) -> str:
    """Generate, validate, and publish one lesson.

    Args:
        topic: Topic for generated lesson.

    Returns:
        Published lesson ID.
    """

    generate = client.post(
        "/admin/lesson/generate",
        json={"role": "Solutions Engineer", "topic": topic, "complexity": "beginner"},
        headers=HEADERS,
    )
    assert generate.status_code == 200
    lesson_id = generate.json()["id"]

    validate = client.post("/admin/lesson/validate", json={"lesson_id": lesson_id}, headers=HEADERS)
    assert validate.status_code == 200
    assert validate.json()["state"] == "validated"

    publish = client.post("/admin/lesson/publish", json={"lesson_id": lesson_id}, headers=HEADERS)
    assert publish.status_code == 200
    return lesson_id


def test_generate_validate_publish_and_manifest(tmp_path: Path) -> None:
    """Verify end-to-end lesson lifecycle through publish."""

    lesson_id = _publish_lesson(topic="github workflows")

    manifest = client.get("/lesson/current")
    assert manifest.status_code == 200
    assert manifest.json()["current_lesson_id"] == lesson_id

    published_json = tmp_path / "data" / "published" / f"{lesson_id}.json"
    published_md = tmp_path / "data" / "published" / f"{lesson_id}.md"
    assert published_json.exists()
    assert published_md.exists()

    payload = client.get("/lesson/current/payload")
    assert payload.status_code == 200
    assert payload.json()["id"] == lesson_id
    assert payload.json()["state"] == "published"


def test_admin_token_required() -> None:
    """Ensure protected endpoints reject missing token."""

    response = client.post("/admin/lesson/generate", json={"role": "SE", "topic": "x", "complexity": "beginner"})
    assert response.status_code == 401


def test_rollback_switches_manifest_and_appends_history(tmp_path: Path) -> None:
    """Verify rollback updates manifest and records publish history."""

    lesson_a = _publish_lesson(topic="github workflows")
    lesson_b = _publish_lesson(topic="team collaboration")

    before = client.get("/lesson/current")
    assert before.status_code == 200
    assert before.json()["current_lesson_id"] == lesson_b

    rollback = client.post("/admin/lesson/rollback", json={"previous_lesson_id": lesson_a}, headers=HEADERS)
    assert rollback.status_code == 200
    assert rollback.json()["current_lesson_id"] == lesson_a

    after = client.get("/lesson/current")
    assert after.status_code == 200
    assert after.json()["current_lesson_id"] == lesson_a

    history_files = list((tmp_path / "data" / "published" / "history").glob("*.json"))
    assert len(history_files) >= 3


def test_validate_rejects_duplicate_steps(tmp_path: Path) -> None:
    """Ensure quality guardrails reject duplicate lesson steps."""

    generate = client.post(
        "/admin/lesson/generate",
        json={"role": "Solutions Engineer", "topic": "guardrail test", "complexity": "beginner"},
        headers=HEADERS,
    )
    assert generate.status_code == 200
    lesson_id = generate.json()["id"]

    draft_path = tmp_path / "data" / "drafts" / f"{lesson_id}.json"
    payload = json.loads(draft_path.read_text(encoding="utf-8"))
    payload["steps"] = ["Repeat me", "repeat me"]
    draft_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    validate = client.post("/admin/lesson/validate", json={"lesson_id": lesson_id}, headers=HEADERS)
    assert validate.status_code == 400
    assert "duplicate lesson steps" in validate.json()["detail"]


def test_generate_supports_blog_links_and_multiple_topics(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify generate endpoint accepts richer topic and source link inputs."""

    monkeypatch.setattr(
        generator_module,
        "fetch_link_text",
        lambda url: "A practical blog post on making customer-facing engineering lessons actionable in daily work.",
    )

    response = client.post(
        "/admin/lesson/generate",
        json={
            "role": "Solutions Engineer",
            "topic": "github collaboration",
            "topics": ["skill design", "team workflows"],
            "source_links": ["https://example.com/blog/building-skills"],
            "custom_prompt": (
                "Explain how easy it is to create GitHub Pages from existing projects and "
                "show how Sphinx can auto-publish docs on commits."
            ),
            "lesson_depth": "deep",
            "complexity": "advanced",
        },
        headers=HEADERS,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["time_minutes"] >= 40
    assert body["deep_dive_links"] == ["https://example.com/blog/building-skills"]
    assert body["source_provenance"][0]["url"] == "https://example.com/blog/building-skills"
    assert any("customer-facing engineering lessons" in item.lower() for item in body["distilled_points"])
    assert "This lesson turns source material" in body["learning_abstract"]
    assert "prompt focus:" in body["learning_abstract"].lower()
    assert body["steps"][0].lower().startswith("objective prompt:")
