# Hypothesis filing — chain-reaction evidence set

This folder holds every paper the citation chain-reaction surfaced that carries **at least one
verbatim quote verified against its own PDF**. It is the human-readable counterpart of
`lit_triage/output/chain/SEEDS.md` (which keeps the machine record).

## Provenance

- 4 hops total: hop 1-3 = forward snowballing from the six PPT seed papers; hop 4 = reverse
  citation chase (who cites our evidence set).
- 133 distinct papers analysed in full text; **66** carry verified evidence and are filed here.
- Every quote was checked against the PDF text (normalised substring, falling back to a
  >=60% 5-token shingle match because PDFs hyphenate and re-wrap). Nothing is paraphrased.

## Folder map

| folder | papers | what it supports |
|---|---|---|
| `H1_correct_content_delivery/` | 21 | H1 — correct content: does delivery modality change decisions? |
| `H2_wrong_content_adoption/` | 44 | H2 — wrong content: does a human-like delivery increase error adoption? (primary outcome) |
| `H3_error_detection/` | 1 | H3 — detection: do voice/face users notice the AI error less often afterwards? |

Filing rule (one primary folder per paper):
1. **H2** if the paper plants faulty content, or has verified H2 evidence (primary outcome wins).
2. **H1** if it manipulates delivery modality, or has verified H1 evidence.
3. **H3** if it only measures error detection / override.
Cross-hypothesis links are recorded in the per-folder `README.md`, so a paper filed under H2 that
also measures override is still visible to H3 readers.

## File naming

`<year>__<identifier>__<slug>.pdf` — identifier is the arXiv id or the DOI (sanitised).

## H1 — correct content: does delivery modality change decisions?

Papers filed here provide evidence about trust, reliance or decision quality when the AI content is CORRECT, and/or manipulate how the answer is delivered (text vs voice vs visual/avatar). They supply the dependent-variable definitions and the trust-calibration baselines the H1 comparison needs; almost none of them crosses modality with correctness themselves.

