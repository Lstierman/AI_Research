# 管线诊断 — 每层的问题、beam 的能力边界、模板优化

**日期**:2026-12-10 · **数据来源**:昨晚夜间跑(538 候选 / 131 深筛 / 40 PDF / 6 种子抽取)
**假设**:所有数字都来自本次实测,不是估计;少数指标(如"精度")是相对 beam 自身标签,详见 §5 的循环性说明。

---

## 1. 层① 发现 + 相关性过滤

### 实测到的问题

| 问题 | 证据 | 后果 |
|---|---|---|
| DB 不存模板来源 | `papers` 表无 `template` 列;昨晚为算 gate-1 精度只能重新查一遍 arXiv(top-100 × 4 模板) | 无法回答"哪个模板贡献了哪篇",gate-1 只能事后重建 |
| 不存摘要 | `papers` 无 `abstract` 列,`source_file` 只存 abs URL | 过滤必须额外抓 538 条摘要(6 次 API);任何离线复筛都要重抓 |
| 过滤口径过宽 | 131 篇 survivor 里只有 **21 篇有交付方式 IV**(16%),**只有 3 篇**同时有交付 IV + 植入错误 | "relevant=yes" 实际含义是"与信任/AI 相关",不是"能进综述" |
| 方向信号几乎为空 | 538 篇里 for 17 / against 3,**no-direction 111**;深筛后 131 篇里 directional 仅 16 | `direction` 在摘要层面基本不携带 H1/H2/H3 方向,别指望它做证据分级 |
| JSON 截断 | 54 批里 **20 批(3.7%)**首轮解析失败(beam 输出被截断),重试才补回 | 需要重试层 + `unknown` 兜底;批量越大越容易截断 |
| 批内上下文漂移 | 同一批 10 篇 vs 逐篇单独问:**相关 9/10、方向 9/10 一致**(id 186 从 no/auxiliary 翻成 yes/no-direction) | 自我一致性约 90%,处于边界上的论文会翻面 |

### beam 做不好的地方

1. **只读标题+摘要**:摘要不写 `N`、不写操纵细节。深筛结果 **58/131(44%)的 N 是 NA**,**114/131(87%)给不出任何假设标签** —— 不是模型不行,是输入信息不够。
2. **score 分辨率差**:131 篇里只有 **20 个不同分值**,**17 篇并列 85**;中位数 45。也就是说"inclusion 85"不意味着比"inclusion 80"更好,排序能力弱于分类能力。
3. **不敢下判断时的表达**:方向字段被大量填成 `no-direction`(安全但无用),这是提示词激励出来的保守行为,需要显式要求"若无方向请给出缺哪个操纵"。
4. **对类目没有概念**:它看不出 `cs.AI` 的 calibration 论文和 `cs.HC` 的人因论文是两类东西 —— 这必须靠检索端(cat 过滤)解决,不能靠 LLM 筛。

### 优化

- schema 增列:`papers.template`、`papers.abstract`、`papers.batch_id`(团队很小,直接加列即可,不用规范到 3NF)。
- 过滤提示词改为三段式输出:`relevant` + `delivery_iv`(yes/no/unclear)+ `missing`(缺哪个关键操纵),把"no-direction"变成可诊断信息。
- 相关性判定同时输出 0-1 的 `score`,并要求"若证据只在摘要,score 上限 0.6" —— 给后面的排序一个可比的量纲。
- 每批 ≤8 篇、`max_tokens` ≥8192,把 3.7% 的解析失败压到 ~0。

---

## 2. 层② 筛选排序

### 实测到的问题

| 问题 | 证据 | 后果 |
|---|---|---|
| ASReview 排序是**样本内**的 | 用同一批 131 条 beam 标签训练又排序同一批 538 篇,in-sample AUC **0.9987** | 这个 AUC 毫无意义;top-30 全"相关"是因为模型背下了答案,不是排序能力强 |
| 缺少人的标签 | ASReview 的主动学习价值来自人审回灌,现在一条人都没有 | 现阶段 ASReview 只是"把 beam 标签平滑成顺序",增益未知 |
| gate 2 的候选太少 | 真正符合设计(交付 IV × 植入错误)的只有 3 篇 | 人审 30 篇里大半是"相关的旁证",不是直接证据 |

### 优化

