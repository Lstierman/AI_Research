# Gate 1 — arXiv query template acceptance (evidence pack)

Generated 2026-12-10 by the orchestrator from `lit_triage/output/gate1/template_probe.json` +
the layer-1 beam relevance labels (`papers.direction`). Beam filter: 538 candidates, free beam endpoint, batch 10, c16.

**Gate 1 is human-owned.** Nothing here has been marked passed; this file is the material to decide on.

## Per-template yield (top-100 sample re-queried 2026-12-10)

| template | hypothesis | arXiv universe | sample | in DB | relevant (beam) | precision | directional (for/against) |
|---|---|---|---|---|---|---|---|
| `h1_modality_trust` | H1 | 1061 | 100 | 100 | 49 | 49% | 15 |
| `h2_wrong_advice_overreliance` | H2 | 77 | 76 | 76 | 24 | 32% | 1 |
| `h3_self_check_metacognition` | H3 | 7051 | 100 | 100 | 6 | 6% | 0 |
| `general_cognitive_surrender` | auxiliary | 65 | 64 | 64 | 26 | 41% | 0 |

## The 20 highest-ranked sample hits per template

Rank = arXiv relevance order in the top-100 query. Label = layer-1 beam direction.

### `h1_modality_trust` (H1)

| rank | id | direction | title |
|---|---|---|---|
| 1 | 1 | no-direction | The Impact of Revealing Large Language Model Stochasticity on Trust, Reliability, and Anthropom |
| 2 | 2 | no-direction | A Mixed-Methods Approach to Understanding User Trust after Voice Assistant Failures |
| 3 | 3 | no-direction | Exploring Interactions Between Trust, Anthropomorphism, and Relationship Development in Voice A |
| 4 | 4 | no-direction | Experimental Investigation of Trust in Anthropomorphic Agents as Task Partners |
| 5 | 5 | no-direction | Modeling Trust and Reliance with Wait Time in a Human-Robot Interaction |
| 6 | 6 | no-direction | The Effect of Anthropomorphism on Trust in an Industrial Human-Robot Interaction |
| 7 | 7 | no-direction | What's the Difference? Voice Design and Confirmation Bias in AI-Assisted Self-Diagnosis: Anthro |
| 8 | 8 | for | Anthropomorphism on Risk Perception: The Role of Trust and Domain Knowledge in Decision-Support |
| 9 | 9 | against | From "AI" to Probabilistic Automation: How Does Anthropomorphization of Technical Systems Descr |
| 10 | 10 | for | Believing Anthropomorphism: Examining the Role of Anthropomorphic Cues on Trust in Large Langua |
| 11 | 11 | no-direction | What Makes An Apology More Effective? Exploring Anthropomorphism, Individual Differences, And E |
| 12 | 12 | no-direction | Healthcare Voice AI Assistants: Factors Influencing Trust and Intention to Use |
| 13 | 13 | no-direction | A Feasibility Study on Usability and Trust among Population Groups of a Medical Avatar Supporte |
| 14 | 14 | no-direction | Trust in Vision-Language Models: Insights from a Participatory User Workshop |
| 15 | 15 | for | Anthropomorphism and Trust in Human-Large Language Model interactions |
| 16 | 16 | for | The Humanness Premium: How Anthropomorphism and Information Accuracy Shape Trust, Credibility a |
| 17 | 17 | auxiliary | Beyond the Mirror: Balancing Interaction Modality and Avatar Fidelity in Public 3D Virtual Try- |
| 18 | 18 | no-direction | Humanlike AI Design Increases Anthropomorphism but Yields Divergent Outcomes on Engagement and  |
| 19 | 19 | for | Building Trust Through Voice: How Vocal Tone Impacts User Perception of Attractiveness of Voice |
| 20 | 20 | no-direction | When Modalities (Dis)Agree: How Decomposing Multi-Modal AI Advice Shapes Appropriate Reliance |

### `h2_wrong_advice_overreliance` (H2)

