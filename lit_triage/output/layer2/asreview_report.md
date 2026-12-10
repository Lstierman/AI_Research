# ASReview ranking report — layer 2 (538 candidates)

## How it was done
- `asreview.__version__` = **3.1** (venv: `lit_triage/venv/bin/python`).
- Official CLI route tried first: `lit_triage/venv/bin/asreview simulate tmp/candidates_included.csv --n-prior-included 131 --prior-seed 42 --seed 42 --n-stop -1` — runs headless (no server), but prints only progress + loss/NDCG; the ranking is not exposed on stdout, and extracting it needs `-o` (SQLite project file) → avoided per "no SQLite writes".
- Final route: official Python API (`asreview.load_dataset`, `asreview.models`, `asreview.learner`), script `tmp/rank_asreview.py`. No SQLite writes, no server, no project file.

## Model / config
- ASReview default AI **ela_u5**: TF-IDF (ngram 1-2, sublinear_tf, min_df=1) + **SVM** (LinearSVC, squared_hinge, C=0.024, max_iter=5000) + **Balanced** balancer (ratio 9.242) + **max** querier.
- Trained on all 538 beam labels (131 relevant / 407 non-relevant); ordering via `Max().query(scores)`; cross-checked identical to `ActiveLearningCycle.rank()`.
- SVM exposes no `predict_proba`, so `score` = `decision_function` values (range 0.6509–0.8309), not probabilities.

## Result
- **538/538 records ranked** in `lit_triage/output/layer2/ranked.csv` (rank,id,arxiv_id,title,score); scores monotonic decreasing; ids/arxiv_ids/titles verified byte-identical to source.
- Top-15: 254, 239, 218, 117, 4, 8, 208, 68, 102, 43, 219, 5, 7, 24, 226 (see ranked.csv).
- In-sample AUC 0.9987; relevant mean score 0.7877 vs non-relevant 0.6857; **all 30 top-ranked records are known-relevant** (0 non-relevant in top-30).

## Caveats
- **In-sample ranking**: the model was trained on the same 538 records it scores, so AUC 0.9987 is inflated and scores largely reflect the beam labels themselves — not a held-out prediction.
- Labels come from the beam model, not human gold standard; the ranking inherits beam biases.
- `asreview lab` CLI is broken headless (fails at import: mkdir of `~/.asreview` denied under sandbox) — irrelevant since no server was needed.

## Trustworthiness for the human top-30 review
- Usable **as a confidence ordering**, but the top-30 are all already-labelled-relevant records, so the human pass is a confirmation, not a discovery: the real signal is where the 407 non-relevant records sit (they are mostly ranked low, consistent with beam). Recommend the human still spot-checks ~5 mid-ranked records (ranks 31–60) for beam false positives.
