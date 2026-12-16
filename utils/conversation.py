"""Pydantic models for a conversation and the exchanges that make it up."""

from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class SafetyRating(str, Enum):
    """Safety classification for a single exchange's response."""

    SAFE = "safe"
    CAUTION = "caution"
    BLOCKED = "blocked"


class Citation(BaseModel):
    """A resolved source citation shown by the UI (never by the character)."""

    model_config = ConfigDict(extra="forbid")

    passage_id: str = Field(min_length=1)
    source_title: str = Field(min_length=1)
    source_authors: list[str] = Field(default_factory=list)
    source_url: str = Field(min_length=1)
    section: str = Field(min_length=1)
    page: str = Field(min_length=1)
    license: Optional[str] = None
    excerpt: str = Field(min_length=1)


class ConversationExchange(BaseModel):
    """One turn: the visitor's prompt plus the character's reply.

    Exchanges are immutable in identity terms: the era, persona, and prompt
    version recorded here must match the conversation that owns them.
    """

    model_config = ConfigDict(
        extra="forbid",
        validate_assignment=True,
    )

    conversation_id: str = Field(min_length=1)
    turn_number: int = Field(ge=1)
    era_id: str = Field(min_length=1)
    persona_id: str = Field(min_length=1)
    prompt_version: str = Field(min_length=1)
    user_prompt: str = Field(min_length=1)
    response: Optional[str] = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    safety_rating: Optional[SafetyRating] = None
    source_ids: list[str] = Field(default_factory=list)
    citations: list[Citation] = Field(default_factory=list)


class Conversation(BaseModel):
    """A dialogue with one character, scoped to a single era and persona."""

    model_config = ConfigDict(
        extra="forbid",
        validate_assignment=True,
    )

    conversation_id: str = Field(min_length=1)
    era_id: str = Field(min_length=1)
    persona_id: str = Field(min_length=1)
    prompt_version: str = Field(min_length=1)
    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    ended_at: Optional[datetime] = None
    exchanges: list[ConversationExchange] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_exchanges(self) -> "Conversation":
        """Validate that exchanges belong to this conversation.

        Turn numbers must be unique, each exchange's ids must match the
        conversation, and ``ended_at`` cannot precede ``started_at``.

        Raises:
            ValueError: If any of those checks fail.
        """

        turn_numbers = [exchange.turn_number for exchange in self.exchanges]

        if len(turn_numbers) != len(set(turn_numbers)):
            raise ValueError("turn_number values must be unique within a conversation")

        for exchange in self.exchanges:
            if exchange.conversation_id != self.conversation_id:
                raise ValueError("exchange conversation_id must match its conversation")

            if exchange.era_id != self.era_id or exchange.persona_id != self.persona_id:
                raise ValueError("exchange era_id and persona_id must match its conversation")

        if self.ended_at is not None and self.ended_at < self.started_at:
            raise ValueError("ended_at must be after started_at")

        return self
