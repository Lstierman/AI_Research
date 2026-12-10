# start.md — PPT 引用论文种子集（滚雪球起点）

**日期**:2026-12-10(v2:移除弱关联 Vaccaro,补实质性证据映射) · **来源**:pitch3.pptx / pitch3.html + pitch2 pptx + pitch2-script.md 全部具名引用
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
| 5 | Buçinca et al. CSCW 2021 · cognitive forcing functions 降低过度依赖(pitch2 Q&A) | `papers/human-ai-interaction/2021_Bucinca_Cognitive-Forcing-Functions-Reduce-Overreliance.pdf` | 文件名与引用一致;explanations_reduce_h3.md §10.2 讨论"Bucinca et al. find that cognitive forcing functions decrease overreliance" |
| 6 | Steyvers et al. 2025 · LLM 解释提升信心不提升准确率(pitch2 slide 3) | `papers/human-ai-interaction/2025_Steyvers_What-LLMs-Know-and-What-People-Think-They-Know.pdf` | 文件名与引用一致;pitch2-script.md 载明"Bansal 2021, Steyvers 2025 and Fernández 2026 are in papers/"(Steyvers、Fernández 已核实;Bansal 未见,见下) |

### 已移除(弱关联)

| PPT 引用 | 移除原因 |
|---|---|
| Vaccaro et al. 2024 元分析(`papers/human-ai-interaction/2024_Vaccaro_...pdf`) | 只回答"人机团队是否优于单方最优",不检验信任/缺陷采纳/检查任何一条假设;与 pitch2 H1–H3 无实质关联。PDF 保留在 papers/,仅退出种子集 |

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

- 种子集共 **6 篇已命中标记**(4 篇在 44 篇语料内 + 2 篇在 papers/ 目录);Vaccaro 2024 因弱关联移除。
- pitch3 正文只具名 2 篇研究(Shaw & Nave、Puppart & Aru);其余来自 pitch2 的 slide 3/4 与 Q&A 预案。
- 滚雪球建议:以 #1–#4(papers_all 内)为 COCI 滚雪球起点;#5–#6 作为补充对照,因其不在 arXiv 主链上(Buçinca 为期刊/CSCW)。

---

## 实质性证据 ↔ pitch2 三假设映射

假设定义(experiment/experiment-design.md):H1 = 语音/视频信任评分更高;H2(主)= 缺陷采纳更多;H3 = 报告"自己推演/检查"更少。
下列数字均从全文/pdftotext 提取并核对原文。

### #1 Shaw & Nave 2026(`t2_01_cognitive_surrender_shaw_nave`)→ H2 基线 + H3 基线
- 3 个预注册实验,N=1,372、9,593 trials,CRT 式文本聊天,AI 对错由隐藏 seed 随机化。
- AI 对时准确率 +25pp、错时 −15pp(Study 1,Cohen's h=0.81)——"cognitive surrender"。
- 错误 trial 中 **79.8% [75.9, 83.4] 跟随错误 AI**,仅 20.2% override;信心反升 +11.7pp(g=0.54);信任→跟随 OR=3.47。
- **契合点**:H2 的文本基线——错误采纳在纯文本下已近八成;H3 基线——override 仅两成,默认不检查。voice/face 条件若采纳更高即超出此基线。局限:无模态操纵,不能外推到语音/视频。

### #2 Puppart & Aru 2025(`puppart_aru_2025`)→ H2 基线 + H3 干预无效证据
- RCT,N=36,8 题、半数 ChatGPT 建议为错;半数被试读 AI 素养短文。
- 错误建议 **52.1%(SD 28.90)被采纳**;**94.4% 至少跟随一个错误**;素养干预无效:t(28.78)=−0.73,p=.471,d=−0.25;正确建议拒绝率反升(under-reliance d=0.78)。
- **契合点**:H2 小样本基线;H3 关键旁证——轻量文字干预**不能**提升检查/纠正,支持"scrutiny 难由提示改变",间接支持 modality 影响检查的假设。局限:N=36,只可检测大效应。

### #3 Fernández, Hancock & Jakesch CHI 2026(`looking_glass_2026`)→ H1 直接证据(方向相反)
- 2 个预注册实验,N=2,000(Prolific,美国 18+);AI 视频修饰/背景替换/avatar 三条件。
- avatar/混合环境**降低感知信任与对自己判断的信心**;**判断准确率不变**(扩样后仍未检出 accuracy 变化,~70% power 检 d=.1)。
- **契合点**:H1 的双向依据——human-like 修饰不必然提信任,甚至降信任;"信任变、行为不变"支持 pitch2 把**缺陷采纳(行为)而非信任**设为主结局。种子集中唯一直接操纵 avatar 的研究。

### #4 Liu et al. 2026(`t2_11_behavioral_overreliance_2602.11567`)→ H2 测量方式 + H3 行为指标
- 77 名被试、3 个真实任务,LLM 被**预植合理错误信息**;以"是否发现并纠正错误"定义 overreliance。
- 5 种行为模式:高过度依赖者频繁 copy-paste、跳过初始理解、重复询问 LLM;低过度依赖者细粒度导航、粘贴前按键删改。
- **契合点**:为 H2 提供"植入错误→行为采纳"的可操作化(与 pitch2 planted error 设计同构);为 H3 提供**过程级检查指标**(可借鉴到日志/debrief 设计)。局限:仅文本。

### #5 Buçinca et al. CSCW 2021(`2021_Bucinca_...pdf`)→ H3 理论支柱
- N=199,3 种 cognitive forcing functions(CFF)对比 2 种简单 XAI 与无 AI 基线(营养配餐任务,模拟 AI 准确率 75%)。
- **CFF 显著降低 overreliance 并改善决策表现**;简单解释不降低;降得最多的设计主观评分反而最差(摩擦取舍);NFC 高者受益更大。
- **契合点**:H3 理论基础——overreliance 源于跳过自主推理,forcing 思考可恢复;"摩擦→不受欢迎"提示 pitch2 的"followed but checked"测量与未来交互设计的张力。

### #6 Steyvers et al. 2025(`2025_Steyvers_...pdf`)→ H1 校准证据 + "解释≠保障"
- 用户**系统性高估 LLM 答案准确率**;**解释增长信心却不增长准确率**(calibration gap、discrimination gap);让解释反映模型内部置信度可收窄两 gap。
- **契合点**:H1 测量依据——信任/信心可与准确率分离,支撑 pitch2 的 calibration 测量;支撑"解释不自动等于安全",即错误更易被 follow 的先验。

### 覆盖小结

| 假设 | 直接证据 | 基线/机制证据 | 缺口 |
|---|---|---|---|
| H1 信任 | #3(反向:avatar 降信任) | #6(信心≠准确) | 无"voice/face 提信任"正向种子;Schroeder & Epley 2015(语料外)是理论支点,建议补 PDF |
| H2 缺陷采纳(主) | #4(植入错误→采纳,仅文本) | #1(79.8%)、#2(52.1%) | **无跨模态比较**;此 gap 即本实验价值 |
| H3 检查行为 | #5(CFF 恢复 scrutiny) | #1(override 20.2%)、#2(干预无效)、#4(行为指标) | 无"模态→检查减少"直接证据;依赖本实验 |