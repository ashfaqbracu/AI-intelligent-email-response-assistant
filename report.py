"""
Builds the Final Report deliverable from two evaluation results + the Section-3
comparison text.

Outputs (to ./outputs):
  FINAL_REPORT.md    — Markdown (import straight into Google Docs)
  FINAL_REPORT.html  — styled, print-ready (open + "Save as PDF")

Embeds, per the assessment's "Final Report" deliverable:
  - the Prompt Template used
  - the Definitions + Logic for the 3 Custom Metrics
  - the raw Evaluation Data (score tables; full CSV/JSON paths referenced)
  - the Comparative Analysis summary (Section 3)
"""

from __future__ import annotations

import html
import os
from datetime import datetime

from metrics import METRIC_DEFINITIONS, METRIC_KEYS
from prompt import SYSTEM_PROMPT, build_user_prompt
from scenarios import get_scenarios

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "outputs")
_PRETTY = {
    "fact_fidelity": "Fact Fidelity",
    "tone_accuracy": "Tone Accuracy",
    "send_readiness": "Send-Readiness",
}


def _sample_user_prompt() -> str:
    sc = get_scenarios()[0]
    return build_user_prompt(sc.intent, sc.facts, sc.tone)


# --------------------------------------------------------------------------- #
# Markdown
# --------------------------------------------------------------------------- #
def _scores_table_md(result: dict) -> str:
    head = "| ID | Intent | Tone | " + " | ".join(_PRETTY[k] for k in METRIC_KEYS) + " |"
    sep = "|" + "----|" * (3 + len(METRIC_KEYS))
    rows = [head, sep]
    for r in result["scenarios"]:
        cells = [r["id"], r["intent"], r["tone"]] + [f"{r[k]:.2f}" for k in METRIC_KEYS]
        rows.append("| " + " | ".join(str(c) for c in cells) + " |")
    avg = result["averages"]
    rows.append("| **AVG** |  |  | " +
                " | ".join(f"**{avg[k]:.3f}**" for k in METRIC_KEYS) + " |")
    return "\n".join(rows)


def _averages_table_md(a: dict, b: dict) -> str:
    rows = [
        f"| Metric | {a['label']} | {b['label']} | Winner |",
        "|---|---|---|---|",
    ]
    for k in METRIC_KEYS + ["overall"]:
        name = _PRETTY.get(k, k.title())
        va, vb = a["averages"][k], b["averages"][k]
        win = "A" if va >= vb else "B"
        bold = "**" if k == "overall" else ""
        rows.append(f"| {bold}{name}{bold} | {bold}{va:.3f}{bold} | "
                    f"{bold}{vb:.3f}{bold} | {win} |")
    return "\n".join(rows)


def _cross_judge_cells(cj: dict) -> tuple[list[str], list[list[str]]]:
    p_s, s_s = cj["primary_short"], cj["secondary_short"]
    header = ["Model", f"Fact {p_s}/{s_s}", f"Tone {p_s}/{s_s}",
              f"Send {p_s}/{s_s}", f"Overall {p_s}/{s_s}"]
    rows = []
    for m in cj["models"]:
        p, s = m["primary"], m["secondary"]
        rows.append([
            m["label"],
            f"{p['fact_fidelity']:.2f}/{s['fact_fidelity']:.2f}",
            f"{p['tone_accuracy']:.2f}/{s['tone_accuracy']:.2f}",
            f"{p['send_readiness']:.2f}/{s['send_readiness']:.2f}",
            f"{p['overall']:.3f}/{s['overall']:.3f}",
        ])
    return header, rows


def _cross_judge_md(cj: dict) -> str:
    header, rows = _cross_judge_cells(cj)
    out = [
        "### Judge robustness (cross-judge check)",
        "",
        f"The same 10 emails per model, re-scored by a second, different-family "
        f"judge (`{cj['secondary_label']}`) alongside the primary judge "
        f"(`{cj['primary_label']}`). Each cell is primary/secondary. If both "
        f"judges agree on the ranking, the result is not a judge-family artifact.",
        "",
        "| " + " | ".join(header) + " |",
        "|" + "---|" * len(header),
    ]
    for r in rows:
        out.append("| " + " | ".join(r) + " |")
    out += ["", f"**Agreement:** {cj['agreement']}"]
    return "\n".join(out)


