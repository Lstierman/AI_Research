# 论文批处理管线设计方案(ASReview + ReviewAid + 外部服务)

目标:把"找到论文 → 筛选 → 拿全文 → 打标签 → 人工抽查"做成可夜间批量运行的闭环。
组件:lit_triage(已建)、ASReview 3.1(已装)、ReviewAid(已装,beam-contributor 已跑通)、外部服务(arXiv/OpenAlex/Crossref/Unpaywall)。

## 架构总览

```
[种子:44篇 + 检索式]
        │
 ①发现层 lit_triage(OpenAlex 检索+前向滚雪球+关键词预筛+饱和停止)
        │  candidates.csv(title/abstract/dedupe)
        ▼
 ②筛选层 ASReview(主动学习排序;LLM 预标喂 prior,人工只核排队首)
        │  排序队列 + included 集
        ▼
 ③全文获取层(arXiv API → 无则 Unpaywall → 再无则标记 abstract-only)
        │  pdfs/*.pdf + 来源记录
        ▼
 ④抽取层 ReviewAid(beam-contributor via OpenCode Go;PICO 筛选+自定义字段抽取)
        │  每篇一行结构化标签
        ▼
 ⑤汇总层 SQLite 任务队列 + paper_table 格式输出 + 人工抽查队列(evidence span)
```

## 各层设计

### ① 发现层(零 LLM 成本)
- 沿用 lit_triage:OpenAlex 检索式 + 种子前向滚雪球 + 关键词预筛 + 饱和停止(marginal_yield)。
- 输出 `candidates.csv`:id、year、cited、doi、title、abstract、arxiv_id(从 OpenAlex externalIds 取)、source。
- 预算:OpenAlex 免费 key 记账;Crossref polite pool 兜底;失败即切换,不中断。

### ② 筛选层(ASReview,本地零成本)
- 转换:candidates.csv → ASReview 数据集(title, abstract_merged)。
- **半自动策略(推荐)**:先用 beam(ReviewAid 的 query_llm 或直连)对排队首 ~50 篇做 LLM 预标(included/excluded + 一句理由),把结果作为 ASReview 的 prior 标签;ASReview 主动学习据此重排,人工只复核排队首 20–30 篇(30 秒/篇)。
- 纯手动模式:人工标 5–10 个 prior,ASReview 决定"下一篇看哪篇",适合白天交互。
- 夜间模式:LLM 预标全部候选 → 人工早上核 LLM 标为 included 的前 N 篇;LLM 标为 excluded 的留作抽查样本(防漏)。

### ③ 全文获取层(免费服务,无 LLM)
- 顺序:①arXiv API(有 arxiv_id 直接下 PDF,免费无配额);②Unpaywall(免费,带 email,查 OA 链接);③Crossref/出版商落地页(仅记录链接);④都无 → 标记 `abstract_only`,不进抽取层。
- 产物:`pdfs/` 目录 + `pdf_manifest.csv`(doi、arxiv_id、来源、页数)。
- 注意:ReviewAid 单批最多 20 篇 PDF,批处理按 20 篇分批。

### ④ 抽取层(ReviewAid + beam-contributor)
- 配置:provider=OpenAI,base_url=OpenCode Go,.env 已配;模型 beam-contributor(max_tokens≥8192,推理模型)。
- 自定义抽取字段(对接你的研究):
  `Modality(text/voice/video_face)`, `Anthropomorphism_level`, `Content_accuracy(correct/wrong/mixed)`, `Planted_error`, `Error_difficulty`, `Design(within/between)`, `N`, `DV_list`, `H1/H2/H3_direction`, `Key_numbers`, `Evidence_span(原文摘录)`。
- 两种用法:
  - **UI 交互**:白天人工上传 PDF、看结果(适合精读十几篇)。
  - **无头批处理(推荐)**:ReviewAid 的抽取逻辑在 utils.py/extractor.py 里,可绕过 Streamlit 直接调用其 prompt+provider 跑批量(需写一个 runner 脚本,把 PDF→文本→query_llm→解析 JSON)。这是唯一需要新写的代码(~1 小时)。
- 失败处理:429/超时重试 3 次;仍失败记 `extraction_failed`,次日补跑(队列状态持久化)。

### ⑤ 汇总层
- SQLite `pipeline.db`:papers(id、title、doi、arxiv_id、stage、status、labels_json、pdf_path、updated_at)。每层只推进自己负责的 status,崩溃后从断点续跑。
- 输出:①`labels.csv`(每篇一行,含 Evidence_span);②自动合并进 paper_table.md 格式(新行追加,编号续接);③人工抽查队列:LLM 抽取结果里 H1/H2/H3 方向非"—"的论文,优先核 Evidence_span。

## 预算与可靠性
| 层 | 服务 | 成本 | 限速风险 |
|---|---|---|---|
| 发现 | OpenAlex(免费 key $1/天)+ Crossref polite | 调用计费,记账 | OpenAlex 日预算耗尽→切 Crossref |
| 筛选 | ASReview 本地 + beam 预标 | beam 免费档(cost=0) | OpenCode Go 免费额度;失败重试 |
| 全文 | arXiv / Unpaywall | 免费 | arXiv 礼貌间隔 3s |
| 抽取 | beam via OpenCode Go | 免费档 | 同上;失败记状态次日补 |
- 全链路原则:任何服务失败 → 该论文标 `retry_tomorrow`,整体循环不终止;SQLite 状态保证断点续跑。

## 夜间运行编排(给编排 agent)
1. 跑 lit_triage 一轮(饱和停止)。
2. 转换 → ASReview 数据集;beam 预标排队首 50。
3. 对 included 且无 PDF 的跑全文获取层。
4. 无头 runner 跑 ReviewAid 抽取(每批 20)。
5. 写 labels.csv + 更新 paper_table 草稿 + 生成"明日人工核查清单"(LLM 标高置信 + 低置信各抽几篇)。
6. 任何一步失败:记录、跳过、继续; morning 报告汇总。

## 人工每天投入(预计)
- 核查 ASReview 排队首 20–30 篇:~15 分钟。
- 抽查 Evidence_span(10 篇):~10 分钟。
- 合计 <30 分钟/天,其余夜间自动。

## 待办/未验证
- ReviewAid 无头 runner 未写(唯一新代码,~1 小时)。
- beam 对 PDF 全文抽取的质量未实测(需真实 PDF 试 3–5 篇)。
- Unpaywall 配额未实测。
- OpenCode Go 免费档的每日请求上限未实测(夜间大批量前需压测)。