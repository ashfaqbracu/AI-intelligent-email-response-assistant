"""
Claude provider — uses the official Anthropic SDK.

Reasoning input: when an `effort` is supplied (and the model supports it), we
enable adaptive thinking and set output_config.effort. This is the current,
correct way to control reasoning depth on Opus 4.8 / Sonnet 4.6 — budget_tokens
is removed on these models and assistant prefills are not used.
"""

from __future__ import annotations

import anthropic

from config import supports_reasoning
from .base import GenerationResult


class ClaudeProvider:
    provider = "claude"

    def __init__(self, model: str):
        self.model = model
        # Reads ANTHROPIC_API_KEY from the environment.
        self.client = anthropic.Anthropic()

    def complete(
        self,
        system: str,
        user: str,
        effort: str | None = None,
        max_tokens: int = 2000,
    ) -> GenerationResult:
        kwargs: dict = {
            "model": self.model,
            "max_tokens": max_tokens,
            "system": system,
            "messages": [{"role": "user", "content": user}],
        }

        use_effort = effort and supports_reasoning("claude", self.model)
        if use_effort:
            # Adaptive thinking + effort = the reasoning control on 4.x models.
            # Sent via extra_body so it works regardless of whether the installed
            # SDK version's typed params already include these newest fields.
            kwargs["extra_body"] = {
                "thinking": {"type": "adaptive"},
                "output_config": {"effort": effort},
            }

        resp = self.client.messages.create(**kwargs)

        text = "".join(b.text for b in resp.content if b.type == "text").strip()

        usage = {
            "input_tokens": getattr(resp.usage, "input_tokens", None),
            "output_tokens": getattr(resp.usage, "output_tokens", None),
        }
        return GenerationResult(
            text=text,
            provider=self.provider,
            model=self.model,
            effort=effort if use_effort else None,
            usage=usage,
        )