- 把 538 篇里 **80% 训练 / 20% 留出** 跑一次真正的 out-of-sample AUC;这才是 V-新 该测的数。
- 人审结果回来后,把 `inclusion` 作为新特征回灌,而不是只回灌 ASReview 的标签。
- 人审清单按"设计贴合度"分组(核心 3 / 交付 IV 21 / 仅植入错误 23),而不是按分数排一条长队 —— 人能 10 分钟做完分组决策,做不完 50 行排序。

---

## 3. 层③ 全文

### 实测到的问题

- 40/40 成功,但走的是 `arxiv.org/pdf/<id>` 这个**非 API 端点**,没有版本固定:`abs` 页可能已更新到 v3,拿到的 PDF 与引用版本可能不同。
- 只下 PDF;**tex(e-print)完全没试**,而 tex 是抽取最干净的格式(公式、表格、N 都在正文)。
- 没有和本地 44 篇语料去重:种子 6 篇在 `papers/` 里已存在 PDF,arXiv 侧如果也命中会重复。
- 无校验和、无 DOI 回填:538 篇里只有 1 篇有 DOI,正式版/预印本关联基本没做(Crossref 只跑过验收对)。

### 优化

- 优先取 `https://arxiv.org/e-print/<id>`(tex 源),失败再退 PDF,并记录 `source_type` 与 `arxiv_version`。
- 落盘时存 `sha256`,重下可判重;PDF 元数据里写 `fetched_at` + `arxiv_id`。
- 去重键改成 `normalized_title`(小写、去标点、去版本),与本地语料再比一遍。

---

## 4. 层④ 抽取

### 实测到的问题

| 问题 | 证据 | 后果 |
|---|---|---|
| 截断 | `runner.py` 的 `MAX_CHARS=60000`,而实际 PDF 是 **98k–124k 字符**(looking_glass 108 635) | 论文后 40% 完全没进模型;方法/结果表常在后半段,`N`、`DV` 可能读不到 |
| 字段类型不稳定 | `DV_list` 有时是 list 有时是 str(写库时直接抛 `type 'list' is not supported`) | 写回必须做类型归一,否则整批失败 |
| N 的可用率低 | 深筛 44% NA —— 但**有全文的 3 篇种子全部抽对**(1372 / 36 / 77 / 2000) | 说明"摘要缺 N"是层①的输入问题,不是层④的能力问题;层④应该只吃全文 |
| 数字可信度需抽查 | 3 篇 × 3 个关键数字,**9/9 在 PDF 正文中逐字存在** | 目前没发现编造;但这是抽样,不是保证 |

### beam 做不好的地方

- **不做跨段推理**:摘要/正文里"N=36, 42 人完成, 6 人剔除"这种多句合成,它会给 "36 (42 completed; 6 excluded)" —— 这次是对的,但同类合成容易漏。
- **不主动报告缺失**:字段没有时不写 "not reported in text",而是给 `NA` 或猜一个;这会让下游误以为"论文没报"。
- **表格不可读**:PDF 抽取拿到的是线性文本,表格里的 beta/CI 会错位;昨晚 looking_glass 的 `β=-0.03` 能对上属于运气好(正文里也复述了)。

### 优化

- `MAX_CHARS` 提到 120k,或按章节切:摘要+方法+结果各取一段,分三次喂,最后合并。
- 字段模板加 `evidence_span`(每字段附一句 verbatim 原文)和 `reported: yes|no`;这样 5% 人工复核可以只核对 span,成本降一个量级。
- 表格类论文单独走 `pdfplumber` 表格提取,把表格转 markdown 再喂。

---

## 5. 模板本身:问题在哪里(实测拆解)

先给一个重要的方法论提醒:**下面的"精度"是相对 beam 自己的标签算的**,所以 6% / 49% 这些数只能横向比模板,不能当绝对真值。但它们足以指出问题结构。

### 5.1 h2 —— 是"第三条合取"把召回掐死了

| 查询组合 | arXiv 命中 |
|---|---|
| (误差词) AND (建议词) AND cat | **6 605** |
| (误差词) AND (overreliance/automation bias/blind trust/override) AND cat | 155 |
| 当前完整三条 AND | **77** |
| 只 (overreliance 组) AND cat | 739 |

结论:h2 的第三组词是瓶颈,"blind trust" 这种短语在摘要里几乎不出现;而只留 overreliance 组就有 739 篇。当前 77 篇的宇宙量级根本撑不起主结局 H2。

### 5.2 h3 —— 是类目错了,不是词错了

| 查询 | 命中 |
|---|---|
| 当前 h3(cs.HC + cs.AI + cs.CL) | 7 052 |
| 同一查询限 cs.HC | **404** |