def _emails_appendix_md(result: dict) -> str:
    out = [f"### Generated emails — {result['label']}", ""]
    for r in result["scenarios"]:
        out.append(f"**{r['id']} — {r['intent']} _( {r['tone']} )_**")
        out.append("")
        out.append("```")
        out.append(r["email"].strip())
        out.append("```")
        detail = " · ".join(f"{_PRETTY[k]}: {r[k]:.2f}" for k in METRIC_KEYS)
        out.append(f"_{detail}_")
        out.append("")
    return "\n".join(out)


def _build_markdown(a: dict, b: dict, comparison_text: str,
                    cross_judge: dict | None = None) -> str:
    md = []
    md.append("# Final Report — Email Generation Assistant")
    md.append("")
    md.append(f"_Generated {datetime.now().strftime('%Y-%m-%d %H:%M')}_")
    md.append("")
    md.append(f"- **Model A:** `{a['label']}`")
    md.append(f"- **Model B:** `{b['label']}`")
    md.append(f"- **Judge (fixed):** `{a['judge']['provider']}:{a['judge']['model']}`")
    md.append(f"- **Scenarios:** {len(a['scenarios'])} | **Metrics:** {len(METRIC_KEYS)} (all LLM-as-judge)")
    md.append("")

    md.append("## 1. Prompt Template")
    md.append("")
    md.append("Advanced technique: **Role-Playing + Chain-of-Thought (with a "
              "post-draft fact checklist) + Anti-Hallucination placeholder rule "
              "+ two contrasting Few-Shot examples.** The identical template is "
              "sent to both models, so score differences reflect the model.")
    md.append("")
    md.append("**System prompt**")
    md.append("")
    md.append("```text")
    md.append(SYSTEM_PROMPT)
    md.append("```")
    md.append("")
    md.append("**Per-request user prompt** (shown filled in for scenario S01; "
              "the two few-shot examples are part of every request)")
    md.append("")
    md.append("```text")
    md.append(_sample_user_prompt().strip())
    md.append("```")
    md.append("")

    md.append("## 2. The 3 Custom Metrics — Definitions & Logic")
    md.append("")
    for k in METRIC_KEYS:
        md.append(f"### {_PRETTY[k]}")
        md.append("")
        md.append(METRIC_DEFINITIONS[k])
        md.append("")

    md.append("## 3. Raw Evaluation Data")
    md.append("")
    md.append("Full machine-readable output is in `outputs/report_*.json` and "
              "`outputs/report_*.csv`. Score tables below; per-email text is in "
              "the appendix.")
    md.append("")
    md.append(f"### Model A — {a['label']}")
    md.append("")
    md.append(_scores_table_md(a))
    md.append("")
    md.append(f"### Model B — {b['label']}")
    md.append("")
    md.append(_scores_table_md(b))
    md.append("")

    md.append("## 4. Comparative Analysis (Section 3)")
    md.append("")
    md.append(_averages_table_md(a, b))
    md.append("")
    if cross_judge:
        md.append(_cross_judge_md(cross_judge))
        md.append("")
    md.append("```text")
    md.append(comparison_text)
    md.append("```")
    md.append("")

    md.append("## Appendix — Generated Emails")
    md.append("")
    md.append(_emails_appendix_md(a))
    md.append(_emails_appendix_md(b))

    return "\n".join(md)


# --------------------------------------------------------------------------- #
# HTML (print-ready)
# --------------------------------------------------------------------------- #
_CSS = """
body{font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;
max-width:900px;margin:2rem auto;padding:0 1.5rem;color:#1a1a1a;line-height:1.5}
h1{border-bottom:3px solid #333;padding-bottom:.3rem}
h2{border-bottom:1px solid #ccc;padding-bottom:.2rem;margin-top:2rem}
table{border-collapse:collapse;width:100%;margin:1rem 0;font-size:.9rem}
th,td{border:1px solid #ccc;padding:6px 10px;text-align:left}
th{background:#f4f4f4}
pre{background:#f7f7f7;border:1px solid #e0e0e0;border-radius:6px;padding:12px;
white-space:pre-wrap;font-size:.85rem;overflow-x:auto}
code{background:#f0f0f0;padding:1px 4px;border-radius:3px}
.meta{color:#555}
@media print{body{margin:0;max-width:100%}h2{page-break-after:avoid}}
"""


