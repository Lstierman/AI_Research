# Validator H1 — Delivery & Correct Content

**Purpose**: few-shot template for the LLM validator. English only. Each validator instance receives exactly one of three files (H1/H2/H3); this is the H1 slice.
**Field pattern per entry**: `Design · N · Verbatim key numbers · Direction (for/against/no-direction) · Limitation`

## Hypothesis under test

**H1 — When content is CORRECT, does delivery (text vs voice vs face) change decisions/trust?**
Pitch2 definition: voice and video are trusted more; trust rated right after each explanation, before answering. Outcome: decision accuracy on supported questions + trust/calibration ratings.

---

## Entry 1 — Fernández, Hancock & Jakesch 2026 (arXiv 2603.18868)

- **Design**: two preregistered online experiments; participants watch short videos of truthful/deceptive speakers under three mediation levels: none / light retouch (skin smoothing, virtual backgrounds) / strong (full animated avatar). Trust and judgment confidence rated per video; lie detection accuracy measured.
- **N**: 2,000 (Prolific, US, 18+).
- **Verbatim**: "perceived trust and confidence in judgments declined in AI-mediated videos, particularly in settings in which some participants used avatars while others did not. However, participants' actual judgment accuracy remained unchanged." Study 2 (mixed environment): control M = 0.499, retouch M = 0.477 (β = −0.02, p = .005), avatar M = 0.419 (β = −0.08, t = −10.51, p < .001). Study 1: control M = 0.51, retouch M = 0.504, avatar M = 0.485 (β = −0.03, p = .032).
- **Direction**: **against** — human-like delivery (avatar) LOWERS trust; trust and behavior come apart (accuracy unchanged).
- **Limitation**: trust in a video speaker, not reliance on an AI explanation; no error planting; no voice-vs-face contrast.

## Entry 2 — Steyvers et al. 2025 (arXiv 2401.13835, Nature Machine Intelligence)

- **Design**: users estimate correctness of LLM answers (GPT-3.5, PaLM2, GPT-4o) from explanations only; explanation length and uncertainty language manipulated; MMLU multiple-choice + TriviaQA short-answer.
- **N**: Experiments 1, 2a–2c, 3 (see paper).
- **Verbatim**: "users tend to overestimate the accuracy of LLM responses when provided with default explanations. Moreover, longer explanations increased user confidence, even when the extra length did not improve answer accuracy." Mean participant AUC 0.54–0.57 (≈ chance) for discriminating correct vs incorrect answers.
- **Direction**: **no direction** on delivery (no voice/face IV), but establishes confidence decouples from accuracy → trust/calibration must be measured separately from behavior.
- **Limitation**: text answers only; no planted errors; no modality.

## Gap note

No seed study manipulates voice/face delivery of a correct explanation. The only avatar manipulation points AGAINST "more human-like = more trusted". Schroeder & Epley 2015 (not in corpus) is the theoretical support for the opposite direction.

## Validator usage notes

1. Output per paper: `hypothesis (H1/none) · design · N · verbatim key numbers · direction (for/against/no-direction) · limitation`.
2. Direction convention (pitch3 table): for = supports; against = opposes; no-direction = no delivery IV or mixed mechanism.
3. Papers without a delivery-channel manipulation are `auxiliary` (measurement/theory support), never direct H1 evidence.
4. If a paper is not on arXiv or has no tex, note the source actually used (PDF vs tex).