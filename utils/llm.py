"""Prompt assembly and Groq-backed generation for the Aevum simulator.

Prompt text lives in Markdown files under ``prompts/``; this module loads those
files, validates era/persona pairs, and sends the assembled messages to the
API.
"""

import hashlib
import os
from pathlib import Path
from typing import Any, Iterable, Optional
from dotenv import load_dotenv
from openai import OpenAI

from utils.conversation import ConversationExchange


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
    """Normalize an era id or alias and confirm it exists in the catalog.

    Raises:
        ValueError: If the era is unknown.
    """
    key = _normalize_id(era_id)
    key = ERA_ALIASES.get(key, key)

    if key not in CATALOG:
        raise ValueError(f"Unknown era: {era_id!r}")

    return key


def _resolve_persona_id(persona_id: str, era_id: Optional[str] = None) -> str:
    """Normalize a persona id or alias and optionally check its era.

    Args:
        persona_id: Persona key, display name, or prompt file stem.
        era_id: Era the persona is expected to belong to.

    Returns:
        The canonical persona id.

    Raises:
        ValueError: If the persona is unknown or does not belong to ``era_id``.
    """
    key = _normalize_id(persona_id)
    key = PERSONA_ALIASES.get(key, key)

    if key not in PERSONA_TO_ERA:
        raise ValueError(f"Unknown persona: {persona_id!r}")

    if era_id is not None:
        resolved_era = _resolve_era_id(era_id)
        if PERSONA_TO_ERA[key] != resolved_era:
            raise ValueError(
                f"Persona {persona_id!r} does not belong to era {era_id!r}"
            )

    return key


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
    ):
        """Configure the client and resolve an API key.

        Args:
            model_name: Model identifier sent to the API.
            model_kwargs: Extra generation options such as ``temperature``.
            token: Explicit API key, overriding the environment.
            base_url: OpenAI-compatible endpoint.
            timeout: Request timeout in seconds.
            max_history_turns: How many past exchanges to include as context.

        Raises:
            ValueError: If the model name is empty, the history limit is
                negative, or no API key can be found.
        """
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
        self.client = OpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout,
        )

    def generate_response(
        self,
        user_prompt: str,
        era_id: str,
        persona_id: str,
        history: Optional[Iterable[ConversationExchange]] = None,
    ) -> str:
        """Request a character reply from the model.

        Args:
            user_prompt: The visitor's latest message.
            era_id: Destination era key or alias.
            persona_id: Character key or alias.
            history: Earlier exchanges used as short-term memory.

        Returns:
            The reply text, stripped of surrounding whitespace.

        Raises:
            RuntimeError: If the request fails, returns no choices, or returns
                empty content.
        """
        messages = self.build_messages(user_prompt, era_id, persona_id, history)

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

        return content.strip()

    def build_messages(
        self,
        user_prompt: str,
        era_id: str,
        persona_id: str,
        history: Optional[Iterable[ConversationExchange]] = None,
    ) -> list[dict[str, str]]:
        """Assemble the chat messages for one request.

        The system message carries the layered prompts; recent history follows,
        then the visitor's new prompt.

        Raises:
            ValueError: If ``user_prompt`` is empty or the era/persona is invalid.
        """
        if not user_prompt or not user_prompt.strip():
            raise ValueError("user_prompt must not be empty")

        era_key = _resolve_era_id(era_id)
        persona_key = _resolve_persona_id(persona_id, era_key)

        messages = [
            {
                "role": "system",
                "content": self.get_system_prompt(era_key, persona_key),
            }
        ]

        messages.extend(self._history_messages(history))
        messages.append({"role": "user", "content": user_prompt})

        return messages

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

    def get_system_prompt(self, era_id: str, persona_id: str) -> str:
        """Join the base, era, persona, and conversation-template prompts."""
        era_key = _resolve_era_id(era_id)
        persona_key = _resolve_persona_id(persona_id, era_key)

        parts = [
            self.get_base_prompt(),
            self.get_era_prompt(era_key),
            self.get_persona_prompt(persona_key, era_key),
            self.get_conversation_template(),
        ]
        return "\n\n".join(part.strip() for part in parts if part.strip())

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

    def get_persona_prompt(
        self,
        persona_id: str,
        era_id: Optional[str] = None,
    ) -> str:
        """Return the Markdown prompt for a persona, optionally within an era."""
        persona_key = _resolve_persona_id(persona_id, era_id)
        file_stem = CATALOG[PERSONA_TO_ERA[persona_key]]["personas"][persona_key]
        return self._read_prompt(PROMPTS_ROOT / "personas" / f"{file_stem}.md")

    def get_conversation_template(self) -> str:
        """Return the template that shapes how replies are written."""
        return self._read_prompt(PROMPTS_ROOT / "templates" / "conversation.md")

    @staticmethod
    def _read_prompt(path: Path) -> str:
        """Read a UTF-8 prompt file.

        Raises:
            FileNotFoundError: If the prompt file is missing.
        """
        try:
            return path.read_text(encoding="utf-8")
        except FileNotFoundError as exc:
            raise FileNotFoundError(f"Prompt file not found: {path}") from exc
