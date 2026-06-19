"""
GPT provider — uses the official OpenAI SDK (Chat Completions).

Reasoning input: reasoning-capable models (gpt-5 family) accept
`reasoning_effort` -> minimal | low | medium | high. They also use
`max_completion_tokens` (not `max_tokens`) and reject `temperature`, so we
branch on capability. Non-reasoning models (gpt-4o, gpt-4.1) take temperature
and ignore the effort input entirely.
"""

from __future__ import annotations

from openai import OpenAI

from config import supports_reasoning
from .base import GenerationResult


class GPTProvider:
    provider = "gpt"

    def __init__(self, model: str):
        self.model = model
        # Reads OPENAI_API_KEY from the environment.
        self.client = OpenAI()

    def complete(
        self,
        system: str,
        user: str,
        effort: str | None = None,
        max_tokens: int = 2000,
    ) -> GenerationResult:
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]
        kwargs: dict = {
            "model": self.model,
            "messages": messages,
            # Current models accept max_completion_tokens across the board.
            "max_completion_tokens": max_tokens,
        }

        is_reasoning = supports_reasoning("gpt", self.model)
        if is_reasoning:
            if effort:
                kwargs["reasoning_effort"] = effort
        else:
            # Only non-reasoning models accept a temperature.
            kwargs["temperature"] = 0.5

        resp = self.client.chat.completions.create(**kwargs)

        text = (resp.choices[0].message.content or "").strip()

        usage = {}
        if resp.usage:
            usage = {
                "input_tokens": resp.usage.prompt_tokens,
                "output_tokens": resp.usage.completion_tokens,
            }
        return GenerationResult(
            text=text,
            provider=self.provider,
            model=self.model,
            effort=effort if (is_reasoning and effort) else None,
            usage=usage,
        )
