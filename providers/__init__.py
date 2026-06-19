"""Provider factory: returns a Claude or GPT client behind one interface."""

from __future__ import annotations

from .base import GenerationResult, Provider


def get_provider(provider: str, model: str) -> Provider:
    if provider == "claude":
        from .claude_provider import ClaudeProvider

        return ClaudeProvider(model)
    if provider == "gpt":
        from .gpt_provider import GPTProvider

        return GPTProvider(model)
    raise ValueError(f"Unknown provider: {provider!r}")


__all__ = ["get_provider", "GenerationResult", "Provider"]
