# V5 preview — beam extraction vs the human-coded validator values

V5 asks for a 3-5 paper human comparison before layer 4 goes full scale. This is the *machine side*
of that comparison: `lit_triage/output/extract/*.json` produced by `lit_triage/tools/runner.py`
(beam-contributor, 11-field template) against the values already written down in `validator_H2.md`.

| seed | validator N | beam N | validator finding | beam Key_numbers (truncated) |
|---|---|---|---|---|
| Shaw & Nave 2026 | 1,372 participants; 9,593 trials | 1372 (9593 trials) | 79.8% of AI-faulty trials followed (20.2% override) | +25/-15 percentage points accuracy (Study 1); Cohen's h = 0.81 (AI-Accurate vs. AI-Faulty); chat use 54.4% (accurate) and 52.8% (faulty); follow rates |
| Puppart & Aru 2025 | 36 high-school students | 36 (42 completed; 6 excluded) | 52.1% of wrong recommendations adopted | ['Over-reliance in 52.1% (SD = 28.90) of trials with incorrect recommendations', 'Under-reliance in 28.5% (SD = 24.00) of trials with correct recommen |
| Liu et al. 2026 | 77 participants | 77 | high-overreliance users copy-paste and accept misinformation | N=77; age 22.40 (SD=9.22); LLM familiarity 3.0 (SD=1.2); LLM usage 3.8 (SD=1.8); 154 distinct clusters; 54 core valid clusters; 18 salient clusters; 3 |
| Fernandez, Hancock & Jakesch 2026 | N=2,000 (three experiments) | 2000 | avatar cues lower trust, accuracy unchanged | N=2,000; trust avatar homogeneous β=-0.03, 95% CI [-0.05,-0.002], p=.032; trust retouch mixed β=-0.02, 95% CI [-0.04,-0.006], p=.005; trust avatar mix |

## What this shows

- N is recovered exactly on all four seeds (1372, 36, 77, 2000) — matches the validator prose.
- The text-only baselines correctly get `Modality=Text`, `Planted_error=yes` for Shaw & Nave, Liu, Bucinca,
  and `H1/H2/H3 = no-direction` (they carry no delivery manipulation), which is the pitch3 convention.
- `looking_glass` is the only delivery-channel paper (video avatars): beam labels it `H1=against, H2=against, H3=for`,
  i.e. avatars *lower* trust (against H1) and lower confidence in judgments (for H3-type detection).

## What is still missing for V5

A human must confirm 3-5 papers field by field (especially `DV_list` and `Key_numbers`), because this
preview only cross-checks N and the headline finding. Until then layer 4 stays limited to these seeds
(orchestrator rule 4 / V5).
