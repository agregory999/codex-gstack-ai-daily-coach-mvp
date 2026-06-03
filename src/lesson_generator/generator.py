"""Lesson payload generation and markdown rendering functions."""

from __future__ import annotations

from datetime import date
from html.parser import HTMLParser
import hashlib
import re
from typing import Iterable
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from admin_api.models import LessonPayload, SourceProvenance


def build_lesson_id(role: str, topic: str, complexity: str, topics: Iterable[str]) -> str:
    """Build a deterministic short ID for a generated lesson.

    Args:
        role: Target role for the lesson.
        topic: Main lesson topic.
        complexity: Requested complexity level.

    Returns:
        A date-prefixed deterministic identifier.
    """

    day = date.today().isoformat()
    topic_fingerprint = "|".join(sorted([item.strip().lower() for item in topics if item.strip()]))
    digest = hashlib.sha256(f"{role}|{topic}|{topic_fingerprint}|{complexity}|{day}".encode("utf-8")).hexdigest()[:8]
    return f"{day}-{digest}"


def _source_title_from_url(url: str) -> str:
    """Build readable source title from URL.

    Args:
        url: Source URL.

    Returns:
        Human-readable source title.
    """

    parsed = urlparse(url)
    host = parsed.netloc or "source"
    path = parsed.path.strip("/") or "article"
    slug = path.split("/")[-1].replace("-", " ").replace("_", " ").strip()
    return f"{host} - {slug[:64] if slug else 'article'}"


def _depth_to_minutes(lesson_depth: str, complexity: str) -> int:
    """Map lesson depth and complexity to reading/build time estimate.

    Args:
        lesson_depth: Requested depth label.
        complexity: Requested complexity label.

    Returns:
        Estimated lesson duration in minutes.
    """

    base = {"short": 18, "standard": 28, "deep": 40}.get(lesson_depth, 28)
    complexity_delta = {"beginner": 0, "intermediate": 8, "advanced": 15}.get(complexity, 5)
    return max(10, min(90, base + complexity_delta))


