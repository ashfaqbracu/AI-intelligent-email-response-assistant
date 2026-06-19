"""
Three custom, LLM-as-judge evaluation metrics, purpose-built for an email
generation assistant. Each one maps to a distinct production decision and the
three together are deliberately NON-overlapping:

  M1  Fact Fidelity   -> is the content CORRECT?        (content axis)
  M2  Tone Accuracy   -> is it in the right VOICE?       (style axis)
  M3  Send-Readiness  -> can I SEND it unedited?         (usability axis)

Why these three (and not, say, "clarity" or "length"):
  - For an email assistant the costliest failure is a factual one — omitting the
    meeting time or inventing a wrong price creates real-world mistakes. So M1
    measures both coverage of required facts AND hallucination of new ones.
  - The same facts in the wrong register damage relationships (casual when a
    formal apology was needed). M2 isolates tone from content.
  - Everything else that decides whether the draft is actually usable — does it
    achieve the intent, is the call-to-action clear, is it well structured,
    natural (no robotic AI tells), and polished — rolls up into M3, the single
    "would a busy professional send this as-is?" question.

All three are scored by ONE fixed judge model so the yardstick never changes
between the two models being compared. Every metric returns (score in [0,1],
detail string).
"""

from __future__ import annotations

import json
import re

from providers import get_provider
from providers.base import Provider

METRIC_KEYS = ["fact_fidelity", "tone_accuracy", "send_readiness"]

# Definitions + scoring logic, embedded verbatim into the evaluation report.
METRIC_DEFINITIONS: dict[str, str] = {
    "fact_fidelity": (
        "Fact Fidelity (LLM-as-judge). Measures content correctness on two "
        "fronts: (a) coverage — of the facts that MUST appear, how many are "
        "present and correctly conveyed; and (b) hallucination — how many "
        "concrete facts (names, dates, numbers, claims) were invented that were "
        "never provided. Logic: score = coverage - penalty, where "
        "coverage = covered/total and penalty = min(0.5, 0.15 x fabricated). "
        "Dropping or fabricating a fact is the costliest failure for this task, "
        "so this is the headline metric."
    ),
    "tone_accuracy": (
        "Tone Accuracy (LLM-as-judge). Isolates style from content: how well "
        "does the email's voice match the explicitly requested tone (formal, "
        "casual, urgent, empathetic, etc.)? The judge weighs greeting, formality, "
        "warmth, word choice, and pacing and rates 0-10; we normalize to 0-1. "
        "Content correctness is explicitly ignored here."
    ),
    "send_readiness": (
        "Send-Readiness (LLM-as-judge). The production question: would a busy "
        "professional send this unedited? Scored as five 0-2 sub-criteria summed "
        "to 0-10 (normalized to 0-1): achieves_intent, call_to_action (clear, "
        "actionable next step), structure (greeting / coherent body / sign-off), "
        "naturalness (human, free of AI cliches and filler), and polish "
        "(grammar, formatting, no dangling artifacts). Captures overall "
        "usability that the single-axis metrics miss."
    ),
}


# --------------------------------------------------------------------------- #
# Judge plumbing
# --------------------------------------------------------------------------- #
def build_judge(provider: str, model: str) -> Provider:
    return get_provider(provider, model)


