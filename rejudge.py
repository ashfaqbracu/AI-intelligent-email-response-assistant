"""
Re-score the emails from an existing evaluation report with a DIFFERENT judge,
without regenerating any email. This isolates the judge's effect: the same 10
emails are graded by a second judge, so any change in scores is the judge, not
model variance.

Used for the cross-judge robustness check (e.g. confirm a Claude-judged result
holds up under a GPT judge, removing same-family bias concerns).
"""

from __future__ import annotations

import json
import os
from datetime import datetime

import metrics
from evaluate import _safe, write_reports
from metrics import METRIC_DEFINITIONS, METRIC_KEYS
from scenarios import get_scenarios


def rejudge(
    report_path: str,
    judge_provider: str,
    judge_model: str,
    verbose: bool = True,
) -> dict:
    data = json.load(open(report_path, encoding="utf-8"))
    facts_by_id = {sc.id: sc.facts for sc in get_scenarios()}
    judge = metrics.build_judge(judge_provider, judge_model)

    gen_label = data["label"]
    judge_label = f"{judge_provider}:{judge_model}"
    if verbose:
        print(f"\nRe-judging {gen_label}  with judge {judge_label}")
        print("-" * 76)

    rows = []
    for r in data["scenarios"]:
        scores, details = metrics.evaluate_all(
            judge, r["email"], r["intent"], facts_by_id[r["id"]], r["tone"]
        )
        row = {"id": r["id"], "intent": r["intent"], "tone": r["tone"],
               "email": r["email"]}
        for k in METRIC_KEYS:
            row[k] = scores[k]
            row[k + "_detail"] = details[k]
        rows.append(row)
        if verbose:
            ms = " | ".join(f"{k.split('_')[0]} {scores[k]:.2f}" for k in METRIC_KEYS)
            print(f"  {r['id']} | {ms} | {r['intent'][:34]}")

    averages = {k: round(sum(r[k] for r in rows) / len(rows), 3) for k in METRIC_KEYS}
    averages["overall"] = round(
        sum(averages[k] for k in METRIC_KEYS) / len(METRIC_KEYS), 3
    )

    result = {
        "label": gen_label,
        "generation": data["generation"],
        "judge": {"provider": judge_provider, "model": judge_model},
        "metric_definitions": METRIC_DEFINITIONS,
        "scenarios": rows,
        "averages": averages,
        "reused_emails_from": os.path.basename(report_path),
        "generated_at": datetime.now().isoformat(timespec="seconds"),
    }

    if verbose:
        print("-" * 76)
        avg_str = " | ".join(f"{k.split('_')[0]} {averages[k]:.3f}" for k in METRIC_KEYS)
        print(f"  AVERAGES  {avg_str} | OVERALL {averages['overall']:.3f}")

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    base = f"report_{_safe(gen_label)}_judge-{_safe(judge_label)}_{stamp}"
    write_reports(result, base=base)
    return result