也就是说 **94% 的 h3 结果来自 cs.AI/cs.CL 的"模型校准/不确定性"论文**。实测精度 6%,换成 `h3_v3_trust_calibration`(限 cs.HC)后 **86%**。优化方向是 `cat:cs.HC` 强制,而不是继续堆同义词。

### 5.3 h1 —— 一半噪声来自类目

cs.HC 限制后 h1 从 1 060 掉到 317,说明 2/3 的命中来自 cs.AI/cs.CL 的"信任建模"论文(它们研究模型信任,不研究人对界面的信任)。

### 5.4 四个模板的结构性缺陷

1. **`all:` 太模糊**:arXiv 的 `all:` 覆盖标题+摘要+评论,`verification` 这种词在 ML 论文里是"形式验证",在 HCI 里是"用户核对",同一个词两种意思 —— 类目过滤是唯一便宜的解法。
2. **无时间窗**:2019 年的机器人拟人化论文和 2026 年的 LLM 界面论文混在一起;虽然都相关,但 H1/H2 的具体形态已经变了。
3. **无排除项**:没排 `cat:cs.CV/cs.LG`、没排 benchmark 类论文,只能靠 LLM 事后筛,浪费配额。
4. **词表是"同义词堆叠"而非"构念分解"**:h3 把"metacognition"(认知心理学构念)和"calibration"(ML 构念)并列,必然引回两类论文。
5. **没有 per-template 预算**:4 个模板共用 `max_total`,h3 的 7 000 篇宇宙里只取了 200。

### 5.5 建议的新模板(已在 `gate1/candidates/` 实测过精度)

```text
h2_v2 (实测 55% / 宇宙 572):
(all:"automation bias" OR all:"overreliance" OR all:"over-reliance"
 OR all:"complacency" OR all:"algorithm aversion")
AND (all:"AI" OR all:"LLM" OR all:"automation" OR all:"algorithm")
AND (cat:cs.HC)

h3_v3 (实测 86% / 宇宙 164):
(all:"appropriate reliance" OR all:"overreliance" OR all:"underreliance"
 OR all:"trust calibration")
AND (all:"AI" OR all:"LLM" OR all:"algorithm") AND (cat:cs.HC)

h1_v2 (未实测,建议):
(all:"voice" OR all:"speech" OR all:"avatar" OR all:"anthropomorphic"
 OR all:"embodied agent" OR all:"modality")
AND (all:"trust" OR all:"reliance" OR all:"adoption")
AND cat:cs.HC
AND submittedDate:[202301010000 TO 202612312359]

aux (保留,41% 精度可接受)
```

配套:每个模板独立 `max_total`(h2/h3 给 300,h1 给 400),抓取时写入 `papers.template`,并在 gateway 阶段加一条"标题含 benchmark / SOTA / framework 的降权"规则。

---

## 6. 优先级(按性价比)

| 优先级 | 动作 | 预计效果 | 成本 |
|---|---|---|---|
| P0 | 换 h2/h3 模板 + `cat:cs.HC` + 写 `papers.template` | h3 精度 6%→~86%;h2 宇宙 77→572 | 改 1 个 json + 跑 1 轮发现(~10 min) |
| P0 | `MAX_CHARS` 60k→120k,字段加 `evidence_span` | 层④ 覆盖率 +45% 文本;人工复核成本 ↓ | 小改 runner + 模板 |
| P1 | 过滤提示词输出 `delivery_iv` + `missing` + 校准 score | survivor 从 131 收窄到 ~40,排序可用 | 改提示词 + 重跑 3 min |
| P1 | ASReview 留出 20% 做 out-of-sample AUC | 才知道主动学习到底有没有增益 | 一个脚本 |
| P2 | tex(e-print) 优先 + sha256 + 版本固定 | 抽取质量上升,可复现 | 层③ 小改 |
| P2 | schema 加 `abstract`/`template`/`batch_id` | 免去每次重抓摘要与重建来源 | 迁移脚本 |

---

## 7. 一句话总结

**beam 不是瓶颈,输入才是。** 它在 538 篇摘要上做到 90% 自我一致、9/9 数字可溯源、6 篇种子字段全中;它做不好的是"摘要里没有的信息"(N、操纵细节)和"类目级判断"(ML 校准 vs HCI 人因)。所以优化顺序是:**先把类目和模板修对(检索端),再给 beam 全文和更细的输出契约(输入/契约端),最后才轮到换更大模型。**
