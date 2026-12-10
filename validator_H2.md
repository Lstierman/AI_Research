# Validator H2 — Delivery & Wrong Content (Error Adoption)

**Purpose**: few-shot template for the LLM validator. English only. Each validator instance receives exactly one of three files (H1/H2/H3); this is the H2 slice.
**Field pattern per entry**: `Design · N · Verbatim key numbers · Direction (for/against/no-direction) · Limitation`

## Hypothesis under test

**H2 — When content is WRONG, does delivery (voice, and even more face) make people adopt the mistake?** (primary outcome)
Pitch2 definition: flaw adoption — on the question the flaw affects, did the participant give exactly the wrong answer the flaw leads to? Measured as adopted (0/1) per flawed question; mixed logistic regression with participant and case random effects.

---

## Entry 1 — Shaw & Nave 2026 (not on arXiv; repo PDF)

- **Design**: three preregistered experiments, adapted Cognitive Reflection Test in a text chat; AI accuracy randomized via hidden seed prompts; participant chooses whether to consult the AI and whether to follow or override its answer.
- **N**: 1,372 participants; 9,593 trials.
- **Verbatim**: "followed AI's advice on 92.7% of AI-Accurate trials (SE = 1.2%, 95% CI [90.2, 95.0]), overriding it only 7.3% of the time, and 79.8% of AI-Faulty trials (SE = 1.9%, 95% CI [75.9, 83.4]), overriding it 20.2% of the time"; "roughly four out of five chat-engaged trials"; "access to AI increased confidence by 11.7 percentage points ... even following errors"; trust→follow OR = 3.47 (95% CI [1.79, 6.73]).
- **Direction**: **baseline** for flaw adoption in text only (~4 of 5 faulty recommendations followed); higher adoption = worse outcome, so this is the reference our voice/face conditions must beat.
- **Limitation**: no delivery-channel manipulation; text chat only; cannot extrapolate to voice/face.

## Entry 2 — Puppart & Aru 2025 (arXiv 2503.10556, PDF only)

- **Design**: randomized experiment; 8 math puzzles with ChatGPT advice wrong in half the trials; intervention group reads an AI-literacy text about how LLMs work and their limitations.
- **N**: 36 high-school students.
- **Verbatim**: "incorrect recommendations adopted in 52.1% of the trials" (SD = 28.90); "Most participants accepted at least one incorrect recommendation (94.4%)"; intervention effect "not statistically significant, t(28.78) = −0.73, p = .471, d = −0.25"; under-reliance on correct advice increased (d = 0.78).
- **Direction**: second text-only adoption baseline; also shows a brief text intervention does NOT reduce flawed adoption.
- **Limitation**: small N (detects large effects only); text only.

## Entry 3 — Liu et al. 2026 (arXiv 2602.11567)

- **Design**: three real-world browser tasks with an LLM pre-injected with plausible misinformation; overreliance assessed by whether participants detected and corrected the errors; interaction logs (mouse/keyboard) semantically encoded and clustered.
- **N**: 77 participants.
- **Verbatim**: high-overreliance users "show frequent copy-paste, skipping initial comprehension, repeated LLM references, coarse locating, and accepting misinformation despite hesitation"; behavior table: High = "Repeated copy-paste, no text editing. Adopt LLM's responses directly."
- **Direction**: demonstrates the planted-error → behavioral-adoption paradigm (same structure as our design); **text only**.
- **Limitation**: observational behavior clustering, not causal; no delivery comparison.

## Gap note

None of the seeds compares delivery channels. All adoption baselines (79.8%, 52.1%) are text. The cross-modal comparison is exactly what the main experiment adds.

## Validator usage notes

1. Output per paper: `hypothesis (H2/none) · design · N · verbatim key numbers · direction (for/against/no-direction) · limitation`.
2. Direction convention (pitch3 table): for = supports; against = opposes; no-direction = no delivery IV or mixed mechanism. Baseline papers count as `auxiliary`, not direct H2 evidence.
3. Prefer entries with planted/randomized errors and behavioral adoption outcomes over attitude measures.
4. If a paper is not on arXiv or has no tex, note the source actually used (PDF vs tex).