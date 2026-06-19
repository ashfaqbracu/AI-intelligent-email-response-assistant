"""Shared provider interface and result type."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class GenerationResult:
    text: str
    provider: str
    model: str
    effort: str | None
    usage: dict = field(default_factory=dict)


class Provider(Protocol):
    provider: str
    model: str

    def complete(
        self,
        system: str,
        user: str,
        effort: str | None = None,
        max_tokens: int = 2000,
    ) -> GenerationResult:
        """Run one completion. `effort` is ignored by non-reasoning models."""
        ...
