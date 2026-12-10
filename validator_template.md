# Validator Template — Seed Evidence by Hypothesis

**Purpose**: few-shot template for the LLM validator (beam / ReviewAid extraction pipeline). For each candidate paper, extract evidence under the hypothesis it speaks to, using the field pattern shown below. English only (source language of all papers).
**Field pattern per entry**: `Design · N · Verbatim key numbers · Direction (for/against/no-direction) · Limitation`
**Companion**: `seed_evidence_detail.md` (human-readable, bilingual, with glossary). This file is the machine-facing sample.

---

## H1 — When content is CORRECT, does delivery (voice/face) change decisions/trust?

Pitch2 definition: voice and video are trusted more; rated right after each explanation, before answering.

### Entry 1 — Fernández, Hancock & Jakesch 2026 (arXiv 2603.18868)
- **Design**: two preregistered online experiments; participants watch short videos of truthful/deceptive speakers under three mediation levels: none / light retouch (skin smoothing, backgrounds) / strong (full animated avatar).
- **N**: 2,000 (Prolific, US, 18+).
- **Verbatim**: "perceived trust and confidence in judgments declined in AI-mediated videos, particularly in settings in which some participants used avatars while others did not. However, participants' actual judgment accuracy remained unchanged" — Study 2 mixed environment: control M = 0.499, retouch M = 0.477 (β = −0.02, p = .005), avatar M = 0.419 (β = −0.08, t = −10.51, p < .001).
- **Direction**: **against** the expectation that human-like delivery raises trust (avatar LOWERS trust); trust and behavior come apart (accuracy unchanged).
- **Limitation**: measures trust in a video speaker, not reliance on an AI explanation; no error planting.

### Entry 2 — Steyvers et al. 2025 (arXiv 2401.13835, Nature Machine Intelligence)
- **Design**: users estimate correctness of LLM answers (GPT-3.5, PaLM2, GPT-4o) from explanations only; explanation length and uncertainty language manipulated; MMLU multiple-choice + TriviaQA short-answer.
- **N**: multiple experiments (Exps 1, 2a–2c, 3).
- **Verbatim**: "users tend to overestimate the accuracy of LLM responses when provided with default explanations. Moreover, longer explanations increased user confidence, even when the extra length did not improve answer accuracy" — mean participant AUC 0.54–0.57 (≈ chance) for discriminating correct vs incorrect.
- **Direction**: **no direction on delivery** (no voice/face IV), but establishes that confidence decouples from accuracy → justifies measuring trust/calibration separately from behavior.
- **Limitation**: trust in text answers only; no planted errors, no modality.

**H1 gap**: no seed study manipulates voice/face delivery of a correct explanation; the only avatar manipulation points against "more human-like = more trusted". Schroeder & Epley 2015 (not in corpus) is the theoretical support for the opposite direction.

---

## H2 — When content is WRONG, does voice/face increase error adoption? (primary outcome)

Pitch2 definition: flaw adoption — on the affected question, did the participant give exactly the wrong answer the flaw leads to?

### Entry 1 — Shaw & Nave 2026 (not on arXiv; repo PDF)
- **Design**: three preregistered experiments, adapted Cognitive Reflection Test in a text chat; AI accuracy randomized via hidden seed prompts; participant chooses whether to consult AI and whether to follow/override.
- **N**: 1,372 participants; 9,593 trials.
- **Verbatim**: "followed AI's advice on 92.7% of AI-Accurate trials ... and 79.8% of AI-Faulty trials (SE = 1.9%, 95% CI [75.9, 83.4]), overriding it 20.2% of the time"; "access to AI increased confidence by 11.7 percentage points ... even following errors"; trust→follow OR = 3.47 (95% CI [1.79, 6.73]).
- **Direction**: baseline for flaw adoption in **text only** (~4 of 5 faulty recommendations followed).
- **Limitation**: no delivery-channel manipulation; cannot extrapolate to voice/face.

### Entry 2 — Puppart & Aru 2025 (arXiv 2503.10556, PDF only)
- **Design**: randomized experiment; 8 math puzzles with ChatGPT advice wrong in half the trials; intervention group reads an AI-literacy text.
- **N**: 36 high-school students.
- **Verbatim**: "incorrect recommendations adopted in 52.1% of the trials" (SD = 28.90); "Most participants accepted at least one incorrect recommendation (94.4%)"; intervention effect "not statistically significant, t(28.78) = −0.73, p = .471, d = −0.25"; under-reliance increased (d = 0.78).
- **Direction**: second text-only adoption baseline; also shows a brief text intervention does not reduce flawed adoption.
- **Limitation**: small N (large effects only); text only.

