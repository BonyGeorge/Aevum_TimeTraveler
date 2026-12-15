from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from typing import Iterable, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PASSAGES_DIR = PROJECT_ROOT / "sources" / "passages"

RAG_TOP_K = 3
RAG_MIN_SCORE = 2

KNOWN_ERAS = {
    "ancient-egypt",
    "medieval-europe",
    "victorian-london",
}

KNOWN_PERSONAS_BY_ERA = {
    "ancient-egypt": {"merit", "kha", "tia"},
    "medieval-europe": {"alice", "thomas", "joan"},
    "victorian-london": {"ada", "arthur", "eleanor"},
}

KNOWN_PERSONAS = {
    persona for personas in KNOWN_PERSONAS_BY_ERA.values() for persona in personas
}

# Generic tokens that create entity-overlap false positives (e.g. "Cairo, Egypt").
ERA_GENERIC_TOKENS = {
    "ancient",
    "egypt",
    "medieval",
    "europe",
    "victorian",
    "london",
    "england",
    "nile",
    "valley",
}

STOPWORDS = {
    "a",
    "about",
    "after",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "before",
    "but",
    "by",
    "can",
    "could",
    "did",
    "do",
    "does",
    "for",
    "from",
    "had",
    "has",
    "have",
    "he",
    "her",
    "hers",
    "him",
    "his",
    "how",
    "i",
    "if",
    "in",
    "into",
    "is",
    "it",
    "its",
    "like",
    "me",
    "my",
    "of",
    "on",
    "or",
    "our",
    "she",
    "so",
    "tell",
    "than",
    "that",
    "the",
    "their",
    "them",
    "then",
    "there",
    "these",
    "they",
    "this",
    "to",
    "was",
    "we",
    "were",
    "what",
    "when",
    "where",
    "which",
    "who",
    "why",
    "with",
    "would",
    "you",
    "your",
}


class Passage(BaseModel):
    """A passage of text retrieved from a knowledge source."""

    id: str = Field(min_length=1)
    era: str = Field(min_length=1)
    personas: list[str] = Field(min_length=1)
    topic: str = Field(min_length=1)
    source_title: str = Field(min_length=1)
    source_authors: list[str] = Field(min_length=1)
    source_url: str = Field(min_length=1)
    section: str = Field(min_length=1)
    page: str = Field(min_length=1)
    license: Optional[str] = None
    text: str = Field(min_length=1)

    @field_validator("era")
    @classmethod
    def validate_era(cls, value: str) -> str:
        era = value.strip()
        if era not in KNOWN_ERAS:
            raise ValueError(f"Unknown era: {era!r}")
        return era

    @field_validator("personas")
    @classmethod
    def validate_personas(cls, value: list[str]) -> list[str]:
        personas = []
        for item in value:
            persona = item.strip()
            if not persona:
                raise ValueError("Persona ids must not be empty")
            if persona not in KNOWN_PERSONAS:
                raise ValueError(f"Unknown persona: {persona!r}")
            personas.append(persona)
        if not personas:
            raise ValueError("At least one persona is required")
        return personas

    @model_validator(mode="after")
    def validate_personas_match_era(self) -> "Passage":
        allowed = KNOWN_PERSONAS_BY_ERA[self.era]
        for persona in self.personas:
            if persona not in allowed:
                raise ValueError(
                    f"Persona {persona!r} does not belong to era {self.era!r}"
                )
        return self


def _clean_markdown_value(value: str) -> str:
    value = value.strip()
    # Remove simple markdown emphasis used in source metadata.
    value = value.replace("**", "").replace("*", "")
    return value.strip()


def _parse_source_metadata(content: str, source_path: Path) -> dict[str, object]:
    """Extract file-level source metadata from a passage markdown file."""
    metadata: dict[str, object] = {}
    patterns = {
        "source_title": r"^- \*\*Book:\*\* (?P<value>.+)$",
        "source_authors": r"^- \*\*Authors:\*\* (?P<value>.+)$",
        "source_url": r"^- \*\*URL:\*\* (?P<value>.+)$",
        "license": r"^- \*\*License:\*\* (?P<value>.+)$",
    }
    for key, pattern in patterns.items():
        match = re.search(pattern, content, flags=re.MULTILINE)
        if not match:
            raise ValueError(f"Missing {key} metadata in {source_path}")
        raw = _clean_markdown_value(match.group("value"))
        if key == "source_authors":
            authors = [part.strip() for part in raw.split(",") if part.strip()]
            if not authors:
                raise ValueError(f"Missing authors in {source_path}")
            metadata[key] = authors
        elif key == "source_title":
            metadata[key] = raw
        else:
            metadata[key] = raw

    required = {"source_title", "source_authors", "source_url", "license"}
    missing = required - metadata.keys()
    if missing:
        raise ValueError(f"Missing metadata {sorted(missing)} in {source_path}")
    return metadata


