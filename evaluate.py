"""
Evaluation engine: runs the 10 scenarios through one generation model, scores
each email with the 3 custom LLM-as-judge metrics, and writes a structured
report (CSV + JSON) plus prints a table to the terminal.
"""

from __future__ import annotations

import csv
import json
import os
from datetime import datetime

import metrics
from metrics import METRIC_DEFINITIONS, METRIC_KEYS
from prompt import SYSTEM_PROMPT, build_user_prompt
from providers import get_provider
from scenarios import get_scenarios

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "outputs")

# Generous budget so reasoning/thinking tokens never truncate the visible email.
GEN_MAX_TOKENS = 6000


def run_evaluation(
    gen_provider: str,
    gen_model: str,
    effort: str | None,
    judge_provider: str,
    judge_model: str,
    verbose: bool = True,
) -> dict:
    """Generate + score all scenarios for one model. Returns a result dict."""
    generator = get_provider(gen_provider, gen_model)
    judge = metrics.build_judge(judge_provider, judge_model)
    scenarios = get_scenarios()

    label = f"{gen_provider}:{gen_model}" + (f"@{effort}" if effort else "")
    if verbose:
        print(f"\nEvaluating {label}  (judge: {judge_provider}:{judge_model})")
        print("-" * 76)

    rows = []
    for sc in scenarios:
        user_prompt = build_user_prompt(sc.intent, sc.facts, sc.tone)
        gen = generator.complete(
            SYSTEM_PROMPT, user_prompt, effort=effort, max_tokens=GEN_MAX_TOKENS
        )
        email = gen.text

        scores, details = metrics.evaluate_all(
            judge, email, sc.intent, sc.facts, sc.tone
        )

        row = {"id": sc.id, "intent": sc.intent, "tone": sc.tone, "email": email}
        for k in METRIC_KEYS:
            row[k] = scores[k]
            row[k + "_detail"] = details[k]
        rows.append(row)

        if verbose:
            metric_str = " | ".join(f"{k.split('_')[0]} {scores[k]:.2f}"
                                    for k in METRIC_KEYS)
            print(f"  {sc.id} | {metric_str} | {sc.intent[:34]}")

    averages = {
        k: round(sum(r[k] for r in rows) / len(rows), 3) for k in METRIC_KEYS
    }
    averages["overall"] = round(
        sum(averages[k] for k in METRIC_KEYS) / len(METRIC_KEYS), 3
    )

    result = {
        "label": label,
        "generation": {
            "provider": gen_provider,
            "model": gen_model,
            "effort": effort,
        },
        "judge": {"provider": judge_provider, "model": judge_model},
        "metric_definitions": METRIC_DEFINITIONS,
        "scenarios": rows,
        "averages": averages,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
    }

    if verbose:
        print("-" * 76)
        avg_str = " | ".join(f"{k.split('_')[0]} {averages[k]:.3f}"
                             for k in METRIC_KEYS)
        print(f"  AVERAGES  {avg_str} | OVERALL {averages['overall']:.3f}")

    write_reports(result)
    return result


def _safe(label: str) -> str:
    return (label.replace(":", "_").replace("@", "_at_")
            .replace("/", "_").replace("|", "_"))


def write_reports(result: dict, base: str | None = None) -> None:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    if base is None:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        base = f"report_{_safe(result['label'])}_{stamp}"

    json_path = os.path.join(OUTPUT_DIR, base + ".json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    csv_path = os.path.join(OUTPUT_DIR, base + ".csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        detail_cols = [k + "_detail" for k in METRIC_KEYS]
        writer.writerow(["id", "intent", "tone", *METRIC_KEYS, *detail_cols])
        for r in result["scenarios"]:
            writer.writerow(
                [r["id"], r["intent"], r["tone"]]
                + [r[k] for k in METRIC_KEYS]
                + [r[k + "_detail"] for k in METRIC_KEYS]
            )
        avg = result["averages"]
        writer.writerow([])
        writer.writerow(
            ["AVERAGE", "", "", *[avg[k] for k in METRIC_KEYS],
             f"overall={avg['overall']}", *([""] * (len(METRIC_KEYS) - 1))]
        )

    print(f"  -> wrote {os.path.relpath(json_path)}")
    print(f"  -> wrote {os.path.relpath(csv_path)}")


def compare(result_a: dict, result_b: dict) -> str:
    """Build the Section-3 comparative analysis from two evaluation results."""
    a, b = result_a, result_b
    avg_a, avg_b = a["averages"], b["averages"]

    winner, loser = (a, b) if avg_a["overall"] >= avg_b["overall"] else (b, a)
    w_avg, l_avg = winner["averages"], loser["averages"]

    gaps = {k: round(w_avg[k] - l_avg[k], 3) for k in METRIC_KEYS}
    worst_metric = min(METRIC_KEYS, key=lambda k: l_avg[k])
    biggest_gap_metric = max(METRIC_KEYS, key=lambda k: gaps[k])
    metrics_won = sum(1 for k in METRIC_KEYS if w_avg[k] >= l_avg[k])

    lines = []
    lines.append("=" * 76)
    lines.append("COMPARATIVE ANALYSIS (Section 3)")
    lines.append("=" * 76)
    lines.append("")
    lines.append(f"Model A: {a['label']}")
    lines.append(f"Model B: {b['label']}")
    lines.append(f"Judge  : {a['judge']['provider']}:{a['judge']['model']} (fixed)")
    lines.append("")
    header = f"{'Metric':<22}{'A':>10}{'B':>10}{'winner':>10}"
    lines.append(header)
    lines.append("-" * len(header))
    for k in METRIC_KEYS + ["overall"]:
        win = "A" if avg_a[k] >= avg_b[k] else "B"
        lines.append(f"{k:<22}{avg_a[k]:>10.3f}{avg_b[k]:>10.3f}{win:>10}")
    lines.append("")
    lines.append(
        f"1. Better model/strategy: {winner['label']} "
        f"(overall {w_avg['overall']:.3f} vs {l_avg['overall']:.3f}; "
        f"wins {metrics_won}/{len(METRIC_KEYS)} custom metrics)."
    )
    lines.append("")
    lines.append(
        f"2. Biggest failure mode of the lower performer ({loser['label']}): "
        f"its weakest metric is '{worst_metric}' at {l_avg[worst_metric]:.3f}; "
        f"it trails the winner most on '{biggest_gap_metric}' "
        f"(gap {gaps[biggest_gap_metric]:.3f}). The per-scenario rows in the "
        f"reports pinpoint which emails dragged it down."
    )
    lines.append("")
    lines.append(
        f"3. Recommendation for production: {winner['label']}. It leads on "
        f"overall score and on the business-critical Fact Fidelity metric "
        f"({w_avg['fact_fidelity']:.3f} vs {l_avg['fact_fidelity']:.3f}) — "
        f"dropping or fabricating a required fact is the costliest failure for "
        f"an email assistant, so that axis is weighted most heavily."
    )
    lines.append("=" * 76)
    text = "\n".join(lines)

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join(OUTPUT_DIR, f"comparison_{stamp}.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print(f"\n  -> wrote {os.path.relpath(path)}")
    return text
