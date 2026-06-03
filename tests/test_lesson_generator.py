"""Tests for lesson generation utilities."""

import lesson_generator.generator as generator_module
from lesson_generator.generator import generate_lesson_payload, render_lesson_markdown


def test_generate_lesson_payload_fields() -> None:
    """Ensure generator fills required lesson fields."""

    lesson = generate_lesson_payload(role="Solutions Engineer", topic="build skills", complexity="beginner")
    assert lesson.lesson_schema_version == "1"
    assert lesson.id
    assert len(lesson.steps) >= 6


def test_render_lesson_markdown_contains_sections() -> None:
    """Ensure markdown output includes core sections."""

    lesson = generate_lesson_payload(role="Solutions Engineer", topic="collaboration", complexity="beginner")
    markdown = render_lesson_markdown(lesson)
    assert "## Steps" in markdown
    assert "## Success Check" in markdown
    assert "## Source Provenance" in markdown
    assert "## Learning Abstract" in markdown


def test_generate_lesson_payload_uses_custom_links_and_topics(monkeypatch) -> None:
    """Ensure generated lessons include provided links and sub-topic expansion."""

    monkeypatch.setattr(
        generator_module,
        "fetch_link_text",
        lambda url: "This blog explains how to convert noisy updates into daily engineering learning loops.",
    )

    lesson = generate_lesson_payload(
        role="Solutions Engineer",
        topic="github collaboration",
        complexity="advanced",
        topics=["skill design", "team workflows"],
        source_links=["https://example.com/blog/building-skills"],
        custom_prompt=(
            "Explain how easy it is to create GitHub Pages from existing projects and "
            "show how Sphinx docs can auto-publish on commits."
        ),
        lesson_depth="deep",
    )
    assert lesson.time_minutes >= 40
    assert any("cross-topic" in step.lower() for step in lesson.steps)
    assert lesson.deep_dive_links == ["https://example.com/blog/building-skills"]
    assert lesson.source_provenance[0].url == "https://example.com/blog/building-skills"
    assert any("engineering learning loops" in point.lower() for point in lesson.distilled_points)
    assert "This lesson turns source material" in lesson.learning_abstract
    assert "github pages" in lesson.learning_abstract.lower()
    assert lesson.steps[0].startswith("Objective prompt:")
