# start.md — PPT 引用论文种子集（滚雪球起点）

**日期**:2026-12-10 · **来源**:pitch3.pptx / pitch3.html + pitch2 pptx + pitch2-script.md 全部具名引用
**范围**:只标记语料内命中的论文(papers_all 44 篇 + papers/ 目录);语料外引用仅列清单,不标记。
**用途**:作为 HANDOFF-quota-free §4 滚雪球(arXiv + COCI)的起始集合。

---

## ✅ 命中标记(papers_all 44 篇语料内)

| # | PPT 引用 | 语料文件 | 验证依据 |
|---|---|---|---|
| 1 | Shaw & Nave 2026 · N=1,372 · CRT 文本聊天 · 79.8% 跟随错误 AI(pitch3"Two studies"页) | `papers/human-ai-interaction/Pitch3_data_ref/papers_all/t2_01_cognitive_surrender_shaw_nave.pdf` | 作者 Steven D. Shaw / Gideon Nave 确认;paper_table.md 第 6 行数字一致(79.8%, override 20.2%, +11.7pp) |
| 2 | Puppart & Aru 2025 · N=36 · ChatGPT 建议 · 52.1% 采纳错误建议, literacy 干预 d=−0.25(pitch3"Two studies"页) | `papers/human-ai-interaction/Pitch3_data_ref/papers_all/puppart_aru_2025.pdf` | 作者 Brett Puppart / Jaan Aru 确认;paper_table.md 第 25 行数字一致(52.1%, d=−0.25) |
| 3 | Fernández, Hancock & Jakesch, CHI 2026 · AI avatar 降低信任(pitch2 slide 3) | `papers/human-ai-interaction/Pitch3_data_ref/papers_all/looking_glass_2026.pdf` | 文内确认"Nelson Navajas Fernandez, Jeffrey T. Hancock, and Maurice Jakesch. 2026";准确率不变、信任下降与 pitch2 Q&A 描述一致 |
| 4 | Liu et al. (2026) · 在 LLM 输出中植入错误,仅文本(pitch2 Q&A"Hasn't this been done already?") | `papers/human-ai-interaction/Pitch3_data_ref/papers_all/t2_11_behavioral_overreliance_2602.11567.pdf` | 作者 Chang Liu (Tsinghua) 确认;文内"preinjected with plausible misinformation"与"planted errors, text only"对应 |

## ✅ 命中标记(papers/ 目录,44 篇语料之外但仓库内已有 PDF)

| # | PPT 引用 | 文件 | 验证依据 |
|---|---|---|---|
| 5 | Vaccaro et al. 2024 · 106 个实验元分析,人机团队平均劣于单方最优(pitch2 Q&A) | `papers/human-ai-interaction/2024_Vaccaro_When-Combinations-of-Humans-and-AI-are-Useful.pdf` | 文件名与引用一致;chi_2026_ea_h2.md 参考文献含Michelle Vaccaro, Abdullah Almaatouq, Thomas Malone 2024 |
| 6 | Buçinca et al. CSCW 2021 · cognitive forcing functions 降低过度依赖(pitch2 Q&A) | `papers/human-ai-interaction/2021_Bucinca_Cognitive-Forcing-Functions-Reduce-Overreliance.pdf` | 文件名与引用一致;explanations_reduce_h3.md §10.2 讨论"Bucinca et al. find that cognitive forcing functions decrease overreliance" |
| 7 | Steyvers et al. 2025 · LLM 解释提升信心不提升准确率(pitch2 slide 3) | `papers/human-ai-interaction/2025_Steyvers_What-LLMs-Know-and-What-People-Think-They-Know.pdf` | 文件名与引用一致;pitch2-script.md 载明"Bansal 2021, Steyvers 2025 and Fernández 2026 are in papers/"(Steyvers、Fernández 已核实;Bansal 未见,见下) |

## ⚠️ 语料外引用(未标记,仅备查)

| PPT 引用 | 状态 |
|---|---|
| Bansal et al., CHI 2021("Does the Whole Exceed its Parts?", arXiv:2006.14779) | pitch2-script.md 称其在 papers/,但 papers/ 内**未找到**该 PDF(仅出现在语料参考文献中);待补 |
| Kim, Lee & Mutlu, HRI 2024(LLM 作 text/voice/robot 比较) | 语料内无匹配;待补 |
| Schroeder & Epley 2015, Psych. Science(doi 10.1177/0956797615572906) | 语料内无;script 载明仅核对过摘要 |
| Sundar, Molina & Cho 2021, JCMC 26(6)(doi 10.1093/jcmc/zmab010) | 语料内无;仅摘要核对 |
| Wittenberg et al. 2021, PNAS 118(47)(doi 10.1073/pnas.2114388118) | 语料内无;仅摘要核对 |
| Petty & Cacioppo 1986, Adv. Exp. Soc. Psych. 19(ELM) | 理论文献,语料内无 |
| Tavus Research "Griffin" Oct 2026(26/54 误认 AI avatar) | 非论文,企业自报数据,不入种子集 |

## 备注

- 种子集共 **7 篇已命中标记**(4 篇在 44 篇语料内 + 3 篇在 papers/ 目录)。
- pitch3 正文只具名 2 篇研究(Shaw & Nave、Puppart & Aru);其余 5 篇来自 pitch2 的 slide 3/4 与 Q&A 预案。
- 滚雪球建议:以 #1–#4(papers_all 内)为 COCI 滚雪球起点;#5–#7 作为补充对照,因其不在 arXiv 主链上(Vaccaro/Buçinca 为期刊/CSCW)。