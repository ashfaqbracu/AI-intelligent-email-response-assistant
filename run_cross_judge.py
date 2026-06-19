"""
Cross-judge robustness run.

Takes the two existing primary-judge reports (Model A and Model B, both scored by
the Claude judge), re-scores the SAME emails with a second, different-family
judge (GPT), and rebuilds the Final Report with a "judge robustness" section so
the result isn't an artifact of one judge family.

No emails are regenerated — only the judge changes.

Usage:
    python run_cross_judge.py                 # secondary judge = gpt:gpt-5
    python run_cross_judge.py gpt gpt-4.1     # choose the secondary judge
"""

from __future__ import annotations

import glob
import json
import os
import sys

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

import evaluate
import report
from rejudge import rejudge


def _latest(pattern: str) -> str:
    """Latest primary report matching pattern, excluding re-judged files."""
    matches = [m for m in sorted(glob.glob(os.path.join("outputs", pattern)))
               if "judge-" not in os.path.basename(m)]
    if not matches:
        sys.exit(f"No files match outputs/{pattern}. Run run_comparison.py first.")
    return matches[-1]


def main() -> None:
    sec_provider = sys.argv[1] if len(sys.argv) > 1 else "gpt"
    sec_model = sys.argv[2] if len(sys.argv) > 2 else "gpt-5"

    a_path = _latest("report_claude_*_at_*.json")   # Model A, Claude judge
    b_path = _latest("report_gpt_*_at_*.json")       # Model B, Claude judge

    a_cj = json.load(open(a_path, encoding="utf-8"))
    b_cj = json.load(open(b_path, encoding="utf-8"))
    primary_label = f"{a_cj['judge']['provider']}:{a_cj['judge']['model']}"
    secondary_label = f"{sec_provider}:{sec_model}"

    print("=" * 76)
    print(" CROSS-JUDGE ROBUSTNESS")
    print(f"   Primary judge  : {primary_label}")
    print(f"   Secondary judge: {secondary_label}")
    print(f"   Model A: {a_cj['label']}  ({os.path.basename(a_path)})")
    print(f"   Model B: {b_cj['label']}  ({os.path.basename(b_path)})")
    print("=" * 76)

    # Re-score the same emails with the secondary judge.
    a_gj = rejudge(a_path, sec_provider, sec_model)
    b_gj = rejudge(b_path, sec_provider, sec_model)

    # Secondary-judge comparison (for the raw-data folder).
    print("\nSecondary-judge comparison:")
    evaluate.compare(a_gj, b_gj)

    # Agreement on ranking between the two judges.
    win_primary = a_cj["label"] if a_cj["averages"]["overall"] >= b_cj["averages"]["overall"] else b_cj["label"]
    win_secondary = a_gj["label"] if a_gj["averages"]["overall"] >= b_gj["averages"]["overall"] else b_gj["label"]
    if win_primary == win_secondary:
        agreement = (f"Both judges rank {win_primary} first — the result holds "
                     f"across judge families (not a same-family artifact).")
    else:
        agreement = (f"Judges DISAGREE: primary favors {win_primary}, secondary "
                     f"favors {win_secondary}. Treat the margin as inconclusive.")

    cross_judge = {
        "primary_short": "C",
        "secondary_short": "G",
        "primary_label": primary_label,
        "secondary_label": secondary_label,
        "models": [
            {"label": a_cj["label"], "primary": a_cj["averages"], "secondary": a_gj["averages"]},
            {"label": b_cj["label"], "primary": b_cj["averages"], "secondary": b_gj["averages"]},
        ],
        "agreement": agreement,
    }

    # Primary comparison text + rebuild the Final Report with the robustness block.
    comparison_text = evaluate.compare(a_cj, b_cj)
    print("\n" + comparison_text)
    print(f"\nCross-judge agreement: {agreement}")

    print("\nBuilding Final Report (with judge-robustness section)...")
    report.build_final_report(a_cj, b_cj, comparison_text, cross_judge=cross_judge)
    print("\nDone.")


if __name__ == "__main__":
    main()
