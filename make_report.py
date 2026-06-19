"""
Rebuild the Final Report (MD + HTML + PDF) from the most recent evaluation JSON
files in ./outputs — WITHOUT calling any API. Use this to regenerate the report
after editing report.py, or to add formats, without re-running the benchmark.

Usage:
    python make_report.py                       # uses latest claude + gpt reports
    python make_report.py A.json B.json         # explicit files (A vs B)
"""

from __future__ import annotations

import glob
import json
import os
import sys

import evaluate
import report


def _latest(pattern: str) -> str | None:
    matches = sorted(glob.glob(os.path.join("outputs", pattern)))
    return matches[-1] if matches else None


def main() -> None:
    if len(sys.argv) == 3:
        a_path, b_path = sys.argv[1], sys.argv[2]
    else:
        a_path = _latest("report_claude_*.json")
        b_path = _latest("report_gpt_*.json")

    if not a_path or not b_path:
        sys.exit("Could not find two report_*.json files in ./outputs. "
                 "Run run_comparison.py first, or pass two files explicitly.")

    a = json.load(open(a_path, encoding="utf-8"))
    b = json.load(open(b_path, encoding="utf-8"))
    print(f"Model A: {os.path.basename(a_path)}")
    print(f"Model B: {os.path.basename(b_path)}")

    comparison_text = evaluate.compare(a, b)  # averages-only, no API calls
    report.build_final_report(a, b, comparison_text)
    print("Done.")


if __name__ == "__main__":
    main()
