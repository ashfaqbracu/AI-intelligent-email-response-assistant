"""
Non-interactive benchmark runner: evaluates Model A vs Model B on the 10
scenarios and writes the Final Report.

Default matchup is a fair flagship-vs-flagship comparison:
    Claude claude-opus-4-8 @ medium   vs   GPT gpt-5 @ medium

Both are their provider's top reasoning model, run at the same effort tier, so
the comparison reflects model quality rather than a tier mismatch.

Usage:
    python run_comparison.py
    python run_comparison.py claude claude-opus-4-8 medium gpt gpt-5 medium
"""

from __future__ import annotations

import os
import sys

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

import evaluate
import report

DEFAULT_A = ("claude", "claude-opus-4-8", "medium")
DEFAULT_B = ("gpt", "gpt-5", "medium")


def parse_args(argv: list[str]):
    if len(argv) == 7:
        a = (argv[1], argv[2], argv[3])
        b = (argv[4], argv[5], argv[6])
        return a, b
    return DEFAULT_A, DEFAULT_B


def main() -> None:
    a_cfg, b_cfg = parse_args(sys.argv)
    judge_provider = os.getenv("JUDGE_PROVIDER", "claude")
    judge_model = os.getenv("JUDGE_MODEL", "claude-opus-4-8")

    pa, ma, ea = a_cfg
    pb, mb, eb = b_cfg
    ea = None if str(ea).lower() in ("none", "") else ea
    eb = None if str(eb).lower() in ("none", "") else eb

    print("=" * 76)
    print(" BENCHMARK: Model A vs Model B")
    print(f"   A = {pa}:{ma}" + (f"@{ea}" if ea else ""))
    print(f"   B = {pb}:{mb}" + (f"@{eb}" if eb else ""))
    print(f"   Judge = {judge_provider}:{judge_model} (fixed)")
    print("=" * 76)

    res_a = evaluate.run_evaluation(pa, ma, ea, judge_provider, judge_model)
    res_b = evaluate.run_evaluation(pb, mb, eb, judge_provider, judge_model)

    comparison_text = evaluate.compare(res_a, res_b)
    print("\n" + comparison_text)

    print("\nBuilding Final Report...")
    report.build_final_report(res_a, res_b, comparison_text)
    print("\nDone.")


if __name__ == "__main__":
    main()