class _VisibleTextParser(HTMLParser):
    """Extract visible text content from HTML while skipping script/style."""

    def __init__(self) -> None:
        """Initialize parser state."""

        super().__init__()
        self._skip_depth = 0
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Handle opening tags and track sections to ignore.

        Args:
            tag: HTML tag name.
            attrs: HTML attributes for the tag.
        """

        del attrs
        if tag in {"script", "style", "noscript"}:
            self._skip_depth += 1

    def handle_endtag(self, tag: str) -> None:
        """Handle closing tags and release ignored sections.

        Args:
            tag: HTML tag name.
        """

        if tag in {"script", "style", "noscript"} and self._skip_depth > 0:
            self._skip_depth -= 1

    def handle_data(self, data: str) -> None:
        """Capture text content when inside visible sections.

        Args:
            data: Text chunk from HTML parser.
        """

        if self._skip_depth > 0:
            return
        text = data.strip()
        if text:
            self.parts.append(text)


def fetch_link_text(url: str, timeout_seconds: int = 5) -> str:
    """Fetch visible text from a URL for lesson distillation.

    Args:
        url: Source URL to fetch.
        timeout_seconds: Maximum request timeout.

    Returns:
        Extracted visible text from HTML response body.

    Raises:
        RuntimeError: If link retrieval fails.
    """

    request = Request(url=url, headers={"User-Agent": "ai-daily-coach-mvp/0.1"})
    try:
        with urlopen(request, timeout=timeout_seconds) as response:  # nosec B310
            body = response.read().decode("utf-8", errors="ignore")
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError(f"Failed to fetch link: {url}") from exc

    parser = _VisibleTextParser()
    parser.feed(body)
    return " ".join(parser.parts)


def _keyword_set(focus_text: str) -> set[str]:
    """Extract meaningful keywords from prompt/topic text.

    Args:
        focus_text: Combined topic and custom prompt text.

    Returns:
        Deduplicated keyword set.
    """

    stop_words = {
        "the",
        "and",
        "for",
        "with",
        "from",
        "that",
        "this",
        "into",
        "your",
        "how",
        "can",
        "are",
        "was",
        "will",
        "about",
        "show",
    }
    tokens = re.findall(r"[a-zA-Z][a-zA-Z0-9_-]{2,}", focus_text.lower())
    return {token for token in tokens if token not in stop_words}


def _compress_sentence(sentence: str) -> str:
    """Compress a sentence into a crisp, readable takeaway.

    Args:
        sentence: Source sentence.

    Returns:
        Cleaned and length-limited sentence.
    """

    cleaned = re.sub(r"\s+", " ", sentence).strip(" -")
    cleaned = re.sub(r"\[[0-9]+\]", "", cleaned).strip()
    if len(cleaned) > 180:
        cleaned = cleaned[:177].rsplit(" ", 1)[0] + "..."
    return cleaned


def _is_low_signal_sentence(sentence: str) -> bool:
    """Identify boilerplate sentences that should be skipped.

    Args:
        sentence: Candidate sentence from source text.

    Returns:
        ``True`` when sentence is likely navigation/legal boilerplate.
    """

    lowered = sentence.lower()
    boilerplate_markers = {
        "cookie",
        "privacy policy",
        "terms of service",
        "subscribe",
        "sign in",
        "all rights reserved",
        "javascript",
    }
    if any(marker in lowered for marker in boilerplate_markers):
        return True

    # Skip very short items and noisy UI fragments.
    if len(sentence.split()) < 8:
        return True
    if len(re.findall(r"[A-Za-z]", sentence)) < 20:
        return True
    return False


def _rewrite_takeaway(sentence: str) -> str:
    """Rewrite sentence into a concise lesson takeaway line.

    Args:
        sentence: Source sentence.

    Returns:
        Readable takeaway sentence.
    """

    concise = _compress_sentence(sentence)
    if not concise:
        return concise
    concise = concise.rstrip(".")
    return f"Takeaway: {concise}."


def distill_text_to_points(
    text: str,
    max_points: int = 4,
    focus_text: str = "",
) -> list[str]:
    """Distill raw text into concise, prompt-aware bullet points.

    Args:
        text: Raw source text to summarize.
        max_points: Maximum number of points to return.
        focus_text: Optional prompt/topic text used to rank relevance.

    Returns:
        Distilled bullet-point strings.
    """

    clean = re.sub(r"\s+", " ", text).strip()
    if not clean:
        return []

    sentences = [item.strip() for item in re.split(r"(?<=[.!?])\s+", clean) if item.strip()]
    keywords = _keyword_set(focus_text)
    points: list[str] = []

    scored: list[tuple[float, str]] = []
    for sentence in sentences:
        if _is_low_signal_sentence(sentence):
            continue
        lowered = sentence.lower()
        keyword_hits = sum(1 for token in keywords if token in lowered)
        length_score = min(len(sentence) / 120.0, 1.5)
        actionable_bonus = 0.4 if any(term in lowered for term in {"how", "steps", "setup", "automate", "build"}) else 0.0
        score = keyword_hits * 1.3 + length_score + actionable_bonus
        scored.append((score, sentence))

    ranked = sorted(scored, key=lambda item: item[0], reverse=True)
    for _, sentence in ranked:
        short = _rewrite_takeaway(sentence)
        if len(short) < 65:
            continue
        normalized = re.sub(r"[^a-z0-9 ]", "", short.lower())
        if any(normalized == re.sub(r"[^a-z0-9 ]", "", existing.lower()) for existing in points):
            continue
        points.append(short)
        if len(points) >= max_points:
            break

    return points


def build_learning_abstract(
    primary_topic: str,
    role: str,
    distilled_points: list[str],
    complexity: str,
    custom_prompt: str = "",
) -> str:
    """Build a concise abstract describing lesson outcomes.

    Args:
        primary_topic: Core lesson topic.
        role: Target learner role.
        distilled_points: Distilled source points.
        complexity: Complexity level.
        custom_prompt: Optional user-authored objective prompt.

    Returns:
        Plain-language abstract paragraph.
    """

    prompt_summary = re.sub(r"\s+", " ", custom_prompt).strip()
    prompt_focus = ""
    if prompt_summary:
        prompt_focus = f"Prompt focus: {_compress_sentence(prompt_summary)}"

    if distilled_points:
        preview = distilled_points[0].removeprefix("From ").strip()
        return (
            f"This lesson turns source material about {primary_topic} into a practical {complexity}-level "
            f"workflow for a {role}. You will extract key ideas, apply them in a small build exercise, "
            f"and leave with a customer-ready explanation. {prompt_focus or 'Primary learning focus:'} {preview}"
        )
    return (
        f"This lesson builds practical {primary_topic} skills for a {role} at {complexity} level. "
        "You will map concept to action, complete a small implementation exercise, and produce a reusable "
        f"customer-facing takeaway. {prompt_focus}".strip()
    )


def generate_lesson_payload(
    role: str,
    topic: str,
    complexity: str,
    *,
    topics: list[str] | None = None,
    source_links: list[str] | None = None,
    custom_prompt: str = "",
    lesson_depth: str = "standard",
) -> LessonPayload:
    """Generate a baseline lesson payload for MVP iteration.

    Args:
        role: Target role for lesson persona.
        topic: Learning topic for the daily lesson.
        complexity: Learning complexity label.
        topics: Optional list of sub-topics to cover.
        source_links: Optional curated links from user input.
        custom_prompt: Optional user-authored objective prompt for lesson quality.
        lesson_depth: Requested lesson depth.

    Returns:
        A `LessonPayload` object in draft state.
    """

    normalized_topics = [item.strip() for item in (topics or []) if item.strip()]
    primary_topic = topic.strip() or (normalized_topics[0] if normalized_topics else "daily learning")
    full_topic_list = [primary_topic, *[item for item in normalized_topics if item.lower() != primary_topic.lower()]]
    lesson_id = build_lesson_id(role=role, topic=primary_topic, complexity=complexity, topics=full_topic_list)
    title = f"Lesson of the Day: {primary_topic.title()}"

    steps = [
        f"Read the material with one goal: explain '{primary_topic}' simply for a {role}.",
        f"Write a crisp 3-sentence explanation (plain language + one technical sentence at {complexity} level).",
        f"Build a short hands-on exercise that applies '{primary_topic}' to a customer-facing workflow.",
        "Capture one failure mode and one mitigation you can communicate clearly.",
        "Extract a reusable checklist/snippet from your exercise.",
        "Practice a 60-second walkthrough you could reuse in a real conversation.",
    ]
    if custom_prompt.strip():
        objective = _compress_sentence(custom_prompt.strip())
        steps.insert(0, f"Objective prompt: {objective}")
    if len(full_topic_list) > 1:
        for sub_topic in full_topic_list[1:]:
            steps.append(f"Add a cross-topic note: how does '{sub_topic}' change or refine your approach?")

    has_user_links = bool(source_links)
    deep_dive_links = list(source_links or [])
    if not deep_dive_links:
        deep_dive_links = [
            "https://docs.github.com/",
            "https://platform.openai.com/docs/",
        ]

    provenance = []
    for url in deep_dive_links:
        provenance.append(SourceProvenance(title=_source_title_from_url(url), url=url, freshness=date.today()))

    distilled_points: list[str] = []
    if has_user_links:
        for url in deep_dive_links:
            try:
                source_text = fetch_link_text(url=url)
                points = distill_text_to_points(
                    text=source_text,
                    max_points=3,
                    focus_text=f"{primary_topic} {complexity} {custom_prompt} {' '.join(full_topic_list)}",
                )
                distilled_points.extend([f"From {_source_title_from_url(url)}: {point}" for point in points])
            except RuntimeError:
                # Fallback keeps lesson useful even when a source URL is unavailable.
                distilled_points.append(f"Source unavailable at generation time: {_source_title_from_url(url)}")

    if has_user_links and distilled_points:
        steps.insert(1, "Read the distilled source insights below and note one idea to try immediately.")
    else:
        distilled_points = [
            "Add source links to auto-distill blog insights into reusable lesson points."
        ]
    learning_abstract = build_learning_abstract(
        primary_topic=primary_topic,
        role=role,
        distilled_points=distilled_points,
        complexity=complexity,
        custom_prompt=custom_prompt,
    )

    return LessonPayload(
        id=lesson_id,
        title=title,
        who_for=role,
        time_minutes=_depth_to_minutes(lesson_depth=lesson_depth, complexity=complexity),
        learning_abstract=learning_abstract,
        steps=steps,
        success_check=(
            "You can explain the concept, demo your artifact, and map it to at least one customer scenario "
            "without reading notes."
        ),
        distilled_points=distilled_points[:8],
        deep_dive_links=deep_dive_links,
        source_provenance=provenance,
    )


def render_lesson_markdown(lesson: LessonPayload) -> str:
    """Render a lesson payload into a markdown artifact.

    Args:
        lesson: Lesson payload to render.

    Returns:
        Markdown string for extension and human reading.
    """

    steps_md = "\n".join([f"{idx}. {step}" for idx, step in enumerate(lesson.steps, start=1)])
    distilled_md = "\n".join([f"- {point}" for point in lesson.distilled_points])
    sources_md = "\n".join(
        [f"- [{source.title}]({source.url}) (freshness: {source.freshness.isoformat()})" for source in lesson.source_provenance]
    )

    return (
        f"# {lesson.title}\n\n"
        f"**Who for:** {lesson.who_for}  \n"
        f"**Estimated time:** {lesson.time_minutes} minutes  \n"
        f"**Lesson ID:** {lesson.id}\n\n"
        f"## Learning Abstract\n{lesson.learning_abstract}\n\n"
        f"## Distilled Source Insights\n{distilled_md}\n\n"
        f"## Steps\n{steps_md}\n\n"
        f"## Success Check\n{lesson.success_check}\n\n"
        f"## Deep Dive\n"
        + "\n".join([f"- {link}" for link in lesson.deep_dive_links])
        + "\n\n## Source Provenance\n"
        + sources_md
    )
