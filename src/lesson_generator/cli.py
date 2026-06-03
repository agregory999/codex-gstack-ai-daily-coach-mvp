"""CLI entrypoint for generating lesson artifacts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from lesson_generator.generator import generate_lesson_payload, render_lesson_markdown


def build_parser() -> argparse.ArgumentParser:
    """Build CLI argument parser.

    Returns:
        Configured argument parser.
    """

    parser = argparse.ArgumentParser(description="Generate lesson artifacts.")
    parser.add_argument("--role", required=True, help="Target role")
    parser.add_argument("--topic", required=True, help="Lesson topic")
    parser.add_argument(
        "--extra-topic",
        action="append",
        default=[],
        help="Additional lesson topic (repeat to add more than one)",
    )
    parser.add_argument(
        "--source-link",
        action="append",
        default=[],
        help="Curated source link (repeat to add more than one)",
    )
    parser.add_argument(
        "--lesson-depth",
        default="standard",
        choices=["short", "standard", "deep"],
        help="Target lesson depth",
    )
    parser.add_argument(
        "--prompt",
        default="",
        help="Custom objective prompt to shape generated lesson content.",
    )
    parser.add_argument("--complexity", default="beginner", help="Complexity level")
    parser.add_argument("--out-dir", default="data/drafts", help="Output directory")
    return parser


def main() -> int:
    """Run lesson artifact generation from command line.

    Returns:
        Process exit code.
    """

    args = build_parser().parse_args()
    lesson = generate_lesson_payload(
        role=args.role,
        topic=args.topic,
        complexity=args.complexity,
        topics=args.extra_topic,
        source_links=args.source_link,
        custom_prompt=args.prompt,
        lesson_depth=args.lesson_depth,
    )
    markdown = render_lesson_markdown(lesson)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    json_path = out_dir / f"{lesson.id}.json"
    md_path = out_dir / f"{lesson.id}.md"

    json_path.write_text(lesson.model_dump_json(indent=2), encoding="utf-8")
    md_path.write_text(markdown, encoding="utf-8")

    print(f"generated: {json_path}")
    print(f"generated: {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
