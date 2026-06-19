# Email Generation Assistant

A terminal app that generates professional emails from **Intent + Key Facts + Tone**
using an LLM, then **evaluates and compares** two models/strategies (Claude vs GPT)
with three custom **LLM-as-judge** metrics. All input is taken in the terminal;
all output is printed to the terminal and saved to `./outputs`.

---

## 1. Setup

```bash
pip install -r requirements.txt
cp .env.example .env        # then edit .env and add your key(s)
```

Keys (only the provider(s) you use):

- `ANTHROPIC_API_KEY` — Claude models
- `OPENAI_API_KEY` — GPT models

The metrics use an **LLM-as-judge**, held **fixed** across both compared models
so the yardstick never changes. Defaults to Claude (`claude-opus-4-8`); override
with `JUDGE_PROVIDER` / `JUDGE_MODEL` in `.env` (e.g. GPT if you only have an
OpenAI key).

## 2. Run

### Interactive (menu)

```bash
python main.py
```

1. **Generate a single email** — type intent, key facts (one per line), tone;
   pick provider → model → reasoning effort; the email prints to screen.
2. **Evaluate one model** — runs the 10 scenarios through the 3 metrics, writes
   a CSV + JSON report.
3. **Compare two models** — evaluates A and B on the same 10 scenarios, prints
   the comparative analysis, and builds the Final Report (MD + HTML + PDF).

### Non-interactive (scripted benchmark)

```bash
python run_comparison.py                                  # Claude opus-4-8 vs GPT-5, both @medium
python run_comparison.py claude claude-opus-4-8 high gpt gpt-5 high
python make_report.py                                     # rebuild report from existing JSON (no API calls)
python run_cross_judge.py                                 # re-score the same emails with a 2nd judge (GPT) for robustness
python run_cross_judge.py gpt gpt-4.1                     # choose the secondary judge
```

### Model + reasoning-input availability

| Provider | Model | Reasoning input |
|----------|-------|-----------------|
| Claude   | `claude-opus-4-8`   | effort: low / medium / high / max |
| Claude   | `claude-sonnet-4-6` | effort: low / medium / high / max |
| Claude   | `claude-haiku-4-5`  | none |
| GPT      | `gpt-5`             | reasoning_effort: minimal / low / medium / high |
| GPT      | `gpt-5-mini`        | reasoning_effort: minimal / low / medium / high |
| GPT      | `gpt-4.1`           | none |
| GPT      | `gpt-4o`            | none |

- **Claude** reasoning = adaptive thinking + `output_config.effort` (Anthropic SDK).
- **GPT** reasoning = `reasoning_effort` on the gpt-5 family (OpenAI SDK).
- Models with "none" expose no reasoning input — the UI skips that prompt.

You can therefore compare **across providers** (Claude vs GPT) *or* **across
strategies** (same model at low vs high effort) for Section 3.

---

## 3. The Prompt Template (advanced prompting)

Full text and rationale in [prompt.py](prompt.py). It layers **four** techniques,
each targeting a specific failure mode the metrics measure:

1. **Role-Playing** → drives Tone & Send-Readiness. The model is a senior
   communications chief-of-staff with a strict "one ready-to-send email, nothing
   else" output contract.
2. **Chain-of-Thought with a post-draft fact checklist** → drives Fact Fidelity.
   The model plans (audience → purpose → facts → tone) and then **re-reads its
   own draft against the fact list and revises** before finishing. Self
   verification is the single biggest lever on fact coverage.
3. **Anti-Hallucination + placeholder rule** → protects Fact Fidelity. Never
   invent names/dates/numbers/links; use a `[bracketed placeholder]` instead.
4. **Few-Shot (two contrasting examples)** → stabilizes format and anchors tone
   range (one formal, one warm/casual), so tone genuinely shifts per request.

The identical template is sent to both providers, so score differences reflect
the **model**, not the prompt.

---

## 4. The 3 Custom Metrics (all LLM-as-judge)

Each returns a score in `[0, 1]` (higher is better) and is judged by the same
fixed model. They are deliberately non-overlapping — content / style / usability.
Implemented in [metrics.py](metrics.py).

| # | Metric | Axis | Definition & logic |
|---|--------|------|--------------------|
| 1 | **Fact Fidelity** | content | Coverage **and** hallucination. `score = covered/total − min(0.5, 0.15 × fabricated)`. The judge counts how many required facts are present/correct and how many concrete facts were invented. The headline metric — dropping or fabricating a fact is the costliest failure. |
| 2 | **Tone Accuracy** | style | How well the voice matches the requested tone (greeting, formality, warmth, pacing). Judge rates 0–10, normalized to 0–1. Content correctness ignored. |
| 3 | **Send-Readiness** | usability | "Would a busy professional send this unedited?" Five 0–2 sub-criteria summed to 0–10: achieves_intent, call_to_action, structure, naturalness (no AI tells), polish. |

**Why these three:** they map to the three decisions that actually matter in
production — *Is it correct? Is it on-tone? Can I send it as-is?* — rather than
single-axis proxies like raw length.

### Test data

[scenarios.py](scenarios.py) holds the **10 unique scenarios** (Intent, Facts,
Tone) and a **Human Reference Email** for each (the ideal output).

### Report output (`./outputs`)

- `report_<model>_<ts>.json` / `.csv` — per-model raw data: metric definitions,
  all 10 scenarios × 3 metrics (with judge detail), and the averages.
- `comparison_<ts>.md` — the Section 3 analysis text.
- `FINAL_REPORT.md` / `.html` / `.pdf` — the consolidated Final Report.

---

## 5. Comparative Analysis (Section 3) & Final Report

`run_comparison.py` (or menu option 3) runs both models on the same 10 scenarios
and produces **FINAL_REPORT** in three formats, containing all required
deliverables:

- the **Prompt Template** used,
- the **Definitions & Logic** of the 3 custom metrics,
- the **raw Evaluation Data** (score tables inline; full CSV/JSON referenced),
- the **Comparative Analysis** summary answering: which model won, the biggest
  failure mode of the lower performer, and the production recommendation
  (weighting Fact Fidelity most heavily).

> `FINAL_REPORT.pdf` is generated directly. `FINAL_REPORT.html` is print-ready
> (open → "Save as PDF") and `FINAL_REPORT.md` imports cleanly into Google Docs.

---

## Project layout

```
config.py          model registry + reasoning-effort availability
prompt.py          advanced prompt template (role-play + CoT + anti-hallucination + few-shot)
providers/         claude_provider.py (Anthropic SDK), gpt_provider.py (OpenAI SDK)
scenarios.py       10 scenarios + human reference emails
metrics.py         3 LLM-as-judge metrics (fact fidelity / tone / send-readiness)
evaluate.py        runs scenarios, writes CSV/JSON, builds comparison
report.py          builds FINAL_REPORT.md / .html / .pdf
run_comparison.py  non-interactive A-vs-B benchmark + report
rejudge.py         re-score existing emails with a different judge (no regeneration)
run_cross_judge.py cross-judge robustness run (GPT re-judges the Claude-judged emails)
make_report.py     rebuild report from existing JSON (no API calls)
main.py            terminal menu (generate / evaluate / compare)
outputs/           generated reports (gitignored)
```

> **Setup note:** `.env` is gitignored — keep your real keys in `.env` here when
> running, and never commit/share that file. A prebuilt set of reports from a
> sample run is in the sibling `Deliverables/` folder.
