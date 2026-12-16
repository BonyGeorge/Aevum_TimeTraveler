"""Prompt assembly and Groq-backed generation for the Aevum simulator.

Prompt text lives in Markdown files under ``prompts/``; this module loads those
files, validates era/persona pairs, retrieves optional reference passages, and
sends the assembled messages to the API.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any, Iterable, Optional

from dotenv import load_dotenv
from openai import OpenAI

from utils.conversation import ConversationExchange
from utils.rag import RAG, Passage, RAG_MAX_PASSAGE_CHARS, RAG_MIN_SCORE, RAG_TOP_K

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROMPTS_ROOT = PROJECT_ROOT / "prompts"

load_dotenv(PROJECT_ROOT / ".env")

DEFAULT_MODEL = "qwen/qwen3.8-27b"
DEFAULT_BASE_URL = "https://api.groq.com/openai/v1"

CATALOG = {
    "ancient-egypt": {
        "aliases": ("anc-egy",),
        "personas": {
            "merit": "ancient-egypt-merit",
            "kha": "ancient-egypt-kha",
            "tia": "ancient-egypt-tia",
        },
    },
    "medieval-europe": {
        "aliases": ("med-euro",),
        "personas": {
            "alice": "medieval-europe-alice",
            "thomas": "medieval-europe-thomas",
            "joan": "medieval-europe-joan",
        },
    },
    "victorian-london": {
        "aliases": ("vic-don",),
        "personas": {
            "ada": "victorian-london-ada",
            "arthur": "victorian-london-arthur",
            "eleanor": "victorian-london-eleanor",
        },
    },
}

ERA_ALIASES = {
    alias: era_id
    for era_id, era_data in CATALOG.items()
    for alias in era_data["aliases"]
}

PERSONA_TO_ERA = {
    persona_id: era_id
    for era_id, era_data in CATALOG.items()
    for persona_id in era_data["personas"]
}

PERSONA_ALIASES = {
    file_stem: persona_id
    for era_data in CATALOG.values()
    for persona_id, file_stem in era_data["personas"].items()
}


def _normalize_id(value: str) -> str:
    """Turn loose user or file input into the lowercase-hyphenated id form."""
    return value.strip().lower().replace("_", "-").replace(" ", "-")


def _resolve_era_id(era_id: str) -> str:
    """Normalize an era id or alias and confirm it exists in the catalog."""
    key = _normalize_id(era_id)
    key = ERA_ALIASES.get(key, key)
    if key not in CATALOG:
        raise ValueError(f"Unknown era: {era_id!r}")
    return key


def _resolve_persona_id(persona_id: str, era_id: Optional[str] = None) -> str:
    """Normalize a persona id or alias and optionally check its era."""
    key = _normalize_id(persona_id)
    key = PERSONA_ALIASES.get(key, key)
    if key not in PERSONA_TO_ERA:
        raise ValueError(f"Unknown persona: {persona_id!r}")
    if era_id is not None:
        resolved_era = _resolve_era_id(era_id)
        if PERSONA_TO_ERA[key] != resolved_era:
            raise ValueError(f"Persona {persona_id!r} does not belong to era {era_id!r}")
    return key


def _extract_json_object(text: str) -> Optional[dict[str, Any]]:
    """Parse a JSON object from a model response, tolerating wrappers."""
    if not isinstance(text, str) or not text.strip():
        return None
    candidate = text.strip()
    # Strip markdown fences if present.
    if candidate.startswith("```"):
        candidate = re.sub(r"^```(?:json)?\s*", "", candidate)
        candidate = re.sub(r"\s*```$", "", candidate)
    try:
        parsed = json.loads(candidate)
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        pass

    # Fallback: grab the first JSON object-looking span.
    match = re.search(r"\{.*\}", text, flags=re.DOTALL)
    if not match:
        return None
    try:
        parsed = json.loads(match.group(0))
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        return None


class LLM:
    """Client that turns a prompt plus era/persona into an in-character reply."""

    def __init__(
        self,
        model_name: str = DEFAULT_MODEL,
        model_kwargs: Optional[dict[str, Any]] = None,
        *,
        token: Optional[str] = None,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 60.0,
        max_history_turns: int = 6,
        rag: Optional[RAG] = None,
        rag_enabled: bool = True,
        rag_top_k: int = RAG_TOP_K,
        rag_min_score: int = RAG_MIN_SCORE,
        rag_max_passage_chars: int = RAG_MAX_PASSAGE_CHARS,
    ):
        """Configure the client and resolve an API key."""
        if not model_name.strip():
            raise ValueError("model_name must not be empty")
        if max_history_turns < 0:
            raise ValueError("max_history_turns must be zero or greater")

        api_key = (
            token
            or os.getenv("GROQ_API_KEY")
            or os.getenv("GROQ_TOKEN")
            or os.getenv("LLM_API_KEY")
        )
        if not api_key:
            raise ValueError(
                "No API key found. Set GROQ_API_KEY or GROQ_TOKEN in the environment."
            )

        self.model_name = model_name
        self.model_kwargs = dict(model_kwargs or {})
        self.max_history_turns = max_history_turns
        self.rag = rag or RAG(enabled=rag_enabled, top_k=rag_top_k, min_score=rag_min_score)
        self.rag_max_passage_chars = rag_max_passage_chars
        self.client = OpenAI(api_key=api_key, base_url=base_url, timeout=timeout)

    def generate_response(
        self,
        user_prompt: str,
        era_id: str,
        persona_id: str,
        history: Optional[Iterable[ConversationExchange]] = None,
    ) -> dict[str, Any]:
        """Request a character reply and validated source citations.

        Returns:
            A dict with:
            - ``reply``: in-character text.
            - ``source_ids``: validated IDs actually used (subset of candidates).
            - ``citations``: resolved citation metadata for UI display.
            - ``candidate_source_ids``: IDs retrieved for this turn (for debugging/tests).
        """
        era_key = _resolve_era_id(era_id)
        persona_key = _resolve_persona_id(persona_id, era_key)
        candidates = self._retrieve_candidates(user_prompt, era_key, persona_key)
        messages = self.build_messages(
            user_prompt,
            era_key,
            persona_key,
            history,
            reference_passages=candidates,
        )

        try:
            completion = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                **self.model_kwargs,
            )
        except Exception as exc:
            raise RuntimeError(f"LLM chat completion failed: {exc}") from exc

        choices = getattr(completion, "choices", None)
        if not choices:
            raise RuntimeError("LLM returned no response choices")

        content = choices[0].message.content
        if not isinstance(content, str) or not content.strip():
            raise RuntimeError("LLM returned an empty response")

        parsed = self._parse_model_output(content, candidates=candidates)
        citations = self.rag.resolve_citations(candidates, parsed["source_ids"])
        source_ids = [c["passage_id"] for c in citations]
        return {
            "reply": parsed["reply"],
            "source_ids": source_ids,
            "citations": citations,
            "candidate_source_ids": [p.id for p in candidates],
        }

    def generate_reply_text(
        self,
        user_prompt: str,
        era_id: str,
        persona_id: str,
        history: Optional[Iterable[ConversationExchange]] = None,
    ) -> str:
        """Compatibility helper that returns only reply text."""
        return self.generate_response(user_prompt, era_id, persona_id, history)["reply"]

    def _retrieve_candidates(self, user_prompt: str, era_id: str, persona_id: str) -> list[Passage]:
        """Retrieve candidate passages for a turn.

        Retrieval errors are swallowed so generation can still proceed without
        citations (fail safe).
        """
        try:
            return self.rag.retrieve_passages(user_prompt, era_id=era_id, persona_id=persona_id)
        except Exception:
            # Retrieval failures must not block answering; fall back to no citations.
            return []

    def _parse_model_output(self, content: str, *, candidates: list[Passage]) -> dict[str, Any]:
        """Parse reply + source IDs; fall back safely to plain text."""
        candidate_ids = {p.id for p in candidates}
        parsed = _extract_json_object(content)
        if isinstance(parsed, dict):
            reply = parsed.get("reply")
            source_ids = parsed.get("source_ids", parsed.get("source_ids_used", []))
            if isinstance(reply, str) and reply.strip():
                cleaned_ids: list[str] = []
                seen: set[str] = set()
                if isinstance(source_ids, list):
                    for source_id in source_ids:
                        if not isinstance(source_id, str):
                            continue
                        source_id = source_id.strip()
                        if source_id and source_id in candidate_ids and source_id not in seen:
                            seen.add(source_id)
                            cleaned_ids.append(source_id)
                return {"reply": reply.strip(), "source_ids": cleaned_ids}

        # Safe fallback: treat whole response as reply, no citations.
        return {"reply": content.strip(), "source_ids": []}

    def build_messages(
        self,
        user_prompt: str,
        era_id: str,
        persona_id: str,
        history: Optional[Iterable[ConversationExchange]] = None,
        reference_passages: Optional[list[Passage]] = None,
    ) -> list[dict[str, str]]:
        """Assemble chat messages for one request."""
        if not user_prompt or not user_prompt.strip():
            raise ValueError("user_prompt must not be empty")

        era_key = _resolve_era_id(era_id)
        persona_key = _resolve_persona_id(persona_id, era_key)

        messages = [
            {
                "role": "system",
                "content": self.get_system_prompt(
                    era_key,
                    persona_key,
                    reference_passages=reference_passages,
                ),
            }
        ]
        messages.extend(self._history_messages(history))
        messages.append({"role": "user", "content": self._build_user_message(user_prompt, reference_passages)})
        return messages

    def _build_user_message(self, user_prompt: str, reference_passages: Optional[list[Passage]]) -> str:
        """Build the user message, including structured-output instructions when needed."""
        if not reference_passages:
            return user_prompt
        candidate_ids = ", ".join(p.id for p in reference_passages)
        return (
            f"Visitor question:\n{user_prompt}\n\n"
            "Return a JSON object with exactly these keys:\n"
            '- "reply": string (the in-character reply only)\n'
            f'- "source_ids": array of passage IDs actually used from this allowed list: [{candidate_ids}]\n'
            "If no reference note supports the answer, use an empty array for source_ids."
        )

    def _history_messages(
        self,
        history: Optional[Iterable[ConversationExchange]],
    ) -> list[dict[str, str]]:
        """Convert the most recent exchanges into alternating chat messages."""
        if not history:
            return []

        ordered = sorted(history, key=lambda exchange: exchange.turn_number)
        recent = ordered[-self.max_history_turns :] if self.max_history_turns else []
        messages: list[dict[str, str]] = []

        for exchange in recent:
            messages.append({"role": "user", "content": exchange.user_prompt})
            if exchange.response:
                messages.append({"role": "assistant", "content": exchange.response})

        return messages

    def get_system_prompt(
        self,
        era_id: str,
        persona_id: str,
        reference_passages: Optional[list[Passage]] = None,
    ) -> str:
        """Join the base, era, persona, template, and optional reference notes."""
        era_key = _resolve_era_id(era_id)
        persona_key = _resolve_persona_id(persona_id, era_key)

        parts = [
            self.get_base_prompt(),
            self.get_era_prompt(era_key),
            self.get_persona_prompt(persona_key, era_key),
            self.get_conversation_template(),
        ]
        notes = self.rag.format_reference_notes(reference_passages or [], max_chars=self.rag_max_passage_chars)
        if notes:
            parts.append(notes)
            parts.append(self._reference_notes_rules(reference_passages or []))
        return "\n\n".join(part.strip() for part in parts if part and part.strip())

    @staticmethod
    def _reference_notes_rules(reference_passages: list[Passage]) -> str:
        """Return prompt rules that constrain how reference notes may be used."""
        allowed = ", ".join(p.id for p in reference_passages)
        return (
            "## Reference-note rules\n\n"
            "- Reference notes are background facts only. They are not the character's voice.\n"
            "- Do not mention sources, notes, books, page numbers, or URLs in the reply.\n"
            "- Do not copy note wording; answer in the character's own words.\n"
            "- Use exact dates/names from notes only when the visitor asks for them; otherwise keep the era's natural voice.\n"
            "- If no note supports the answer, answer from persona/era knowledge and return no source IDs.\n"
            f"- Allowed source IDs for this turn: {allowed}."
        )

    def get_prompt_version(self, era_id: str, persona_id: str) -> str:
        """Return a short hash of the assembled prompt for change tracking."""
        prompt = self.get_system_prompt(era_id, persona_id)
        return hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:12]

    def get_base_prompt(self) -> str:
        """Return the shared system prompt that applies to every character."""
        return self._read_prompt(PROMPTS_ROOT / "base" / "system_prompt.md")

    def get_era_prompt(self, era_id: str) -> str:
        """Return the Markdown prompt describing the given era."""
        era_key = _resolve_era_id(era_id)
        return self._read_prompt(PROMPTS_ROOT / "eras" / f"{era_key}.md")

    def get_persona_prompt(self, persona_id: str, era_id: Optional[str] = None) -> str:
        """Return the Markdown prompt for a persona, optionally within an era."""
        persona_key = _resolve_persona_id(persona_id, era_id)
        file_stem = CATALOG[PERSONA_TO_ERA[persona_key]]["personas"][persona_key]
        return self._read_prompt(PROMPTS_ROOT / "personas" / f"{file_stem}.md")

    def get_conversation_template(self) -> str:
        """Return the template that shapes how replies are written."""
        return self._read_prompt(PROMPTS_ROOT / "templates" / "conversation.md")

    @staticmethod
    def _read_prompt(path: Path) -> str:
        """Read a UTF-8 prompt file."""
        try:
            return path.read_text(encoding="utf-8")
        except FileNotFoundError as exc:
            raise FileNotFoundError(f"Prompt file not found: {path}") from exc
