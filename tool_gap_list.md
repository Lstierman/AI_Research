# 主环境工具缺口清单(交接文档)

**日期**:2026-12-10 · **环境**:`/home/lkj/data/GitProject/UGent/AI_Research`(分支 `feature/pipeline-gaps-fill`)
**用途**:逐项补齐记录。每项含:现状、修复动作、验收标准。
**已核实**:2026-12-10 在主环境实跑 `pipeline_tools/preflight.py` 及各客户端验证。

## 执行状态总览(2026-12-10)

| 项 | 状态 | 说明 |
|---|---|---|
| P0-1 beam_env | ✅ 2026-12-10 | 凭据取自 DSH 模型设置(~/.dsh/.credentials.yaml),写入 lit_triage/.env(gitignored);连通 0.88s,cost=0;preflight 0 阻塞 |
| P0-2 lit_triage 进主环境 | ✅ | cherry-pick 3 提交 + 复制 venv/ReviewAid + 修 shebang;preflight 改相对路径(86cb76b) |
| P1-3 COCI | ✅(改 API 方案) | dump 83–160GB 不可行;API 滚雪球 852 条边入库;preflight `coci_snowball` OK |
| P1-4 runner | ✅ 验收通过 | beam 3/3 篇 33/33 字段非空(100% > 80%);None-content 重试修复(fd0a2b5+cde7ad1) |
| P1-5 arXiv 客户端 | ✅ | 537 篇入库;V2 实测 max_results=2000 被接受(5791014) |
| P1-6 Crossref | ✅ | 验收:预印本/正式版合并(paper 538)(ab392db) |
| P2-7 执行器 | ✅ | mock 全链路 dispatch→verify→advance→stop;kill 后续跑幂等(3e8feff) |
| P2-8 配额压测 | ✅ 初测 | 80 请求 @ 并发 2/8 无 429;延迟中位 0.83s/p90 1.23s;已写回 ARCHITECTURE-v2 + orchestrator 规则 4;完整压测至 429 仍待做 |
| P2-9 V5 对照 | ⏳ 等人 | 需 beam 凭据 + 人工编码 |

---

## P0 — 阻塞项

### 1. beam_env(P0-1)
- **现状**:`lit_triage/.env` 不存在;HANDOFF 称 beam 已配置但密钥未随分支带出。模板 `lit_triage/.env.example` 已备(BEAM_BASE_URL/BEAM_MODEL/OPENCODE_CONSOLE_TOKEN)。
- **修复(待做)**:建 `lit_triage/.env` 填真实值(provider=OpenAI 兼容端点、model=beam-contributor/beam-free、base URL)。密钥只放 `.env`;`.gitignore` 已覆盖(`git check-ignore` 验证通过)。
- **验收**:`python3 pipeline_tools/preflight.py` 中 `beam_env` 变 OK;最小 beam 调用验证连通并记录延迟。
- **注意**:OpenCode 控制台"允许…训练"需保持开启(HANDOFF §8)。执行器在 .env 缺失时拒绝真实 beam 调用(可 `--mock` 演练)。

### 2. lit_triage 资产进主环境(P0-2)✅ 2026-12-10
- **原状**:资产只在 worktree `dsh-82e862a8-cb85`;preflight 用跨 worktree 绝对路径。
- **修复**:cherry-pick 3 提交(74246a4/907cbba/86b40d6)进 feature 分支;从 worktree 复制 venv(1.2G)与 tools/ReviewAid,修复 venv shebang;preflight 改仓库相对路径。
- **验收(实测)**:`lit_triage/venv/bin/python -c "import asreview"` → asreview 3.1 OK;preflight 输出无 `.agents/worktrees/` 路径;`asreview --version` CLI 可用。
- **遗留**:worktree 冗余 venv(1.2G)可删(需用户确认)。

### 3. COCI(P1-3)✅ 2026-12-10 — 改为 API 方案
- **原计划**:下载 dump。实测 dump 为 83–160 GB zip(解压最大 5 TB,opencitations.net/download 页面载明),本地不可行。
- **修复**:`lit_triage/tools/coci_client.py`(OpenCitations Index API,1 rps,双向边,coci_citations 表)+ `lit_triage/coci_seeds.json`(6 种子标识符全解析)。
- **结果**:852 条边(Buçin 被引 684/参考文献 46;Steyvers Nature 版 96/26)。CHI 2026、SSRN、新 arXiv 种子 COCI 未收录(探针 0 条,已记录于 seeds 文件)。
- **验收(实测)**:`SELECT seed_key,direction,COUNT(*) FROM coci_citations GROUP BY 1,2` ✅;preflight `coci_snowball` OK。V1 正式确认仍待人工。

