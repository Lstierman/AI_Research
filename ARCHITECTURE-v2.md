# 管线架构 v2 — beam 并行代工版

**日期**:2026-12-10 · **基于**:HANDOFF-quota-free.md §3 五层架构 + 本轮讨论决策
**核心变化**:beam(OpenCode 免费档)从"抽取层专用"升级为**全管线代工主力**;人只保留三个把关点;发现层并发化;全文层增加多格式降级链。

---

## 0. 总览

```
①发现层   arXiv API(固定模板,并发) ─┐
           COCI 滚雪球(本地 SQLite) ─┼→ candidates.csv → beam 批量相关性过滤(并发)
           Crossref 去重/元数据     ─┘        │
②筛选层   ASReview 排序 → beam 预标 top50 → 【人审 top 20–30】← 唯一强制人工
③全文层   arXiv PDF → 无则【beam 探索下载】(PDF/HTML/DOI 多格式降级链) → 仍无则 no_arxiv
④抽取层   ReviewAid 无头 runner + beam 批量抽取(validator_H1/H2/H3 样板) → 失败标 retry_tomorrow
⑤汇总层   SQLite 队列 + labels.csv + paper_table.md → 【人最终把关 LLM 标注】
```

**人的三个把关点**(其余全自动):
1. ①查询模板命中率验收(一次性,跑 100 条看前 20 条相关数)
2. ②top 20–30 人审(给 ASReview 回标 + 校准 beam 预标)
3. ⑤最终 inclusion 决定 + 抽 5% 复核 beam 抽取

---

## ① 发现层:beam 并发过滤(新增)

**流程**:
1. **检索**(工具,非 LLM):8–12 个固定查询模板跑 arXiv `all:` + cat 过滤,分页 100–500/次,间隔 ≥3s。LLM 不生成检索词(命中率低)。
2. **滚雪球**(工具,待验证 V1):COCI dump → SQLite,本地查 citing/cited。种子 = start.md 6 篇。
3. **去重**(工具):arxiv_id + DOI + 标题 token;Crossref update-to 处理预印本/正式版。
4. **beam 相关性过滤(新增,并发)**:对 candidates 批量判"是否涉及交付方式/错误/信任",输出 `relevant yes/no + 一句理由`。并发但**受 OpenCode 日配额约束(V4 未测)**——先单并发压测到 429,记录阈值,再定并发数。

**人工调试**:查询模板迭代(人看命中率→改模板);beam 过滤抽 20 条人核一致率。
**降级**:beam 配额耗尽 → 该层退化为"标题关键词粗筛"(工具),次日续跑。

## ② 筛选层:能力待测(用户标记不确定)

**流程**:ASReview 主动学习排序(工具)→ beam 预标排队首 ~50(validator 样板)→ 人审 top 20–30。
**待测(V-新)**:beam 做"纳入/排除"判断 vs 人审的一致率;ASReview 导入 beam 标签后的排序增益。
**人工**:top 20–30 必审,不可替代(beam 的 direction 判断可能系统性偏)。
**自动化边界**:排序、预标全自动;只有终审是人。

## ③ 全文层:多格式降级链(新增 beam 探索)

**流程**(对每篇候选):
1. 有 arxiv_id → 直接下 PDF(工具)。
2. 无 arXiv → **beam 探索**:给标题+DOI,让 beam 查 Crossref/Unpaywall/期刊页/作者主页,返回可下载 URL。
3. **格式降级链**(关键,用户指出源文件未必是 tex):
   `tex(e-print) → PDF → HTML(期刊页/jina reader 类) → 失败标 no_arxiv`
   - ReviewAid/beam 抽取主要吃 **PDF 文本**;tex 最优但少见;HTML 次之(需去噪)。
   - 每个来源记录 `source_type`,抽取层按类型选 parser。
4. 仍失败 → `no_arxiv` 入人工清单(人决定值不值得补,Unpaywall 可选 V6)。

**人工**:只看 no_arxiv 清单。
**风险**:beam 探索下载可能遇到付费墙/版权页——**只下开放获取版本**,失败即标记,不绕 DRM。

## ④ 抽取层:beam 代工为主

**流程**:ReviewAid 无头 runner(V7 待写,~1h)批量喂 PDF/tex/HTML → beam 按字段抽取:
`Modality / Anthropomorphism_level / Content_accuracy / Planted_error / Error_difficulty / Design / N / DV_list / H1-H3 方向 / Key_numbers`
few-shot 样板 = validator_H1/H2/H3(已建,英文,按假设分片)。
**降级链**:beam 429 → Ollama 本地小模型(V8,内存 ~1.7G 待测)→ retry_tomorrow。
**人工**:V5 验收(3–5 篇人工编码 vs beam 对比)+ 每批抽 5% 复核。

## ⑤ 汇总层:人最终把关

**流程**:SQLite 队列(断点续跑)+ labels.csv + paper_table.md 自动更新 + 每日 review 清单。
**人工(每日 <30 min)**:看新增行 → 最终 inclusion/exclusion → 批注 beam 标注错误(回流为样板修正)。

---

## 并发与配额预算(待实测后固化)

| 服务 | 配额 | 并发策略 |
|---|---|---|
| arXiv API | 无配额,礼貌 ≥3s/次 | 串行分页即可,无需并发 |
| OpenCitations | 无(API 免费) | 本地 SQLite,无并发问题 |
| Crossref | polite pool 3 rps | 串行 + mailto |
| **beam/OpenCode** | **V4 初测(2026-12-10,quota_probe.py):80 请求 @ 并发 2/8 全部成功无 429;延迟中位 0.83s、p90 1.23s、max 2.56s;cost=0(Go 订阅);日配额上限未触及** | **暂定并发 ≤4、批 ≤20;完整压测至 429 仍待做;429 时退避 + retry_tomorrow** |
| Unpaywall(可选) | 未知(V6) | 同上 |

## 待验证清单(更新版,新增项标 ★)

| # | 项 | 影响 |
|---|---|---|
| V1 | COCI dump 体积/格式/更新 | 滚雪球可行性 |
| V4 | beam 日配额上限(初测 2026-12-10:80 请求无 429;完整压测待做) | ①④并发数 |
| V5 | beam 抽取质量(3–5 篇人工对照) | ④字段是否成立 |
| V7 | ReviewAid 无头 runner | ④批量化 |
| V8 | Ollama 降级 | ④备份 |
| ★V9 | beam 相关性过滤一致率(①,20 条人核) | 发现层能否交给 beam |
| ★V10 | beam 全文探索成功率(③,10 篇 no_arxiv 试) | 全文层降级链 |
| ★V11 | 非 PDF 格式(tex/HTML)抽取质量 | ③④格式链 |

## 失败处理原则(不变)

任何服务失败 → 标 `retry_tomorrow`,循环不终止;SQLite 持久化状态;每日清单只列增量与失败项。