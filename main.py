"""
Email Generation Assistant — terminal entry point.

All input is taken in the terminal; all output is printed to the terminal
(reports are also saved under ./outputs).

Menu:
  1) Generate a single email   (enter intent / facts / tone yourself)
  2) Evaluate one model         (10 scenarios x 3 custom metrics -> report)
  3) Compare two models          (Model A vs Model B + analysis)
  q) Quit
"""

from __future__ import annotations

import os
import sys

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

import config
import evaluate
from prompt import SYSTEM_PROMPT, build_user_prompt
from providers import get_provider


# --------------------------------------------------------------------------- #
# Small input helpers
# --------------------------------------------------------------------------- #
def ask(prompt: str) -> str:
    return input(prompt).strip()


def choose(prompt: str, options: list[str]) -> str:
    print(prompt)
    for i, opt in enumerate(options, 1):
        print(f"  {i}) {opt}")
    while True:
        raw = ask("Choice: ")
        if raw.isdigit() and 1 <= int(raw) <= len(options):
            return options[int(raw) - 1]
        print("  Invalid choice, try again.")


def select_model() -> tuple[str, str, str | None]:
    """Interactively pick provider -> model -> reasoning effort."""
    provider = choose(
        "\nProvider:",
        [f"{p}  ({config.MODELS[p]['label']})" for p in config.provider_names()],
    ).split()[0]

    models = config.models_for(provider)
    model_labels = [f"{m}  — {spec['note']}" for m, spec in models.items()]
    chosen = choose("\nModel:", model_labels).split()[0]

    spec = config.model_spec(provider, chosen)
    effort: str | None = None
    if spec["reasoning"]:
        print(f"\nReasoning input available for {chosen}: {spec['reasoning']}")
        effort = choose(
            "Reasoning effort:",
            spec["reasoning"] + ["(none)"],
        )
        if effort == "(none)":
            effort = None
    else:
        print(f"\n{chosen} has no reasoning-effort input — skipping.")

    return provider, chosen, effort


def judge_config() -> tuple[str, str]:
    jp = os.getenv("JUDGE_PROVIDER", "claude")
    jm = os.getenv("JUDGE_MODEL", "claude-opus-4-8")
    return jp, jm


# --------------------------------------------------------------------------- #
# Menu actions
# --------------------------------------------------------------------------- #
def action_generate() -> None:
    print("\n--- Generate a single email ---")
    intent = ask("Intent (what is the email for?): ")
    print("Key facts — enter one per line, blank line to finish:")
    facts = []
    while True:
        line = input("  - ").strip()
        if not line:
            break
        facts.append(line)
    tone = ask("Tone (e.g. formal, casual, urgent, empathetic): ")

    provider, model, effort = select_model()
    print("\nGenerating...\n")

    gen = get_provider(provider, model)
    result = gen.complete(SYSTEM_PROMPT, build_user_prompt(intent, facts, tone),
                          effort=effort)

    print("=" * 72)
    print(result.text)
    print("=" * 72)
    tag = f"{provider}:{model}" + (f"@{effort}" if effort else "")
    print(f"[{tag}]  tokens: {result.usage}")


def action_evaluate() -> None:
    print("\n--- Evaluate one model on the 10 scenarios ---")
    provider, model, effort = select_model()
    jp, jm = judge_config()
    evaluate.run_evaluation(provider, model, effort, jp, jm)


def action_compare() -> None:
    print("\n--- Compare two models / strategies ---")
    print("\n[Model A]")
    pa, ma, ea = select_model()
    print("\n[Model B]")
    pb, mb, eb = select_model()
    jp, jm = judge_config()

    res_a = evaluate.run_evaluation(pa, ma, ea, jp, jm)
    res_b = evaluate.run_evaluation(pb, mb, eb, jp, jm)
    text = evaluate.compare(res_a, res_b)
    print("\n" + text)

    import report
    print("\nBuilding Final Report...")
    report.build_final_report(res_a, res_b, text)


def main() -> None:
    print("=" * 72)
    print(" Email Generation Assistant")
    print("=" * 72)
    actions = {
        "1": action_generate,
        "2": action_evaluate,
        "3": action_compare,
    }
    while True:
        print(
            "\nMenu:\n"
            "  1) Generate a single email\n"
            "  2) Evaluate one model (10 scenarios, 3 custom metrics)\n"
            "  3) Compare two models (A vs B + analysis)\n"
            "  q) Quit"
        )
        choice = ask("Select: ").lower()
        if choice in ("q", "quit", "exit"):
            print("Bye.")
            return
        action = actions.get(choice)
        if not action:
            print("  Unknown option.")
            continue
        try:
            action()
        except KeyboardInterrupt:
            print("\n  Cancelled.")
        except Exception as exc:  # keep the menu alive on API/key errors
            print(f"\n  ERROR: {type(exc).__name__}: {exc}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