def _parse_page_and_section(value: str, passage_id: str, source_path: Path) -> tuple[str, str]:
    """Split a page field into page number/range and section label."""
    raw = _clean_markdown_value(value)
    match = re.match(r"^(?P<page>.+?)\s*(?:\((?P<section>.+)\))?$", raw)
    if not match:
        raise ValueError(f"Invalid page field for {passage_id} in {source_path}")
    page = (match.group("page") or "").strip()
    section = (match.group("section") or "").strip()
    if not page:
        raise ValueError(f"Missing page for {passage_id} in {source_path}")
    if not section:
        # Keep section required by schema; fall back to page context when absent.
        section = f"Page {page}"
    return page, section


def _parse_passage_block(
    block: str,
    source_path: Path,
    source_metadata: dict[str, object],
) -> Optional[Passage]:
    """Parse one markdown passage block into a Passage."""
    lines = block.strip().splitlines()
    if not lines:
        return None

    heading = lines[0].strip()
    if not heading or heading.lower() == "coverage notes":
        return None
    # Skip non-passage headings that don't look like IDs.
    if not re.match(r"^[a-z0-9][a-z0-9-]*$", heading):
        return None

    passage_id = heading
    fields: dict[str, str] = {}
    text_lines: list[str] = []

    for line in lines[1:]:
        field_match = re.match(r"^- \*\*(?P<key>[^*]+):\*\* (?P<value>.+)$", line.strip())
        if field_match:
            fields[field_match.group("key").strip().lower()] = field_match.group("value").strip()
            continue
        if line.startswith(">"):
            text_lines.append(line[1:].lstrip())

    required_fields = {"era", "personas", "topic", "page"}
    missing = required_fields - fields.keys()
    if missing:
        raise ValueError(
            f"Missing fields {sorted(missing)} for passage {passage_id} in {source_path}"
        )

    # Preserve paragraph breaks within blockquotes; drop empty lines at edges.
    text_parts: list[str] = []
    paragraph: list[str] = []
    for line in text_lines:
        if line.strip():
            paragraph.append(line.strip())
        elif paragraph:
            text_parts.append(" ".join(paragraph))
            paragraph = []
    if paragraph:
        text_parts.append(" ".join(paragraph))
    text = "\n\n".join(text_parts).strip()
    if not text:
        raise ValueError(f"Missing text for passage {passage_id} in {source_path}")

    personas = [part.strip() for part in fields["personas"].split(",") if part.strip()]
    page, section = _parse_page_and_section(fields["page"], passage_id, source_path)

    return Passage(
        id=passage_id,
        era=_clean_markdown_value(fields["era"]),
        personas=personas,
        topic=_clean_markdown_value(fields["topic"]),
        source_title=str(source_metadata["source_title"]),
        source_authors=list(source_metadata["source_authors"]),
        source_url=str(source_metadata["source_url"]),
        section=section,
        page=page,
        license=str(source_metadata["license"]),
        text=text,
    )


def load_passages_from_files(files: Iterable[str | Path]) -> list[Passage]:
    """Load and validate passages from Markdown corpus files.

    Args:
        files: Markdown passage files to parse.

    Returns:
        Parsed passages in file order.

    Raises:
        FileNotFoundError: If a passage file is missing.
        ValueError: If a file is malformed or contains invalid/duplicate IDs.
    """
    passages: list[Passage] = []
    seen_ids: set[str] = set()

    for file_path in files:
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Passage file not found: {path}")

        content = path.read_text(encoding="utf-8")
        source_metadata = _parse_source_metadata(content, path)
        blocks = re.split(r"(?m)^## ", content)

        # First block is file header/preamble.
        for block in blocks[1:]:
            passage = _parse_passage_block(block, path, source_metadata)
            if passage is None:
                continue
            if passage.id in seen_ids:
                raise ValueError(f"Duplicate passage id: {passage.id!r}")
            seen_ids.add(passage.id)
            passages.append(passage)

    return passages


def get_passage_files(passages_dir: Path = PASSAGES_DIR) -> list[Path]:
    """Return Markdown passage corpus files, excluding README."""
    if not passages_dir.exists():
        raise FileNotFoundError(f"Passages directory not found: {passages_dir}")
    return sorted(
        path
        for path in passages_dir.glob("*.md")
        if path.name.lower() != "readme.md"
    )