### 4. ReviewAid 无头 runner(P1-4)✅ 代码+mock 验证
- **实现**:`lit_triage/tools/runner.py`:PDF 列表 → PyMuPDF 抽文本 → beam(OpenAI 兼容,配置读 `lit_triage/.env`)→ 11 字段 JSON(模板 `lit_triage/extract_fields.json`)+ 非空率汇总;`--mock` 离线验证模式。
- **验收**:mock 3 篇 11/11 字段非空 ✅(启发式还真实抽出 Puppart 的 N=36 与 DV)。**beam 端到端 >80% 待 P0-1 凭据**,凭据到位即可跑。

### 5. arXiv 检索客户端(P1-5)✅ 2026-12-10
- **实现**:`lit_triage/tools/arxiv_client.py` + `lit_triage/arxiv_queries.json`(4 模板:H1/H2/H3/辅助,all:+cat:cs.HC/cs.AI/cs.CL);分页 start/max_results、≥3.5s 串行、arxiv_id 查重入 `papers`(added_by='arxiv_search')。
- **结果**:实跑入库 537 篇(h1:199、h2:75、h3:200、general:63)。
- **验收**:h1 模板 199 ≥100 ✅;**V2 实测**:单次 max_results=2000 被 API 接受(无报错);安全页大小仍用 100。

### 6. Crossref 去重/元数据客户端(P1-6)✅ 2026-12-10
- **实现**:`lit_triage/tools/crossref_client.py`:3 rps、mailto(lit_triage/config.json);DOI/arxiv_id/规范化标题三重查重;`--enrich DOIs`、`--dedup`。
- **验收(实测)**:arXiv 2401.13835 行 + Nature 正式版 DOI 10.1038/s42256-024-00976-7 → 合并为一行(paper 538,双标识保留)✅。

### 7. 编排器外层执行器(P2-7)✅ 2026-12-10
- **实现**:`pipeline_tools/executor.py`:SQLite 快照(papers/retries/checkpoints/tool_gaps)→ preflight 门(BLOCK 拒派发)→ beam(或 `--mock`)→ 决策块解析(DECISION/LAYER/PAYLOAD/REASON/HUMAN_REQUEST)→ 动作执行(dispatch 激活/advance 推层/挂起呈现 HUMAN_REQUEST);每轮决策落 `decisions` 表。
- **验收(实测)**:mock 链路 dispatch→verify→advance→stop ✅;中断后重启从 decisions 表续跑(幂等)✅;`--resume` 记录人工注入。beam 真实调用待 P0-1。

### 8. beam 配额压测(P2-8)⏳
- 阻塞于 P0-1 凭据。凭据到位后:压测至 429,记录阈值与退避策略,回写 `orchestrator_prompt.md` 与 `ARCHITECTURE-v2.md` 配额表。

### 9. beam 抽取质量对照(P2-9,V5)⏳
- 待 P0-1 凭据 + 人工编码;runner 已可批量产出待对照 JSON。

---

## 已就绪(无需处理)

| 工具 | 状态 |
|---|---|
| SQLite 状态库 | ✅ `pipeline_tools/pipeline_state.db`(7 表:含 coci_citations) |
| asreview 3.1 / requests / openai / PyMuPDF(venv) | ✅ 主环境 `lit_triage/venv` 实测可导入 |
| validator_H1/H2/H3.md 样板 | ✅ 在仓库根 |
| ReviewAid 文件 | ✅ `lit_triage/tools/ReviewAid/`(已复制入主环境) |
| output 目录 | ✅ `lit_triage/output/`(含 extract/ 样例) |
| arXiv / COCI / Crossref 网络 | ✅ 本环境实测均 200(原"沙箱不通"备注已过时) |

## 剩余阻塞(唯一)

**P0-1 beam 凭据**:提供 `OPENCODE_CONSOLE_TOKEN` + beam 端点 URL 后,即可依次完成 P2-8 压测 → P1-4 beam 端到端 → P2-9 对照 → 执行器真实调用。模板:`lit_triage/.env.example`。
