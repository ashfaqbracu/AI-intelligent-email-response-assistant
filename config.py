"""
Central registry of the providers, models, and the reasoning ("effort") input
each model exposes.

This is what powers the "model + reasoning input availability" requirement:
the terminal UI reads from MODELS to show the user which models exist and what
reasoning levels (if any) each one accepts.

Reasoning input semantics
-------------------------
* Claude (Anthropic SDK): adaptive thinking is turned on and depth is controlled
  by `output_config.effort` -> one of low | medium | high | max.
* GPT (OpenAI SDK): reasoning models accept `reasoning_effort` ->
  one of minimal | low | medium | high. Non-reasoning models accept nothing.

A model whose "reasoning" list is empty does not support a reasoning input; the
UI will simply skip the effort prompt for it.
"""

from __future__ import annotations

MODELS: dict[str, dict] = {
    "claude": {
        "label": "Claude (Anthropic SDK)",
        "models": {
            "claude-opus-4-8": {
                "reasoning": ["low", "medium", "high", "max"],
                "default_effort": "high",
                "note": "Most capable. Adaptive thinking via output_config.effort.",
            },
            "claude-sonnet-4-6": {
                "reasoning": ["low", "medium", "high", "max"],
                "default_effort": "medium",
                "note": "Balanced speed/intelligence.",
            },
            "claude-haiku-4-5": {
                "reasoning": [],  # effort/max not supported on Haiku
                "default_effort": None,
                "note": "Fastest/cheapest. No reasoning-effort input.",
            },
        },
    },
    "gpt": {
        "label": "GPT (OpenAI SDK)",
        "models": {
            "gpt-5": {
                "reasoning": ["minimal", "low", "medium", "high"],
                "default_effort": "medium",
                "note": "Reasoning model. Depth via reasoning_effort.",
            },
            "gpt-5-mini": {
                "reasoning": ["minimal", "low", "medium", "high"],
                "default_effort": "medium",
                "note": "Smaller reasoning model.",
            },
            "gpt-4.1": {
                "reasoning": [],
                "default_effort": None,
                "note": "Non-reasoning. No reasoning-effort input.",
            },
            "gpt-4o": {
                "reasoning": [],
                "default_effort": None,
                "note": "Non-reasoning. No reasoning-effort input.",
            },
        },
    },
}


def provider_names() -> list[str]:
    return list(MODELS.keys())


def models_for(provider: str) -> dict[str, dict]:
    return MODELS[provider]["models"]


def model_spec(provider: str, model: str) -> dict:
    return MODELS[provider]["models"][model]


def supports_reasoning(provider: str, model: str) -> bool:
    return bool(model_spec(provider, model)["reasoning"])