| rank | id | direction | title |
|---|---|---|---|
| 1 | 200 | auxiliary | When Upstream Messages Override Correct Answers: A Controlled Study of Multi-Agent LLM Collabor |
| 2 | 201 | no-direction | Stuck on Suggestions: Automation Bias, the Anchoring Effect, and the Factors That Shape Them in |
| 3 | 202 | auxiliary | When Persuasion Overrides Truth in Multi-Agent LLM Debates: Introducing a Confidence-Weighted P |
| 4 | 203 | auxiliary | Measuring and mitigating overreliance to build human-compatible AI |
| 5 | 204 | auxiliary | Know Your Mistakes: Towards Preventing Overreliance on Task-Oriented Conversational AI Through  |
| 6 | 205 | auxiliary | When Does Overriding the Majority Vote Help? |
| 7 | 206 | no-direction | Explanations Can Reduce Overreliance on AI Systems During Decision-Making |
| 8 | 207 | auxiliary | Agents' Overreliance on Unreliable Tools |
| 9 | 208 | no-direction | To Trust or to Think: Cognitive Forcing Functions Can Reduce Overreliance on AI in AI-assisted  |
| 10 | 209 | auxiliary | BTS: Blind Trust Syndrome in Vision-Language Models (VLMs) via Pointwise Mutual Information and |
| 11 | 210 | auxiliary | The Algorithm Is Not the Behavior: Learned Priors Override Look-Ahead in a Chess-Playing Neural |
| 12 | 20 | no-direction | When Modalities (Dis)Agree: How Decomposing Multi-Modal AI Advice Shapes Appropriate Reliance |
| 13 | 211 | auxiliary | Directed Policy Gradient for Safe Reinforcement Learning with Human Advice |
| 14 | 212 | auxiliary | Advising or Convincing? Language Models Covertly Steer Advice Toward Their Own Opinions |
| 15 | 213 | auxiliary | Do Images Speak Louder than Words? Investigating the Effect of Textual Misinformation in VLMs |
| 16 | 214 | no-direction | Bias in the Loop: How Humans Evaluate AI-Generated Suggestions |
| 17 | 215 | auxiliary | Trust Me, I'm Wrong: LLMs Hallucinate with Certainty Despite Knowing the Answer |
| 18 | 216 | auxiliary | Stale-Document Poisoning: When Outdated Retrieval Overrides Correct Model Answers |
| 19 | 217 | no-direction | Teaching People LLM's Errors and Getting it Right |
| 20 | 218 | no-direction | Not All Trust is the Same: Effects of Decision Workflow and Explanations in Human-AI Decision M |

### `h3_self_check_metacognition` (H3)

| rank | id | direction | title |
|---|---|---|---|
| 1 | 275 | auxiliary | ObjexMT: Objective Extraction and Metacognitive Calibration for LLM-as-a-Judge under Multi-Turn |
| 2 | 276 | auxiliary | Implementation of a Metacognition Framework for Self-Awareness and Self-Regulation in Ensembles |
| 3 | 277 | auxiliary | Metacognition and Uncertainty Communication in Humans and Large Language Models |
| 4 | 278 | auxiliary | Delayed Verification Destabilizes Multi-Agent LLM Belief: Instability Thresholds and Optimal Co |
| 5 | 279 | auxiliary | From Chatbot to Digital Colleague: The Paradigm Shift Toward Persistent Autonomous AI |
| 6 | 280 | auxiliary | The Metacognitive Probe: Five Behavioural Calibration Diagnostics for LLMs |
| 7 | 281 | auxiliary | Metacognitive Myopia in Large Language Models |
| 8 | 282 | auxiliary | MIRROR: A Hierarchical Benchmark for Metacognitive Calibration in Large Language Models |
| 9 | 283 | auxiliary | LLM-as-a-Verifier: A General-Purpose Verification Framework |
| 10 | 284 | auxiliary | ARB-LLM: Alternating Refined Binarizations for Large Language Models |
| 11 | 285 | auxiliary | Do LLMs Know What They Know? Measuring Metacognitive Efficiency with Signal Detection Theory |
| 12 | 286 | auxiliary | Multimedia Verification Through Multi-Agent Deep Research Multimodal Large Language Models |
| 13 | 287 | auxiliary | Calibration Drift Under Reasoning: How Chain-of-Thought Budgets Induce Overconfidence in Large  |
| 14 | 288 | auxiliary | Evidence for Limited Metacognition in LLMs |
| 15 | 289 | auxiliary | Decomposing and Steering Functional Metacognition in Large Language Models |
| 16 | 290 | auxiliary | MARCH: Multi-Agent Reinforced Self-Check for LLM Hallucination |
| 17 | 291 | auxiliary | Generalization of Fine-Tuned Uncertainty Communication and Metacognition in Large Language Mode |
| 18 | 292 | auxiliary | Metacognition in LLMs: Foundations, Progress, and Opportunities |
| 19 | 293 | auxiliary | Reinforcement Learning with Metacognitive Feedback Elicits Faithful Uncertainty Expression in L |
| 20 | 294 | auxiliary | Human-Alignment, Calibration, and Activation Patterns in Large Language Model Uncertainty |

### `general_cognitive_surrender` (auxiliary)

