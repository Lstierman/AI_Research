# Worker 派单契约(编排器 → subagent worker)

**用途**:编排器(beam)每轮产出 `DECISION: dispatch` 时,按本契约生成任务简报,派给 subagent worker(subagent 模型 = beam-contributor 或其他允许档)。worker 干完活按"写回契约"更新 SQLite,编排器下一轮快照即可见结果。

**硬约束(所有 worker 必须遵守,违反即无效)**:
1. 每批论文 id ≤ 20(V4 规则);arXiv 请求间隔 ≥3s 串行;Crossref ≤3 rps。
2. 只写 SQLite(`pipeline_tools/pipeline_state.db`),不改 schema、不动别人的行。
3. 不得代替人做把关点决定(把关点 1/2/3 永远 `await_human`)。
4. beam 调用失败/429:整批标 `retry_tomorrow`,立即停止,不重试。
5. 禁止全文/长引用进入决策或简报;只传 id 与命令。

---

## 任务简报模板(编排器输出,逐字段填)

```
TASK BRIEF
layer: <1|2|3|4|5>
track: <H1|H2|H3|auxiliary>
paper_ids: <id,id,...(≤20)>
tools: <本简报指定的命令,见各层手册>
constraints: batch<=20; arxiv>=3s; crossref<=3rps; on-429->retry_tomorrow
writeback: <见写回契约;本层必须落地的字段>
```

## 各层 worker 手册(命令均相对仓库根,venv python 路径 = `lit_triage/venv/bin/python`)

### 层① 发现(discovery)
- 模板检索:`python3 lit_triage/tools/arxiv_client.py --only <template_name>`(模板见 `lit_triage/arxiv_queries.json`)
- COCI 雪球(V1 正式通过后才可用):`python3 lit_triage/tools/coci_client.py --depth 1 --max-papers 50`
- 去重:`python3 lit_triage/tools/crossref_client.py --dedup`
- beam 相关性过滤:对候选批量问"是否涉及 交付方式/错误内容/信任/过度依赖",few-shot = `validator_H1/H2/H3.md`;输出 `relevant yes/no + 一句理由`,批 ≤20。
- 写回:新论文 `INSERT INTO papers(arxiv_id,title,source_file,source_type,status,added_by) VALUES(...,'pending','arxiv_search'|'snowball'|'crossref')`;过滤结果写 `direction`(for/against/no-direction/auxiliary)与 `layer_reached=1`。

### 层② 筛选
- ASReview 排序:`lit_triage/venv/bin/asreview`(工具),beam 预标 top50。
- **把关点 2**:人审 top20-30 前不得自动通过;worker 只做排序与预标,把候选清单交给编排器 → `await_human`。
- 写回:人审结果回灌 ASReview 后,入选者 `status='active'`,落选 `status='no_arxiv'` 或保留 pending。

### 层③ 全文
- 有 arxiv_id:下载 PDF(开放获取;`source_type='pdf'`,写 `source_file`)。
- 无 arxiv_id:beam 探索(标题+DOI → Crossref/Unpaywall/期刊页);降级链 tex→pdf→html,更新 `source_type`。
- 拿不到:标 `status='no_arxiv'` 入人工清单,不算失败重试。
- 写回:`source_file`、`source_type`、`layer_reached=3`、`status='done'`(拿到全文)或 `no_arxiv`。

### 层④ 抽取
- 批量:`lit_triage/venv/bin/python lit_triage/tools/runner.py <pdf...>`(字段模板 `lit_triage/extract_fields.json`,11 字段)。
- 输出 JSON 在 `lit_triage/output/extract/<name>.json`;每篇把 H1/H2/H3 方向写 `h_verdicts`(paper_id, hypothesis, verdict, evidence, checked_by='beam')。
- **V5 未过时**:只跑 3-5 篇人工对照,不全量。
- 写回:`h_verdicts` 行 + `layer_reached=4` + `status='done'`;429 → 批标 `retry_tomorrow`。

### 层⑤ 汇总
- SQLite 聚合 → `labels.csv` + `paper_table.md` + 每日清单(输出到仓库根或 output/)。
- **把关点 3**:inclusion 决定必须 `await_human`。

---

## 写回契约(SQLite,唯一事实源)

成功(本层完成):
```sql
UPDATE papers SET status='done', layer_reached=<layer>, updated_at=datetime('now') WHERE id IN (...);
-- 层①另写 direction;层③写 source_file/source_type;层④写 h_verdicts
```
失败(非配额):
```sql
UPDATE papers SET status='retry_tomorrow' WHERE id IN (...);  -- 或 'failed'(不可恢复)
INSERT OR REPLACE INTO retries(paper_id, layer, reason) VALUES(<id>, <layer>, 'service_error');
```
配额(429):整批 `status='retry_tomorrow'`,`reason='quota_429'`,**当日不再碰**。

审计:worker 的每次批量操作,由编排器在 `decisions` 表落一行(谁、哪层、哪些 id、结果摘要)。

---

## Subagent 系统提示(派单时附加)

```
你是文献管线的层< N >worker。只做任务简报指定范围内的事;遵守硬约束;
结果只写 SQLite;完成后输出一行摘要:<layer> done=<n> failed=<n> retry=<n>。
不要做简报外的决定,不要代替人过把关点。
```