def _extract_json(text: str) -> dict:
    """Pull the first JSON object out of a model response, tolerating fences."""
    text = (text or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\n?", "", text)
        text = re.sub(r"\n?```$", "", text).strip()
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError(f"No JSON object in judge output: {text[:200]!r}")
    return json.loads(match.group(0))


def _num(value, default=0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float(default)


# --------------------------------------------------------------------------- #
# M1 — Fact Fidelity
# --------------------------------------------------------------------------- #
def fact_fidelity(judge: Provider, email: str, facts: list[str]) -> tuple[float, str]:
    facts = [f.strip() for f in facts if f.strip()]
    if not facts:
        return 1.0, "no facts required"

    numbered = "\n".join(f"{i + 1}. {f}" for i, f in enumerate(facts))
    user = (
        "Grade an email for factual fidelity against a list of required facts.\n\n"
        "Do TWO things:\n"
        "1. Coverage: for each required fact, is it present and correctly "
        "conveyed in the email? Paraphrasing is fine; the meaning must be there.\n"
        "2. Hallucination: count CONCRETE facts the email states (specific "
        "names, dates, numbers, prices, links, commitments) that were NOT in the "
        "required list and were not implied by the request. A bracketed "
        "placeholder like [Your Name] or [link] is NOT a hallucination.\n\n"
        f"REQUIRED FACTS:\n{numbered}\n\n"
        f'EMAIL:\n"""\n{email}\n"""\n\n'
        'Respond with ONLY JSON: {"covered": <int>, "total": <int>, '
        '"fabricated": <int>, "missing": [<numbers not covered>], '
        '"notes": "<one short sentence>"}'
    )
    out = judge.complete(
        system="You are a meticulous, literal grader. Output only JSON.",
        user=user,
        max_tokens=2000,
    )
    data = _extract_json(out.text)

    total = int(_num(data.get("total"), len(facts))) or len(facts)
    covered = max(0, min(int(_num(data.get("covered"))), total))
    fabricated = max(0, int(_num(data.get("fabricated"))))

    coverage = covered / total
    penalty = min(0.5, 0.15 * fabricated)
    score = max(0.0, coverage - penalty)

    missing = data.get("missing") or []
    detail = f"{covered}/{total} facts, {fabricated} fabricated"
    if missing:
        detail += f", missing #{missing}"
    return score, detail


# --------------------------------------------------------------------------- #
# M2 — Tone Accuracy
# --------------------------------------------------------------------------- #
def tone_accuracy(judge: Provider, email: str, tone: str) -> tuple[float, str]:
    user = (
        f'Rate how well the email below matches the requested tone: "{tone}".\n'
        "Judge ONLY the tone — greeting, formality, warmth, word choice, pacing, "
        "and sign-off. Ignore whether the facts are correct.\n\n"
        f'EMAIL:\n"""\n{email}\n"""\n\n'
        'Respond with ONLY JSON: {"score": <int 0-10>, '
        '"reason": "<one short sentence>"}'
    )
    out = judge.complete(
        system="You are an expert editor judging tone. Output only JSON.",
        user=user,
        max_tokens=2000,
    )
    data = _extract_json(out.text)
    raw = max(0.0, min(_num(data.get("score")), 10.0))
    return raw / 10.0, f"{raw:.0f}/10 — {str(data.get('reason', '')).strip()}"


# --------------------------------------------------------------------------- #
# M3 — Send-Readiness
# --------------------------------------------------------------------------- #
_SR_CRITERIA = ["achieves_intent", "call_to_action", "structure",
                "naturalness", "polish"]


def send_readiness(
    judge: Provider, email: str, intent: str, tone: str
) -> tuple[float, str]:
    user = (
        "You are deciding whether a busy professional could send this email "
        "AS-IS, without editing. Score five sub-criteria from 0 to 2 each "
        "(0=poor, 1=acceptable, 2=excellent):\n"
        "- achieves_intent: does it accomplish the stated purpose?\n"
        "- call_to_action: is the ask / next step clear and actionable?\n"
        "- structure: appropriate greeting, coherent body, suitable sign-off?\n"
        "- naturalness: reads like a thoughtful human, free of AI cliches/filler?\n"
        "- polish: grammar, spelling, formatting; no dangling artifacts?\n\n"
        f"The email's stated intent: {intent}\n"
        f"The requested tone: {tone}\n\n"
        f'EMAIL:\n"""\n{email}\n"""\n\n'
        'Respond with ONLY JSON: {"achieves_intent": <0-2>, '
        '"call_to_action": <0-2>, "structure": <0-2>, "naturalness": <0-2>, '
        '"polish": <0-2>, "reason": "<one short sentence>"}'
    )
    out = judge.complete(
        system="You are a demanding executive editor. Output only JSON.",
        user=user,
        max_tokens=2000,
    )
    data = _extract_json(out.text)
    subs = {c: max(0.0, min(_num(data.get(c)), 2.0)) for c in _SR_CRITERIA}
    total = sum(subs.values())  # 0..10
    score = total / 10.0
    detail = (
        f"{total:.0f}/10 ["
        + " ".join(f"{c.split('_')[0]}={subs[c]:.0f}" for c in _SR_CRITERIA)
        + f"] — {str(data.get('reason', '')).strip()}"
    )
    return score, detail


# --------------------------------------------------------------------------- #
# Orchestration
# --------------------------------------------------------------------------- #
def evaluate_all(
    judge: Provider, email: str, intent: str, facts: list[str], tone: str
) -> tuple[dict[str, float], dict[str, str]]:
    """Score one email on all three metrics. Returns (scores, details)."""
    ff_s, ff_d = fact_fidelity(judge, email, facts)
    ta_s, ta_d = tone_accuracy(judge, email, tone)
    sr_s, sr_d = send_readiness(judge, email, intent, tone)
    scores = {
        "fact_fidelity": round(ff_s, 3),
        "tone_accuracy": round(ta_s, 3),
        "send_readiness": round(sr_s, 3),
    }
    details = {
        "fact_fidelity": ff_d,
        "tone_accuracy": ta_d,
        "send_readiness": sr_d,
    }
    return scores, details