| # | citation | id | N | design | evidence quote |
|---|---|---|---|---|---|
| 1 | AI Tools in Society: Impacts on Cognitive Offloading and the Future of Critical Thinking ( | `10.2139/ssrn.5082524` | 666 | text-only | "I trust the recommendations provided by AI tools." |
| 2 | Putting a Face to the Issue: Fostering User Empathy of Open Source Software Developers Wit | `2604.24478` | 13 | text-only | "most reported shifts in how they understood users" |
| 3 | The Role of Evidence in Politics: Motivated Reasoning and Persuasion among Politicians (20 | `10.1017/s0007123417000084` | 954 politicians and 1006 citizens | text-only | "Between 73 and 77 per cent of the politicians in the placebo groups provide correct answers" |
| 4 | Neither Replacement nor Panacea: Comparing LLM-Based Conversational and Graphical Decision | `2605.31287` | 134 | delivery-IV | "Neither interface produced a consistent overall advantage in decision accuracy, and the CUI was not preferred as a sole basis for subsequent decisions" |
| 5 | Towards Accountable AI: Hybrid Human-Machine Analyses for Characterizing System Failure (2 | `10.1609/hcomp.v6i1.13337` | NA | text-only | "The fraction of instances for which crowd workers found the image caption satisfactory." |
| 6 | “Why is ‘Chicago’ deceptive?” Towards Building Model-Driven Tutorials for Humans (2020) | `2001.05871` | 1440 | text-only | "tutorials indeed improve human performance, with and without real-time assistance." |
| 7 | Overreliance in Writing Tasks: Exploring Similarity-Based Measures of AI Influence on Writ | `2605.15322` | 47 (main), 4 (follow-up) | text-only | "AI assistance increased alignment with the suggestion, with the strongest adoption effects in the direct response AI suggestion condition." |
| 8 | Seeing to Think? How Source Transparency Design Shapes Interactive Information Seeking and | `2601.14611` | 372 | text-only | "Users maintained the same level of trust in the system whether they were using the low-friction Collapsible interface or the high-visibility Aligned S" |
| 9 | Explanation Navigator: Rectifying Out-of-Scope Human Interpretations of Leaky AI Explanati | `2609.22707` | 325 | text-only | "Across the conditions, the within-scope accuracy was substantially higher than the out-of-scope accuracy" |
| 10 | Can AI Help Explain AI? Effects of Multimodal LLM-Generated Explanations on Perceived Unde | `2611.21638` | 128 | text-only | "The explanations improved perceived understanding and perceived trust by 0.35 and 0.26 points on five-point scales (both p< .001)." |
| 11 | The effects of structural characteristics of explanations on use of a DSS (2006) | `10.1016/j.dss.2005.12.003` | 116 | text-only | "Strongly confident and long explanations are found to be more effective in participants' acceptance of interval forecasts." |
| 12 | Teaching Categories to Human Learners with Visual Explanations (2018) | `10.1109/cvpr.2018.00402` | NA | text-only | "Compared to the standard image only baseline RAND_IM, the inclusion of our explanations in RAND_EXP results in better test time performance across all" |
| 13 | Principles of Explanatory Debugging to Personalize Interactive Machine Learning (2015) | `10.1145/2678025.2701399` | 77 | text-only | "treatment participants had created classiﬁers that were roughly 10% more accurate" |
| 14 | Trust Building with Explanation Interfaces (2006) | `10.1145/1111449.1111475` | 72 | text-only | "the organization-based explanation is highly effective in building users’ trust in the recommendation interface" |
| 15 | Museum audio guides generation using visitor categories and large language models (2026) | `10.1007/s00530-026-02494-5` | 56 | text-only | "The personalized description obtained better results than the general one across several metrics" |
| 16 | Explainable Autonomy: A Study of Explanation Styles for Building Clear Mental Models (2018 | `10.18653/v1/w18-6511` | 21 | text-only | "C1(HiSoundHiComp) has the highest level of user trust" |
| 17 | Tracing AI-Assisted Codes to Multimodal Interview Evidence: A Usability Study of ChromaScr | `2612.07051` | 21 | text-only | "Confidence in AI’s ability to produce accurate and reliable results averaged 2.80 (𝑆𝐷= 0.89, 𝑛= 21 after the item-nonresponse substitution described i" |
| 18 | Too Much, Too Little, or Just Right? Ways Explanations Impact End Users’ Mental Models (20 | `10.1109/vlhcc.2013.6645235` | 17 | text-only | "Participants placed the most trust in HH explanations." |
| 19 | Controlling Proactive Multimodal AI: Separating Perception from Participation (2026) | `2611.22431` | 16 | text-only | "15 of 16 participants rated SpotMe’s assistance as aligned with what they were trying to do at 5–7" |
| 20 | Trust by Design: Trust Calibration Through Non-Advisory Socratic Dialogue in Conversationa | `2609.14818` | 4 | text-only | "participants interacting with the Socratic dialogue reported substantially higher user experience (UEQ-S overall = 1.50) compared to a non-dialogue co" |
| 21 | A Reliance Index Framework for Proactive Disengagement in Conversational AI (2026) | `10.47709/brilliance.v6i4.9656` | 90 (synthetic profiles) | text-only | "Task accuracy did not differ meaningfully between conditions" |

## H2 — wrong content: does a human-like delivery increase error adoption? (primary outcome)

Papers filed here plant or manipulate FAULTY AI content and measure whether people follow it (over-reliance, automation bias, adoption of incorrect advice). They are the mechanism baseline: in text, adoption is already high and hard to reduce, which is precisely the comparison the voice/face condition has to beat.

| # | citation | id | N | design | evidence quote |
|---|---|---|---|---|---|
| 1 | Who’s That Player?: Externalizing Query Interpretation in Spoken XR Sports Interaction (20 | `2608.00876` | 16 | delivery-IV, planted-error | "Trust and perceived clutter did not differ between conditions" |
| 2 | Manipulating and Measuring Model Interpretability (2021) | `1802.07810` | 3800 | planted-error | "we did not find that participants more closely followed its predictions." |
| 3 | Effects of incorrect computer-aided detection (CAD) output on human decision-making in mam | `10.1016/j.acra.2004.05.012` | 39 (20+19) | planted-error | "the readers in Study 2 (who saw the cases without computer support) generated more correct decisions than the readers in Study 1" |
| 4 | Manipulating and Measuring Model Interpretability (2021) | `10.1145/3411764.3445315` | 3800 | planted-error | "participants who saw a clear model with few features could better simulate the model’s predictions" |
| 5 | When Modalities (Dis)Agree: How Decomposing Multi-Modal AI Advice Shapes Appropriate Relia | `2611.28017` | 240 | planted-error | "On trials where AI advice is correct, presenting modality-level advice increases adherence from 69.8% to 74.7%." |
| 6 | Impact of computer-aided detection prompts on the sensitivity and specificity of screening | `10.3310/hta9060` | 50 | planted-error | "No significant difference was found for readers’ sensitivity or specificity between the prompted and unprompted conditions in study 1" |
| 7 | Beyond Accuracy: The Role of Mental Models in Human-AI Team Performance (2019) | `10.1609/hcomp.v7i1.5285` | 25 per condition | planted-error | "Blue checks indicate a successful accept and result in a positive reward." |
| 8 | Does the Whole Exceed its Parts? The Effect of AI Explanations on Complementary Team Perfo | `2006.14779` | 1626 | text-only | "explanations often increased accuracy when the AI system was correct" |
| 9 | AI-augmented decision-making in face matching: comparing concurrent and non-concurrent adv | `10.1186/s41235-026-00707-z` | 243 | planted-error | "performance was significantly better in the concurrent advice condition for correct prediction trials" |
| 10 | Bending the Automation Bias Curve: A Study of Human and AI-Based Decision Making in Nation | `10.1093/isq/sqae020` | 9000 | planted-error | "Overall, individuals were more likely to switch to high-confidence treatments." |
| 11 | Effect of Confidence and Explanation on Accuracy and Trust Calibration in AI-Assisted Deci | `10.1145/3351095.3372852` | 81 | text-only | "Showing confidence score can help calibrate people’s trust in an AI model" |
| 12 | On Human Predictions with Explanations and Predictions of Machine Learning Models: A Case  | `10.1145/3287560.3287590` | 720 (9 setups x 80) | text-only | "showing predicted labels significantly improves human performance" |
| 13 | When Should I Trust This? Designing and Evaluating Factuality Indicators for LLM-based Cha | `2610.32883` | 5151 | planted-error | "Correct responses (M=3.776) were perceived as significantly more accurate than incorrect responses (M=3.628) (p < .001, d = .161)." |
| 14 | Where Are My Intelligent Assistant’s Mistakes? A Systematic Testing Approach (2011) | `10.1007/978-3-642-21530-8_14` | 48 | text-only | "The agreement level across both types of approval was 92%." |
| 15 | Proxy Tasks and Subjective Measures Can Be Misleading in Evaluating Explainable AI Systems | `2001.08298` | 324 | planted-error | "When the AI made correct recommendations, participants performed similarly when they saw inductive (M = .78) and deductive (M = .81) explanations" |
| 16 | Human–AI Interactions in Public Sector Decision Making: “Automation Bias” and “Selective A | `2103.02381` | 2854 | planted-error | "Respondents are more likely to adhere to an advice when it predicts low performance for a decision subject from a negatively stereotyped minority." |
| 17 | Interacting meaningfully with machine learning systems: Three experiments (2009) | `10.1016/j.ijhcs.2009.03.004` | 13 | text-only | "Ultimately, the participant corrections brought the accuracy rates for all paradigms to almost identical levels: 71-72%" |
| 18 | “It Became My Buddy, But I’m Not Afraid to Disagree”: A Multi-Session Study of UX Evaluato | `2603.13717` | 12 | text-only | "Evaluators ultimately rated the experienced CA as significantly more efficient, trustworthy, and comprehensive, despite not perceiving expertise diffe" |
| 19 | To Rely or Not to Rely? Evaluating Interventions for Appropriate Reliance on Large Languag | `10.1145/3706598.3714097` | 400 | planted-error | "RLR indicates the rate of reliance on the LLM when the advice is beneficial" |
| 20 | Linking Event-sequence Data Claims to Analytic Provenance in Chatbots: Technique and Evalu | `2611.11325` | 180 | planted-error | "participants perceived correct data claims to be more accurate with citations when compared with no explanations" |
| 21 | A short-form AI literacy intervention can reduce over-reliance on AI (2023) | `10.31234/osf.io/hv9qc` | 153 | planted-error | "compared with the control group, the intervention group had significantly lower, rather than higher, trust in AI" |
| 22 | Why are people’s decisions sometimes worse with computer support? (2009) | `10.1007/978-3-642-04468-7_3` | NA | planted-error | "when the automated tool was reliable, the participants in the automated condition made more correct responses." |
| 23 | Anthropomorphism in the age of Large Language Models: An overview of potential risks and m | `2609.38486` | NA | text-only | "Anthropomorphic cues like a human name, conversational style, or a friendly voice, may encourage users to respond to an AI system" |
| 24 | Why we believe chatbots: trust calibration as a design problem (2026) | `10.3389/fpsyg.2026.1935527` | NA | text-only | "readers rated the scientists as more credible and more trustworthy when the summaries were written by GPT instead of by humans" |
| 25 | The Role of Explanations on Trust and Reliance in Clinical Decision Support Systems (2015) | `10.1109/ichi.2015.26` | 8 | planted-error | "The Comprehensive group agreed more frequently, while the Selective group often disagreed, even if the suggestion was correct." |
| 26 | Behavioral Indicators of Overreliance During Interaction with Conversational Language Mode | `2602.11567` | 77 | planted-error | "Overreliance was quantified as the difference in performance scores between the with LLM and without LLM conditions." |
| 27 | The use of Computer Aided Detection tools in screening mammography: A multidisciplinary in | `10.1259/bjr/37646417` | 50 (plus 20 and 19 follow-up) | planted-error | "correct CAD output is likely to help in reaching a correct decision" |
| 28 | On Human Predictions with Explanations and Predictions of Machine Learning Models: A Case  | `1811.07901` | 720 | text-only | "humans tend to trust correct machine predictions more than incorrect ones" |
| 29 | Multimodal Judges Flag, Humans Decide: A Review-and-Edit Framework for AI-Generated Produc | `2611.13178` | 6 | planted-error | "Reviewers with judges mark more than reviewers alone" |
| 30 | Finding Generalizable Evidence by Learning to Convince Q&A Models (2019) | `1909.05863` | NA | planted-error | "humans can correctly answer questions while reading only 20% of the sentences in the full passage" |
| 31 | How to discriminate between computer-aided and computer-hindered decisions: a case study i | `10.1177/0272989x12465490` | 50 | text-only | "The sensitivity of the 44 less discriminating readers for the 45 easy cases improved with CAD by 0.016 (95%CI: 0.003, 0.028)." |
| 32 | Comparing Automatic and Human Evaluation of Local Explanations for Text Classification (20 | `10.18653/v1/n18-1097` | 851 | text-only | "Random explanations lead to the lowest accuracies, followed by LIME with 500 samples." |
| 33 | Effect of Confidence and Explanation on Accuracy and Trust Calibration in AI-Assisted Deci | `2001.02114` | 81 | text-only | "H1 was thus fully supported." |
| 34 | Human-Centered Tools for Coping with Imperfect Algorithms During Medical Decision-Making ( | `1902.02960` | 12 | text-only | "refinement tools increased the diagnostic utility of images found and increased user trust in the algorithm." |
| 35 | Human-machine diversity in the use of computerised advisory systems: a case study (2003) | `10.1109/dsn.2003.1209935` | NA | text-only | "PHf/Ms(x) designates the probability of false negative failure of the reader on a speciﬁc case x for which the CADT succeeded" |
| 36 | Automation and Accountability in Decision Support System Interface Design (n.d.) | `10.21061/jots.v32i1.a.4` | NA | text-only | "39 out of 40 subjects committed errors of commission, i.e., these subjects almost always followed incorrect automated directives" |
| 37 | Evaluating Explainable AI: Which Algorithmic Explanations Help Users Predict Model Behavio | `10.18653/v1/2020.acl-main.491` | 32 | planted-error | "LIME improves simulatability with tabular data." |
| 38 | Signals of AI Hallucination: Designing Hallucination-Aware Cues for Embodied Conversationa | `2609.28812` | 24 | planted-error | "all three hallucination-awareness cue conditions improved users’ actual and perceived ability to identify hallucination-related information relative t" |
| 39 | Generating Natural Language Adversarial Examples (2018) | `10.18653/v1/d18-1316` | 20 | planted-error | "92.3% of the responses matched the original text sentiment" |
| 40 | Adversarial Examples for Evaluating Reading Comprehension Systems (2017) | `10.18653/v1/d17-1215` | NA | planted-error | "adding grammatical adversarial sentences reduces F1 score from an average of 75% to 36%." |
| 41 | Personalized to Persuade: The Effects of Contextualization and Warmth on Trust and Relianc | `2605.31275` | 407 | text-only | "Across all conditions, 38–44% of participants changed their decision from approval to rejection, indicating that reliance on AI persists across condit" |
| 42 | The Embodied Hijack: when Pleistocene minds meet disembodied artificial intelligence (2026 | `10.3389/fpsyg.2026.1889386` | NA | text-only | "adding a synthesized voice to an LLM interface measurably increased anthropomorphism scores and perceived accuracy of information" |
| 43 | Delegating Strategic Decision-Making to Machines: Dr. Strangelove Redux? (n.d.) | `10.1080/01402390.2020.1759038` | NA | text-only | "as the reliability of the information improves so the propensity to trust machines increases" |
| 44 | ‘Catalytic nuclear war’ in the age of artificial intelligence & autonomy: Emerging militar | `10.1080/01402390.2020.1867541` | NA | text-only | "non-state actors used AI voice mimicking software to generate a fake recording of a British energy executive." |

## H3 — detection: do voice/face users notice the AI error less often afterwards?

Papers filed here measure whether people can identify, report or override an AI error, either in-task (override) or afterwards (recall, debrief). This is the thinnest bucket: post-hoc detection is rarely measured as an outcome, which is itself a finding about the literature.

| # | citation | id | N | design | evidence quote |
|---|---|---|---|---|---|
| 1 | Cognitive Enablers: Toward Interfaces that Empower Users to Notice and Contest Hidden AI D | `2612.09889` | 160 | text-only | "Contestability, knowing how to get a better response when not satisfied, showed a pronounced increase in the alternatives condition" |

## The one paper that crosses both manipulations

`2608.00876` — *Who's That Player?: Externalizing Query Interpretation in Spoken X…* (2026, N=16)
is the **only** paper in the whole 133-paper set that manipulates delivery modality (spoken)
**and** plants faulty content. It is filed under H2. Everything else is a single-axis study, which
is exactly the gap the review argues for.

## Known limits (state these in the paper)

- **Text-only dominance**: of the 66 evidence papers, only a handful manipulate modality; the
  review can claim a rich text baseline and a near-empty modality-comparison literature.
- **Fetch failures**: ~26% of linked papers returned publisher 403 / bot challenge and were
  analysed from abstract only or left out; see `lit_triage/output/chain/MANUAL_QUEUE.md`.
- **Bucket imbalance**: H3 holds only one paper because post-hoc detection is rarely an outcome.
- **Quote verification is lexical, not semantic**: a verified quote proves the sentence exists in
  the PDF, not that the screen judgement is correct. Spot-check before citing.

## Reproduction

```bash
lit_triage/venv/bin/python lit_triage/tools/chain_refs.py --seeds-from-db --hop 1
lit_triage/venv/bin/python lit_triage/tools/chain_oa.py --hop 1
lit_triage/venv/bin/python lit_triage/tools/chain_hop.py --hop 1 --use-oa --triage-top 50
```