| rank | id | direction | title |
|---|---|---|---|
| 1 | 475 | auxiliary | De-skilling, Cognitive Offloading, and Misplaced Responsibilities: Potential Ironies of AI-Assi |
| 2 | 476 | auxiliary | PAUSE: A Privacy-Preserving Self-Reflection Tool for AI-Associated Cognitive Offloading |
| 3 | 477 | auxiliary | The Vibe-Check Protocol: Quantifying Cognitive Offloading in AI Programming |
| 4 | 478 | no-direction | Large Language Model Counterarguments in Older Adults: Cognitive Offloading or Susceptibility t |
| 5 | 479 | auxiliary | Doom Researching: A Conceptual Framework for Repetitive AI-Assisted Information Seeking, Cognit |
| 6 | 411 | no-direction | Designing Against Deskilling: Metacognitive Feedback Reduces Cognitive Offloading to LLM Assist |
| 7 | 480 | no-direction | Comparing the Impact of Pedagogy-Informed Custom and General-Purpose GAI Chatbots on Students'  |
| 8 | 481 | auxiliary | From Substitution to Scaffolding: Breaking the Self-Reinforcing Harm Cycle of AI in Education ( |
| 9 | 482 | auxiliary | The AI Cognitive Trojan Horse: How Large Language Models May Bypass Human Epistemic Vigilance |
| 10 | 483 | no-direction | Cognitive Offloading in Agile Teams: How Artificial Intelligence Reshapes Risk Assessment and P |
| 11 | 484 | no-direction | Supporting or Replacing Students' Reasoning? Cognitive Offloading in AI-Assisted Proof Learning |
| 12 | 485 | auxiliary | Fighting AI with AI: AI-Agent Augmented DNS Blocking of LLM Services during Student Evaluations |
| 13 | 486 | auxiliary | Beyond the Monolithic Interface: A Research Agenda for Plural Conversational AI |
| 14 | 487 | no-direction | Belief Offloading in Human-AI Interaction |
| 15 | 488 | no-direction | Beyond Automation: Socratic AI, Epistemic Agency, and the Implications of the Emergence of Orch |
| 16 | 489 | auxiliary | Techniques for supercharging academic writing with generative AI |
| 17 | 490 | no-direction | Cognitive offloading and the speedup illusion in human-AI interaction |
| 18 | 491 | auxiliary | Perceived Importance of Cognitive Skills Among Computing Students in the Era of AI |
| 19 | 492 | auxiliary | The Augmentation Trap: AI Productivity and the Cost of Cognitive Offloading |
| 20 | 493 | auxiliary | Generative AI impacts on intra-urban inequality and skill premium in Beijing |

## Open question for the human

- `h3_self_check_metacognition` returns 7 051 hits with 6 % precision and 0 directional papers in the sample: rewrite or retire it?
- `h2_wrong_advice_overreliance` universe is only 77 papers: needs a wider faulty-content template (e.g. overreliance/automation bias without the advice/error conjunction).
- `general_cognitive_surrender` gives 41 % precision but 0 directional papers; keep as auxiliary only?

To accept gate 1: write a note and the orchestrator records `checkpoints(gate1_template, 'passed')`;
the model will not set it on its own.

## Measured template revision candidates (same beam labeler, top-100 samples)

These are *proposals only*; `lit_triage/arxiv_queries.json` was not modified.

| candidate | arXiv universe | sample | relevant | precision | directional | query |
|---|---|---|---|---|---|---|
| `h2_v2_broad_autobias` | 572 | 100 | 55 | 55% | 4 | `(all:"automation bias" OR all:"overreliance" OR all:"over-reliance" OR all:"complacency") AND (all:"AI" OR all:"LLM" OR ` |
| `h3_v2_error_detection` | 665 | 100 | 0 | 0% | 0 | `(all:"error detection" OR all:"hallucination detection" OR all:"error reporting" OR all:"verification behavior" OR all:"` |
| `h3_v3_trust_calibration` | 164 | 100 | 86 | 86% | 1 | `(all:"appropriate reliance" OR all:"overreliance" OR all:"underreliance" OR all:"trust calibration") AND (all:"AI" OR al` |
| `h3_v4_notice_report` | 47 | 47 | 17 | 36% | 0 | `(all:"error" OR all:"incorrect" OR all:"hallucination") AND (all:"detect" OR all:"notice" OR all:"report" OR all:"overri` |

Reading: the current `h3_self_check_metacognition` template yields 6 % precision (0 directional in 100).
`h3_v2_error_detection` is worse (0 % — it pulls machine-side hallucination-detection papers);
`h3_v4_notice_report` is 36 % but its universe collapses to 47 papers.
`h3_v3_trust_calibration` is the best replacement (86 % precision, universe 164, but almost no directional papers),
and `h2_v2_broad_autobias` widens H2 from 77 to 572 papers at 55 % precision (current h2 is 32 % / 77).

Proposed gate-1 action for the human: keep `h1`, replace `h2_wrong_advice_overreliance` with
`h2_v2_broad_autobias`, replace `h3_self_check_metacognition` with `h3_v3_trust_calibration`, keep the
auxiliary template. The model will not edit the query file without you saying so.
