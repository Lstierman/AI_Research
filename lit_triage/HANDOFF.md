# HANDOFF — Lit triage pipeline for orchestration agent

## What this is
Minimal, mature-method literature triage pipeline (OpenAlex API + forward citation
snowball + keyword prefilter + saturation stop), with **separate tracks for H1/H2/H3**.
Built 2026-12-09 on branch `lit-triage-pipeline`. Designed so a stronger orchestration
agent can run it unattended (e.g., overnight).

## Files
- `lit_triage/config.json` — per-hypothesis queries, seeds, include/exclude/DV keyword sets, budgets.
- `lit_triage/pipeline.py` — the runner (stdlib only, no deps).
- `lit_triage/cache/` — content-hash cache of every API response (reruns are free + deterministic).
- `lit_triage/state.json` — seen IDs, resolved seed IDs, per-track round stats + stop reasons.
- `lit_triage/output/<track>/round_N.csv` — candidates with pass/dv_hits/missing/abstract columns.
- `lit_triage/output/summary.md` — run summary.

## Commands
```bash
python3 lit_triage/pipeline.py               # all tracks, run until saturation/budget
python3 lit_triage/pipeline.py --rounds 1    # single pass
python3 lit_triage/pipeline.py --track H2_wrong_content
```

## Validation results (2026-12-09, one round each)
| Track | New candidates | Passed prefilter | Suspected dup vs 44-paper corpus |
|---|---|---|---|
| H1_correct_content | 321 | 89 | 0 |
| H2_wrong_content | 332 | 21 | 1 (likely false positive) |
| H3_detection | 253 | 14 | 0 |

- Saturation stop fired correctly (2 consecutive 0-pass rounds).
- Rerun: fully cached, zero new API calls, identical state → reproducible.
- New papers found outside the existing 44 (examples): "Guided Reflection in
  AI-Assisted Decision-Making" (2026), "Seeded-Error Testing: A Protocol for
  Assuring Human Oversight of AI" (2026), "Trust and reliance on AI — An
  experimental study on the extent and costs of overreliance" (2024, c=796),
  "Engaging with AI: How Interface Design Shapes Human-AI Collaboration" (2025).
- Precision spot-check (top-8 eyeballed): H2 ~87% relevant, H3 ~60%, H1 ~50%.
  Prefilter is recall-oriented by design; precision is the next layer's job.

## What the orchestration agent should do next (in order)
1. **LLM batch scoring** (the precision layer): feed title+abstract of the 124
   passed candidates to an LLM in batches; score 0–3 relevance per track's
   `question` field; keep ≥2. Do NOT fetch full text. Estimated: ~124 abstracts,
   a few batches, minutes.
2. **Human-review queue**: output the score≥2 list as a Markdown table with a
   one-line "why relevant" per paper, for the human to scan (~30 s/paper).
3. **Extend yield if needed**: add query variants to config.json (each new query
   costs API budget; cached queries are free). Current yield per track is
   limited by the fixed 3 queries × per_page=100 + one snowball per seed.
4. **Optional backward snowball**: seeds' `referenced_works` field is available
   (verified); forward-only is currently implemented because the corpus is from
   2026-11 and newer papers matter more.

## Critical budget warning (for unattended runs)
OpenAlex **without an API key shares a $0.10/day free tier per IP** — enough for
roughly 10–20 calls/day. The current run used ~13 calls. For overnight/unattended
operation the orchestration agent MUST either:
- obtain a free key (POST https://api.openalex.org/api-keys with the user's email;
  a confirmation link is emailed to the user — ask the user first), then pass it
  via the `mailto`/key mechanism, or
- throttle: max ~15 uncached calls per day, sleep between rounds, and rely on the
  cache for reruns.
Semantic Scholar API rate-limits hard (429 observed); use it only with retries.

## Known limitations
- Token-based dedup: ~1 false positive found; semantic dedup (embedding) is an upgrade path.
- H1 prefilter precision ~50% → LLM layer is mandatory, not optional.
- No full-text access: screening is abstract-level only (by design, for speed).