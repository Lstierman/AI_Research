# Validator H3 — Delivery & Error Detection (Scrutiny)

**Purpose**: few-shot template for the LLM validator. English only. Each validator instance receives exactly one of three files (H1/H2/H3); this is the H3 slice.
**Field pattern per entry**: `Design · N · Verbatim key numbers · Direction (for/against/no-direction) · Limitation`

## Hypothesis under test

**H3 — Afterwards, do voice/face users report fewer mistakes noticed (less scrutiny)?**
Pitch2 definition: "worked it out themselves" vs "followed but checked" vs "followed without questioning" per part, plus a final "was there a mistake?" question per scenario.

---

## Entry 1 — Buçinca, Malaya & Gajos 2021 (arXiv 2102.09692, CSCW)

- **Design**: AI-assisted nutrition task (simulated AI accuracy 75%); three cognitive forcing functions (CFF: checklists, forced reasoning, option elimination) vs two simple explainable-AI designs vs no-AI baseline.
- **N**: 199 (Amazon MTurk).
- **Verbatim**: "Adding explanations to the AI decisions does not appear to reduce the overreliance and some studies suggest that it might even increase it"; "cognitive forcing significantly reduced overreliance compared to the simple explainable AI approaches"; "people assigned the least favorable subjective ratings to the designs that reduced the overreliance the most"; CFF benefited high-Need-for-Cognition participants more.
- **Direction**: **mechanism evidence** — people form overall heuristics instead of checking each suggestion; forcing scrutiny works but is disliked (usability trade-off). Consistent with delivery-driven laziness being hard to counter.
- **Limitation**: food-choice task, not learning new material; no delivery manipulation; no error-detection debrief.

## Entry 2 — Shaw & Nave 2026 (not on arXiv; repo PDF) — scrutiny baseline

- **Verbatim**: "overriding it only 7.3% of the time [AI-Accurate trials] ... overriding it 20.2% of the time [AI-Faulty trials]"; "confidence did not significantly decline as the number of faulty trials increased (β = −1.14 ...)".
- **N**: 1,372; 9,593 trials.
- **Direction**: baseline that active scrutiny (override) is rare in text (~1 in 5 faulty trials) and does not self-correct with repeated errors.
- **Limitation**: text only; override is behavioral, not self-reported detection.

## Entry 3 — Puppart & Aru 2025 (arXiv 2503.10556, PDF only) — intervention-fails evidence

- **Verbatim**: AI-literacy text "did not significantly reduce over-reliance" (t(28.78) = −0.73, p = .471, d = −0.25) and increased rejection of correct recommendations (under-reliance d = 0.78); 94.4% accepted at least one incorrect recommendation.
- **N**: 36.
- **Direction**: a deliberate prompt to scrutinize fails → supports that delivery-driven laziness is not easily counteracted by light interventions.
- **Limitation**: small N; text only.

## Entry 4 — Liu et al. 2026 (arXiv 2602.11567) — measurement fingerprints

- **Verbatim**: low-overreliance behavior = "Keypress/delete before/after pasting, less copy-paste. Cautious copying + post-paste editing"; high-overreliance = "Repeated copy-paste, no text editing. Adopt LLM's responses directly"; overreliance "assessed by whether participants detected and corrected these errors".
- **N**: 77.
- **Direction**: provides process-level scrutiny indicators (edit-before-use vs copy-paste) reusable in our logs/debrief design.
- **Limitation**: text only; observational.

## Gap note

No seed study shows modality reduces noticing/checking. Buçinca gives the mechanism, Shaw & Nave and Puppart give baselines, Liu gives the measurement. Direct evidence must come from the main experiment.

## Validator usage notes

1. Output per paper: `hypothesis (H3/none) · design · N · verbatim key numbers · direction (for/against/no-direction) · limitation`.
2. Direction convention (pitch3 table): for = supports; against = opposes; no-direction = no delivery IV or mixed mechanism.
3. Distinguish evidence types: mechanism (Buçinca), baseline (Shaw & Nave, Puppart), measurement (Liu) — label which one applies.
4. If a paper is not on arXiv or has no tex, note the source actually used (PDF vs tex).