@lru_cache(maxsize=1)
def load_passages() -> list[Passage]:
    """Load the default corpus once and cache it for the process."""
    return load_passages_from_files(get_passage_files())


def clear_passage_cache() -> None:
    """Clear the cached corpus (useful for tests/reloads)."""
    load_passages.cache_clear()


def _normalize_token_text(value: str) -> str:
    return value.lower().replace("’", "'").replace("`", "'")


def _tokenize(value: str) -> set[str]:
    """Tokenize text into lowercase alphanumeric terms."""
    tokens = set(re.findall(r"[a-z0-9']+", _normalize_token_text(value)))
    cleaned: set[str] = set()
    for token in tokens:
        token = token.strip("'")
        if len(token) < 2:
            continue
        cleaned.add(token)
    return cleaned


def _support_tokens(question: str, era_id: str, persona_id: str) -> set[str]:
    """Return question tokens that are meaningful for retrieval support."""
    blocked = set(STOPWORDS) | set(ERA_GENERIC_TOKENS) | {persona_id.lower()}
    blocked.update(_tokenize(era_id))
    blocked.update(_tokenize(persona_id))
    return {token for token in _tokenize(question) if token not in blocked}


def _score_passage(question_tokens: set[str], passage: Passage) -> int:
    """Score a passage by unique keyword overlap with topic and text."""
    if not question_tokens:
        return 0
    topic_tokens = _tokenize(passage.topic)
    text_tokens = _tokenize(passage.text)
    topic_overlap = len(question_tokens & topic_tokens)
    text_overlap = len(question_tokens & text_tokens)
    # Topic matches are stronger than incidental body matches.
    return (topic_overlap * 3) + text_overlap


def retrieve_passages(
    question: str,
    era_id: str,
    persona_id: str,
    k: int = RAG_TOP_K,
    min_score: int = RAG_MIN_SCORE,
) -> list[Passage]:
    """Retrieve top passages that support a question for an era/persona.

    Retrieval is intentionally conservative: it uses era/persona filtering and
    simple keyword overlap. If no passage passes the support gate, it returns an
    empty list so the caller can fall back to normal persona answering.

    Args:
        question: The user's question.
        era_id: Canonical era id (e.g. ``"ancient-egypt"``).
        persona_id: Canonical persona id (e.g. ``"merit"``).
        k: Maximum number of passages to return.
        min_score: Minimum overlap score required for a passage to be returned.

    Returns:
        Top matching passages in descending score order.

    Raises:
        ValueError: If era/persona ids are unknown or mismatched.
    """
    if era_id not in KNOWN_ERAS:
        raise ValueError(f"Unknown era: {era_id!r}")
    if persona_id not in KNOWN_PERSONAS:
        raise ValueError(f"Unknown persona: {persona_id!r}")
    if persona_id not in KNOWN_PERSONAS_BY_ERA[era_id]:
        raise ValueError(f"Persona {persona_id!r} does not belong to era {era_id!r}")
    if k <= 0:
        return []

    question_tokens = _support_tokens(question, era_id=era_id, persona_id=persona_id)
    if not question_tokens:
        return []

    # Hard era filter first.
    era_passages = [p for p in load_passages() if p.era == era_id]

    # Prefer passages tagged for the active persona.
    persona_passages = [p for p in era_passages if persona_id in p.personas]
    candidates = persona_passages or era_passages

    scored: list[tuple[int, int, Passage]] = []
    for passage in candidates:
        score = _score_passage(question_tokens, passage)
        if score < min_score:
            continue
        persona_bonus = 1 if persona_id in passage.personas else 0
        scored.append((score, persona_bonus, passage))

    scored.sort(key=lambda item: (item[0], item[1], item[2].id), reverse=True)
    return [passage for _, _, passage in scored[:k]]


class RAG:
    """Placeholder RAG pipeline; retrieval/generation are implemented later."""

    def __init__(self, retriever=None, generator=None):
        self.retriever = retriever
        self.generator = generator

    def retrieve_passages(
        self,
        question: str,
        era_id: str,
        persona_id: str,
        top_k: int = RAG_TOP_K,
        min_score: int = RAG_MIN_SCORE,
    ) -> list[Passage]:
        """Convenience wrapper around module-level retrieval."""
        return retrieve_passages(
            question=question,
            era_id=era_id,
            persona_id=persona_id,
            k=top_k,
            min_score=min_score,
        )
