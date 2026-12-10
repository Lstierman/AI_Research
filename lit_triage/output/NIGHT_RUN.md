# Night run 2026-12-10 — what the orchestrator did while you slept

Everything below ran on the **free** beam endpoint (`lit_triage/.env`, `beam-contributor`, `cost=0`).
No gate was marked passed. No inclusion decision was taken. The DB is the only source of truth.

## Where to look first (3 files, ~10 min)

1. **`lit_triage/output/gate1/gate1_review.md`** — gate 1 (query templates). Per-template precision from the
   same labels plus four *measured* replacement candidates. Short version: `h3` is 6 % precise over 7 051 hits
   and must be replaced; `h2_v2_broad_autobias` widens H2 from 77 to 572 papers at 55 % precision.
2. **`lit_triage/output/layer2/gate2_review.md`** — gate 2 (screening). Three papers have the exact design
   (delivery IV *and* planted error); 21 have a delivery IV; 23 have planted errors only; plus the ASReview top 50.
3. **`lit_triage/output/extract/v5_preview.md`** — V5 (extraction quality). Beam recovers N exactly on all four
   documented seeds; your field-by-field check of 3-5 papers is still the acceptance condition.

## What ran, in numbers

| step | result |
|---|---|
| free-beam concurrency probe | c8/c16/c24/c32 all clean, 200 requests, 0x429, ~0.9 s median → default raised to c16 (V4 registry updated) |
| layer-1 relevance filter | 538/538 labelled, 61 requests, 3 m 14 s, 0x429, 20 unparsable batches retried to 0 unknown |
| layer-1 outcome | 138 relevant (for 17 / against 3 / no-direction 111 / auxiliary 407), `papers.direction` + `layer_reached=1` written |
| layer-2 deep screen | 131 survivors, one request each, 71 s, 0x429 — inclusion score + study type + delivery IV + planted error + N + hypotheses |
| layer-2 ASReview | ASReview 3.1 headless, TF-IDF+SVM trained on the 131 beam labels, 538 rows ranked → `layer2/ranked.csv` |
| layer-3 prefetch | 40/40 arXiv PDFs (156 MB) in `lit_triage/output/pdf/`, validated, `source_file`/`source_type` recorded, status untouched |
| layer-4 seeds | 6 PPT seeds registered (`added_by='ppt_seed'`, layer 4) + 18 `h_verdicts`; beam 33/33 fields non-empty |
| gate-1 template probes | 4 candidate templates measured (see gate1 review) — the query file itself was **not** edited |

DB now: 544 papers (538 arXiv + 6 seeds), by_layer `{1:498, 3:40, 4:6}`, `checkpoints` has `gate1_template=open`,
`gate2_top_review=open`, `decisions` has rounds 2-4, `retries` empty.

## What needs you (in order)

1. **Gate 1** — say keep/replace per template. If you agree, I will edit `lit_triage/arxiv_queries.json`, re-run
   discovery for the new h2/h3 templates, dedup, and re-filter. Nothing in that file was changed overnight.
2. **Gate 2** — include / exclude / maybe per id from `gate2_review.md`. Included ids get `status='active'` and
   go to layer 4 extraction; excluded ids keep `pending` (or `no_arxiv` if you say so).
3. **V5 / V9 spot checks** — 3-5 papers field by field (V5), 20 papers relevant/not (V9). These are the two
   gates that let layer 4 and the filter scale without me guessing.

## Reproduce any of it

```bash
python3 pipeline_tools/snapshot.py --pretty                       # current state
lit_triage/venv/bin/python lit_triage/tools/relevance_filter.py --all --batch 10 --concurrency 16
lit_triage/venv/bin/python lit_triage/tools/deep_screen.py --top 200 --concurrency 16
python3 lit_triage/tools/fetch_pdf.py --from-review lit_triage/output/layer2/top_review_30.md
```

## Known limitations / honest caveats

- The ASReview ranking is **in-sample** (trained on the labels it then orders), so it is a device for ordering the
  human review, not independent evidence. Spot-check ranks 31-60 for beam false positives.
- `planted_error=yes` in the deep screen comes from abstracts only; a paper may have a planted error that the
  abstract does not mention. Layer 4 verified 6 seeds, nothing else.
- The h2 template's arXiv universe is genuinely small (77); that is a recall risk for H2 and the reason for the
  proposed broader replacement.
- Subagent hub routes were quota-broken overnight (`opencode-go` 429, `opencode-go-free` rejects every reasoning
  effort), so worker brains ran on free local `llamafile/bonsai-2.5-27b-fast`; the Lead wrote the deterministic
  pipeline tooling directly after two workers stalled.