### Entry 3 — Liu et al. 2026 (arXiv 2602.11567)
- **Design**: three real-world browser tasks with an LLM pre-injected with plausible misinformation; overreliance assessed by whether participants detected and corrected the errors; interaction logs (mouse/keyboard) analyzed.
- **N**: 77 participants.
- **Verbatim**: high-overreliance users "show frequent copy-paste, skipping initial comprehension, repeated LLM references, coarse locating, and accepting misinformation despite hesitation"; low-overreliance users "show careful task comprehension and fine-grained navigation"; high = "Repeated copy-paste, no text editing. Adopt LLM's responses directly."
- **Direction**: demonstrates the planted-error → behavioral-adoption paradigm (same structure as our design), **text only**.
- **Limitation**: observational behavior clustering, not causal; no delivery comparison.

**H2 gap**: none of the six seeds compares delivery channels. All adoption baselines are text. The cross-modal comparison is exactly what the main experiment adds.

---

## H3 — Afterward, do voice/face users report fewer mistakes noticed (less scrutiny)?

Pitch2 definition: "followed but checked" vs "followed without questioning" vs "worked it out themselves"; plus error-detection question at the end.

### Entry 1 — Buçinca, Malaya & Gajos 2021 (arXiv 2102.09692, CSCW)
- **Design**: AI-assisted nutrition task (simulated AI accuracy 75%); three cognitive forcing functions (CFF) vs two simple explainable-AI designs vs no-AI baseline.
- **N**: 199 (Amazon MTurk).
- **Verbatim**: "Adding explanations to the AI decisions does not appear to reduce the overreliance and some studies suggest that it might even increase it"; "cognitive forcing significantly reduced overreliance compared to the simple explainable AI approaches"; "people assigned the least favorable subjective ratings to the designs that reduced the overreliance the most"; CFF benefited high-Need-for-Cognition participants more.
- **Direction**: mechanism evidence — people form overall-heuristics instead of checking each suggestion; forcing scrutiny works but is disliked (usability trade-off).
- **Limitation**: food-choice task, not learning new material; no delivery manipulation.

### Entry 2 — Shaw & Nave 2026 (same paper as H2 Entry 1)
- **Verbatim (scrutiny angle)**: "overriding it only 7.3% of the time [accurate trials] ... overriding it 20.2% of the time [faulty trials]"; "confidence did not significantly decline as the number of faulty trials increased".
- **Direction**: baseline that scrutiny (override) is rare in text and does not self-correct with experience.

### Entry 3 — Puppart & Aru 2025 (same paper as H2 Entry 2)
- **Verbatim (intervention angle)**: literacy text "did not significantly reduce over-reliance" (d = −0.25, p = .471) and increased rejection of correct advice.
- **Direction**: a deliberate prompt to scrutinize fails → supports the hypothesis that delivery-driven laziness is hard to counter with light interventions.

### Entry 4 — Liu et al. 2026 (same paper as H2 Entry 3)
- **Verbatim (measurement angle)**: behavioral fingerprints of checking — "Keypress/delete before/after pasting, less copy-paste. Cautious copying + post-paste editing" (low overreliance) vs "Repeated copy-paste, no text editing" (high).
- **Direction**: provides process-level scrutiny indicators reusable in our logs/debrief design.

**H3 gap**: no seed study shows modality reduces noticing/checking; Buçinca gives the mechanism, Liu gives the measurement, Puppart shows prompts fail. Direct evidence must come from the main experiment.

---

## Validator usage notes

1. For each candidate paper, output: `hypothesis (H1/H2/H3/none) · design · N · verbatim key numbers · direction (for/against/no-direction) · limitation`.
2. "Direction" follows pitch3's table convention: for = outcome supports the hypothesis; against = outcome opposes it; no-direction = no delivery IV or mixed mechanism.
3. A paper may yield entries under multiple hypotheses (as Shaw & Nave, Puppart, Liu do above) — emit one entry per hypothesis it speaks to.
4. Mark papers with **no delivery-channel manipulation** as `auxiliary` (baseline/mechanism), never as direct H1–H3 evidence.
5. Flag missing originals: if a paper is not on arXiv or has no tex, note the source actually used (PDF vs tex).