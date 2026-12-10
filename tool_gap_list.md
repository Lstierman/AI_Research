# 主环境工具缺失清单（交接文档）

**日期**:2026-12-10 · **环境**:`/home/lkj/data/GitProject/UGent/AI_Research`(main 分支,`3975c90`)
**用途**:交由处理 agent 逐项补齐。每项含:现状、修复动作、验收标准。
**已核实**:本清单基于 2026-12-10 在主环境实跑 `pipeline_tools/preflight.py` 与目录检查,非推测。

---

## P0 — 阻塞项(不修则编排器无法派发)

### 1. beam_env 缺失【BLOCK】
- **现状**:`.agents/worktrees/dsh-82e862a8-cb85/lit_triage/.env` 不存在;HANDOFF 称 beam 已配置但文件未随分支带出。
- **修复**:在该目录建 `.env`,含 beam/OpenCode 接入配置(provider=OpenAI 兼容端点、model=beam 或 beam-free、base URL)。token 只放 `.env`,**永不提交**(确认 .gitignore 覆盖 `.env`)。
- **验收**:`python3 pipeline_tools/preflight.py` 中 `beam_env` 变 OK;另用一次最小 beam 调用验证连通(记响应延迟)。
- **注意**:OpenCode 控制台"允许…训练"选项需保持开启(beam 可用前提,见 HANDOFF §8)。

### 2. lit_triage 资产不在 main 环境
- **现状**:`lit_triage/`(venv、ReviewAid、pipeline.py、state.json)只存在于 worktree `dsh-82e862a8-cb85`(分支 `lit-triage-pipeline`);main checkout 无此目录。preflight 里的路径是跨 worktree 绝对路径,脆弱。
- **修复**:把 `lit-triage-pipeline` 分支合并(或 cherry-pick)进 main,使 `lit_triage/` 落在主环境;随后更新 `pipeline_tools/preflight.py` 的 `LIT` 路径为相对主环境的路径。
- **验收**:主环境 `lit_triage/venv/bin/python -c "import asreview"` OK;preflight 不再依赖 `.agents/worktrees/` 路径。

---

## P1 — 功能缺口(不修则对应层降级运行)

### 3. COCI dump 未下载(V1,滚雪球不可用)
- **现状**:无 COCI 数据;层①只能 arXiv-only 模式。
- **修复**:查 opencitations.net 文档确认 dump 体积/格式/更新频率 → 下载 → 导入 SQLite(可新建 `coci_citations` 表: citing/cited/time)。
- **验收**:本地一条 SQL 能查 start.md 6 篇种子的 citing/cited 数量;记录 dump 版本号与日期。

### 4. ReviewAid 无头 runner 未写(V7,层④只能手动 UI)
- **现状**:`lit_triage/tools/ReviewAid/` 有 app.py/extractor.py/screener.py 等,但无批量无头入口。
- **修复**:写 `tools/runner.py`:输入 PDF/tex/HTML 路径列表 + 字段模板 → 调 extractor/beam → 输出 JSON(字段:Modality/Anthropomorphism_level/Content_accuracy/Planted_error/Error_difficulty/Design/N/DV_list/H1-H3 方向/Key_numbers)。
- **验收**:对 3 篇已知论文批量跑出 JSON,字段非空率 >80%。

### 5. arXiv 检索客户端未建(旧 pipeline.py 是 OpenAlex,已排除)
- **现状**:无 arXiv 分页检索代码;HANDOFF §4 要点(分页 start/max_results、≥3s 间隔、all: 字段+cat 过滤)未实现。
- **修复**:新建 `lit_triage/tools/arxiv_client.py`:查询模板文件驱动、分页、限速、结果写 SQLite `papers` 表(added_by='arxiv_search')。
- **验收**:用 1 个模板拉回 ≥100 条并入库;实测单次 max_results 上限(V2)并记录。

### 6. Crossref 去重/元数据客户端未建
- **现状**:去重键(arxiv_id+DOI+标题 token、update-to 预印本/正式版)只在文档里,无代码。
- **修复**:`lit_triage/tools/crossref_client.py`,3 rps 限速(mailto),入库时查重合并。
- **验收**:对含预印本+正式版的已知对,能识别为同一论文。

---

## P2 — 编排器执行器与验证(层⑤前置)

### 7. 编排器外层执行器未实现
- **现状**:`orchestrator_prompt.md` 定义了决策块循环与预检门,但无执行代码(snapshot 生成→调 beam→解析决策块→派单/写状态→挂起等人)。
- **修复**:写 `pipeline_tools/executor.py`(Python):读 SQLite 生成 snapshot、调 beam、解析决策块、执行动作、decisions 表落盘每轮。
- **验收**:模拟一轮 dispatch→verify→advance 全链路;人为杀进程后重启能续跑(幂等)。

### 8. beam 配额压测(V4)未做
- **现状**:beam 日配额未知;编排器规则"V4 未测→并发=1、批≤20"处于保守态。
- **修复**:压测至 429,记录阈值与退避策略,写回 `orchestrator_prompt.md` 与 `ARCHITECTURE-v2.md` 配额表。
- **验收**:得到"每日请求上限"与"安全并发数"两个数字。

### 9. beam 抽取质量对照(V5)未做
- **现状**:字段模板未经人工对照验证。
- **修复**:3–5 篇论文人工编码 vs beam 输出对比,修正 validator_H*.md 样板与字段定义。
- **验收**:一致率 ≥80%,不一致项有归因(样板问题/模型问题)。

---

## 已就绪(无需处理,供参考)

| 项 | 状态 |
|---|---|
| SQLite 状态库 | ✅ 主环境已初始化 `pipeline_tools/pipeline_state.db`(6 表) |
| asreview 3.1 / requests / ollama(venv) | ✅ preflight OK(ollama 内存可行性 V8 未测) |
| validator_H1/H2/H3.md 样板 | ✅ 在 main,已提交 |
| ReviewAid 文件 | ✅ 存在(在 worktree 分支,见 P0-2) |
| output 目录 | ✅ 存在 |
| arXiv 网络 | ⚠️ 沙箱内不通;在真实运行环境需复测(≥3s 间隔) |

## 建议处理顺序

P0-1(beam_env)→ P0-2(lit_triage 进 main)→ P2-8(配额压测,决定并发)→ P1-5(arXiv 客户端)→ P1-3(COCI,V1)→ P1-4(runner)→ P1-6(Crossref)→ P2-7(执行器)→ P2-9(V5 对照)。

每完成一项:跑 `python3 pipeline_tools/preflight.py` 确认状态变化,并在本清单对应项标注完成日期。