def _scores_table_html(result: dict) -> str:
    cols = "".join(f"<th>{_PRETTY[k]}</th>" for k in METRIC_KEYS)
    rows = [f"<tr><th>ID</th><th>Intent</th><th>Tone</th>{cols}</tr>"]
    for r in result["scenarios"]:
        cells = "".join(f"<td>{r[k]:.2f}</td>" for k in METRIC_KEYS)
        rows.append(
            f"<tr><td>{r['id']}</td><td>{html.escape(r['intent'])}</td>"
            f"<td>{html.escape(r['tone'])}</td>{cells}</tr>"
        )
    avg = result["averages"]
    avg_cells = "".join(f"<td><b>{avg[k]:.3f}</b></td>" for k in METRIC_KEYS)
    rows.append(f"<tr><td><b>AVG</b></td><td></td><td></td>{avg_cells}</tr>")
    return "<table>" + "".join(rows) + "</table>"


def _averages_table_html(a: dict, b: dict) -> str:
    rows = [f"<tr><th>Metric</th><th>{html.escape(a['label'])}</th>"
            f"<th>{html.escape(b['label'])}</th><th>Winner</th></tr>"]
    for k in METRIC_KEYS + ["overall"]:
        name = _PRETTY.get(k, k.title())
        va, vb = a["averages"][k], b["averages"][k]
        win = "A" if va >= vb else "B"
        rows.append(f"<tr><td>{name}</td><td>{va:.3f}</td><td>{vb:.3f}</td>"
                    f"<td>{win}</td></tr>")
    return "<table>" + "".join(rows) + "</table>"


def _cross_judge_html(cj: dict) -> str:
    header, rows = _cross_judge_cells(cj)
    out = ["<h3>Judge robustness (cross-judge check)</h3>",
           f"<p>The same 10 emails per model, re-scored by a second, "
           f"different-family judge (<code>{html.escape(cj['secondary_label'])}"
           f"</code>) alongside the primary judge "
           f"(<code>{html.escape(cj['primary_label'])}</code>). Each cell is "
           f"primary/secondary.</p>", "<table><tr>"]
    out.append("".join(f"<th>{html.escape(h)}</th>" for h in header) + "</tr>")
    for r in rows:
        out.append("<tr>" + "".join(f"<td>{html.escape(c)}</td>" for c in r) + "</tr>")
    out.append("</table>")
    out.append(f"<p><b>Agreement:</b> {html.escape(cj['agreement'])}</p>")
    return "".join(out)


def _build_html(a: dict, b: dict, comparison_text: str,
                cross_judge: dict | None = None) -> str:
    def esc(s: str) -> str:
        return html.escape(s)

    parts = [f"<!doctype html><html><head><meta charset='utf-8'>"
             f"<title>Final Report — Email Generation Assistant</title>"
             f"<style>{_CSS}</style></head><body>"]
    parts.append("<h1>Final Report — Email Generation Assistant</h1>")
    parts.append(f"<p class='meta'>Generated {datetime.now():%Y-%m-%d %H:%M} · "
                 f"Model A <code>{esc(a['label'])}</code> · "
                 f"Model B <code>{esc(b['label'])}</code> · "
                 f"Judge <code>{esc(a['judge']['provider'])}:"
                 f"{esc(a['judge']['model'])}</code></p>")

    parts.append("<h2>1. Prompt Template</h2>")
    parts.append("<p>Advanced technique: <b>Role-Playing + Chain-of-Thought "
                 "(with post-draft fact checklist) + Anti-Hallucination "
                 "placeholder rule + two contrasting Few-Shot examples.</b></p>")
    parts.append("<h3>System prompt</h3>")
    parts.append(f"<pre>{esc(SYSTEM_PROMPT)}</pre>")
    parts.append("<h3>Per-request user prompt (filled for S01)</h3>")
    parts.append(f"<pre>{esc(_sample_user_prompt().strip())}</pre>")

    parts.append("<h2>2. The 3 Custom Metrics — Definitions &amp; Logic</h2>")
    for k in METRIC_KEYS:
        parts.append(f"<h3>{_PRETTY[k]}</h3><p>{esc(METRIC_DEFINITIONS[k])}</p>")

    parts.append("<h2>3. Raw Evaluation Data</h2>")
    parts.append("<p>Full output in <code>outputs/report_*.json</code> and "
                 "<code>outputs/report_*.csv</code>.</p>")
    parts.append(f"<h3>Model A — {esc(a['label'])}</h3>")
    parts.append(_scores_table_html(a))
    parts.append(f"<h3>Model B — {esc(b['label'])}</h3>")
    parts.append(_scores_table_html(b))

    parts.append("<h2>4. Comparative Analysis (Section 3)</h2>")
    parts.append(_averages_table_html(a, b))
    if cross_judge:
        parts.append(_cross_judge_html(cross_judge))
    parts.append(f"<pre>{esc(comparison_text)}</pre>")

    parts.append("<h2>Appendix — Generated Emails</h2>")
    for result in (a, b):
        parts.append(f"<h3>{esc(result['label'])}</h3>")
        for r in result["scenarios"]:
            parts.append(f"<p><b>{r['id']} — {esc(r['intent'])}</b> "
                         f"<i>({esc(r['tone'])})</i></p>")
            parts.append(f"<pre>{esc(r['email'].strip())}</pre>")
            detail = " · ".join(f"{_PRETTY[k]}: {r[k]:.2f}" for k in METRIC_KEYS)
            parts.append(f"<p class='meta'>{detail}</p>")

    parts.append("</body></html>")
    return "".join(parts)


# --------------------------------------------------------------------------- #
# PDF (real .pdf via fpdf2; core fonts are Latin-1, so sanitize Unicode)
# --------------------------------------------------------------------------- #
_PUNCT = {
    "—": "-", "–": "-", "’": "'", "‘": "'",
    "“": '"', "”": '"', "•": "-", "·": "-",
    "…": "...", " ": " ", "→": "->",
}


def _ascii(s: str) -> str:
    for u, a in _PUNCT.items():
        s = s.replace(u, a)
    return s.encode("latin-1", "replace").decode("latin-1")


def build_pdf(a: dict, b: dict, comparison_text: str, path: str,
              cross_judge: dict | None = None) -> str:
    from fpdf import FPDF
    from fpdf.enums import XPos, YPos

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    epw = pdf.epw  # effective page width

    def _cell(h, t, **kw):
        # Always render full-width from the left margin so multi_cell(0, ...)
        # never inherits a right-shifted cursor (avoids "not enough space").
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(0, h, _ascii(t), new_x=XPos.LMARGIN, new_y=YPos.NEXT, **kw)

    def h1(t):
        pdf.set_font("Helvetica", "B", 16)
        _cell(8, t)
        pdf.ln(1)

    def h2(t):
        pdf.ln(2)
        pdf.set_font("Helvetica", "B", 13)
        _cell(7, t)
        pdf.ln(1)

    def h3(t):
        pdf.set_font("Helvetica", "B", 11)
        _cell(6, t)

    def para(t):
        pdf.set_font("Helvetica", "", 10)
        _cell(5, t)
        pdf.ln(1)

    def code(t):
        pdf.set_font("Courier", "", 7.5)
        pdf.set_fill_color(244, 244, 244)
        # wrapmode CHAR so any long unbreakable token can't overflow the cell
        _cell(3.6, t, border=1, fill=True, wrapmode="CHAR")
        pdf.ln(1)

    # Short, breakable headers (M1/M2/M3 map to the metrics defined in section 2)
    _SHORT = {"fact_fidelity": "M1 Fact", "tone_accuracy": "M2 Tone",
              "send_readiness": "M3 Send"}

    def score_table(result):
        widths = (10, 44, 16, 14, 14, 14)
        headers = ["ID", "Intent", "Tone"] + [_SHORT[k] for k in METRIC_KEYS]
        pdf.set_font("Helvetica", "", 8)
        with pdf.table(col_widths=widths, text_align="LEFT",
                       first_row_as_headings=True) as table:
            table.row(headers)
            for r in result["scenarios"]:
                table.row([r["id"], _ascii(r["intent"]), r["tone"]]
                          + [f"{r[k]:.2f}" for k in METRIC_KEYS])
            avg = result["averages"]
            table.row(["AVG", "", ""] + [f"{avg[k]:.3f}" for k in METRIC_KEYS])

    # --- content ---
    h1("Final Report - Email Generation Assistant")
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(80, 80, 80)
    _cell(5,
          f"Generated {datetime.now():%Y-%m-%d %H:%M}  |  "
          f"Model A: {a['label']}  |  Model B: {b['label']}  |  "
          f"Judge (fixed): {a['judge']['provider']}:{a['judge']['model']}")
    pdf.set_text_color(0, 0, 0)
    pdf.ln(2)

    h2("1. Prompt Template")
    para("Advanced technique: Role-Playing + Chain-of-Thought (with a post-draft "
         "fact checklist) + Anti-Hallucination placeholder rule + two contrasting "
         "Few-Shot examples. The identical template is sent to both models.")
    h3("System prompt")
    code(SYSTEM_PROMPT)
    h3("Per-request user prompt (filled for scenario S01)")
    code(_sample_user_prompt().strip())

    h2("2. The 3 Custom Metrics - Definitions & Logic")
    for k in METRIC_KEYS:
        h3(_PRETTY[k])
        para(METRIC_DEFINITIONS[k])

    h2("3. Raw Evaluation Data")
    para("Full machine-readable output is in outputs/report_*.json and "
         "outputs/report_*.csv. Score tables below; emails in the appendix.")
    h3(f"Model A - {a['label']}")
    score_table(a)
    pdf.ln(2)
    h3(f"Model B - {b['label']}")
    score_table(b)

    h2("4. Comparative Analysis (Section 3)")
    if cross_judge:
        h3("Judge robustness (cross-judge check)")
        para(f"Same 10 emails per model, re-scored by a second different-family "
             f"judge ({cross_judge['secondary_label']}) alongside the primary "
             f"({cross_judge['primary_label']}). Cells are primary/secondary.")
        header, rows = _cross_judge_cells(cross_judge)
        pdf.set_font("Helvetica", "", 8)
        with pdf.table(col_widths=(40, 22, 22, 22, 24), text_align="LEFT",
                       first_row_as_headings=True) as table:
            table.row(header)
            for r in rows:
                table.row([_ascii(c) for c in r])
        pdf.ln(1)
        para(f"Agreement: {cross_judge['agreement']}")
    code(comparison_text)

    h2("Appendix - Generated Emails")
    for result in (a, b):
        h3(result["label"])
        for r in result["scenarios"]:
            pdf.set_font("Helvetica", "B", 9)
            _cell(5, f"{r['id']} - {r['intent']} ({r['tone']})")
            code(r["email"].strip())
            pdf.set_font("Helvetica", "I", 8)
            pdf.set_text_color(90, 90, 90)
            _cell(4, " | ".join(f"{_PRETTY[k]}: {r[k]:.2f}" for k in METRIC_KEYS))
            pdf.set_text_color(0, 0, 0)
            pdf.ln(1)

    pdf.output(path)
    print(f"  -> wrote {os.path.relpath(path)}")
    return path


# --------------------------------------------------------------------------- #
def build_final_report(a: dict, b: dict, comparison_text: str,
                       cross_judge: dict | None = None) -> tuple[str, str]:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    md_path = os.path.join(OUTPUT_DIR, "FINAL_REPORT.md")
    html_path = os.path.join(OUTPUT_DIR, "FINAL_REPORT.html")

    with open(md_path, "w", encoding="utf-8") as f:
        f.write(_build_markdown(a, b, comparison_text, cross_judge) + "\n")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(_build_html(a, b, comparison_text, cross_judge))

    print(f"  -> wrote {os.path.relpath(md_path)}")
    print(f"  -> wrote {os.path.relpath(html_path)}")

    pdf_path = os.path.join(OUTPUT_DIR, "FINAL_REPORT.pdf")
    try:
        build_pdf(a, b, comparison_text, pdf_path, cross_judge)
    except Exception as exc:  # PDF is a bonus; never let it break MD/HTML
        print(f"  -> PDF skipped ({type(exc).__name__}: {exc}); "
              f"open FINAL_REPORT.html and 'Save as PDF' instead.")

    return md_path, html_path
