# 交接文档:无限额优先的论文批处理管线(arXiv 中心方案)

**日期**:2026-12-09 · **分支**:`lit-triage-pipeline` · **状态**:设计定稿,待迭代验证
**用途**:供后续(人工或编排 agent)迭代验证与扩展。本文档自包含:现状、架构、待验证项、路线图、运行命令。

---

## 1. 原则与取舍

- 用户信赖"真无限额"服务:**arXiv 为首选**(无配额,仅礼貌间隔 ~3s/次);**Crossref polite pool 为元数据兜底**(无日配额,仅 3 rps 速率)。
- **已排除**:OpenAlex(日预算制 $1/天)、Semantic Scholar(共享池,实测 429)。
- 明确取舍:排除限额服务后,语义搜索与实时引文图能力下降;arXiv 覆盖不了 HRI/CHI 类论文(现有 44 篇语料中仅 18/44 带 arXiv id)。**"全部无限额"与"覆盖全领域"不可兼得**。

## 2. 现有资产(已建成并验证)

| 资产 | 位置 | 验证状态 |
|---|---|---|
| lit_triage 管线(OpenAlex+滚雪球+预筛+饱和停止) | `lit_triage/pipeline.py`, config.json | ✅ 跑通一轮:906 候选/124 通过;可复现(缓存) |
| ASReview 3.1 | `lit_triage/venv` | ✅ simulate NDCG=1.0;导入 H2 top-20 数据集成功 |
| ReviewAid(全文抽取) | `lit_triage/tools/ReviewAid` | ✅ 部署;beam-contributor 经 OpenCode Go 跑通(query_llm 返回 'YES';UI HTTP 200) |
| beam 接入配置 | `utils.py` 三处补丁 + `.env`(无密钥) | ✅ SDK 直测 cost=0 |
| 设计文档 v1(含 OpenAlex) | `lit_triage/PIPELINE_DESIGN.md` | 存档参考 |
| 提交 | `74246a4`(管线), `907cbba`(gitignore) | 已提交 |

注意:lit_triage 现有管线依赖 OpenAlex;新方案需改造发现层(见 §4)。

## 3. 目标架构(无限额版,五层)

```
①发现层  arXiv API 全文检索(all: 字段 + cs.HC/cs.AI/cs.CL)
          + OpenCitations COCI dump 本地滚雪球(零 API 配额)
          + Crossref polite 元数据/去重(update-to 预印本↔正式版)
                │ candidates.csv(title/abstract/arxiv_id/doi)
②筛选层  ASReview 主动学习排序
          beam 预标排队首 ~50 → 喂 prior → 人工只核排队首 20–30 篇
③全文层  arXiv 直下 PDF;无 arXiv 版 → 标记 no_arxiv(Unpaywall 为可选,未验证)
④抽取层  ReviewAid 无头 runner + beam-contributor(降级备份:Ollama 本地)
          字段:Modality / Anthropomorphism_level / Content_accuracy / Planted_error /
          Error_difficulty / Design / N / DV_list / H1-H3 方向 / Key_numbers / Evidence_span
⑤汇总层  SQLite 队列(断点续跑)+ labels.csv + paper_table.md 续接 + 明日核查清单
```

可靠性原则:任何服务失败 → 该论文标 `retry_tomorrow`,循环不终止;SQLite 状态持久化。

## 4. 发现层改造要点(相对 v1)

1. arXiv 检索:分页 `start/max_results`(max_results≤ 2000/次?未验证,保守用 100–500),间隔 ≥3s;按提交日期倒序保证"新论文"覆盖。
2. 滚雪球:COCI dump 下载后导入 SQLite,本地查 `citing/cited`;**dump 体积/更新频率未验证**——接入前第一步就是核实(见 §5)。若 dump 不可行,退化方案:仅用 arXiv 检索扩展(放弃引文图),或低频用 OpenCitations REST 免费端点。
3. 去重键:arxiv_id + DOI + 标题 token 三重匹配(Crossref update-to 处理预印本/正式版双身份)。
4. 无 arXiv 版的论文:Crossref 元数据保留,PDF 获取标记 `no_arxiv`,人工或 Unpaywall(可选)。

## 5. 待验证清单(迭代时逐项销号)

| # | 待验证项 | 验证方法 | 影响 |
|---|---|---|---|
| V1 | OpenCitations COCI dump 体积/格式/更新频率 | 查 opencitations.net 文档 + 试下载 | 决定滚雪球可行性 |
| V2 | arXiv API 单次 max_results 上限与封禁阈值 | 实测大分页 | 发现层吞吐 |
| V3 | Crossref 3 rps 长时间压测(文档值) | 跑 10 分钟连续请求看 429 | 元数据层吞吐 |
| V4 | OpenCode Go 免费档每日请求上限 | 压测至 429,记录阈值 | 抽取层能否夜间跑量 |
| V5 | beam 对 PDF 全文抽取质量 | 真实 PDF 试 3–5 篇,对比人工编码 | 抽取字段是否成立 |
| V6 | Unpaywall 配额(可选路径) | 文档+实测 | no_arxiv 论文覆盖率 |
| V7 | ReviewAid 无头 runner(未写,~1h) | 写脚本跑 20 篇批 | 夜间自动化关键 |
| V8 | Ollama 降级可行性(本机内存 ~1.7Gi) | 小模型试跑 | 抽取层备份方案 |

## 6. 迭代路线图(建议顺序)

1. **P0 抽取质量**:V5(3–5 篇真实 PDF 试 beam)→ 定字段与 prompt。
2. **P0 滚雪球可行性**:V1(COCI dump)→ 定发现层形态。
3. **P1 无头 runner**:V7,把 ReviewAid 抽取脱 UI 批量化。
4. **P1 限额压测**:V3、V4、V2 → 写死各层速率/预算参数。
5. **P2 全链拼装**:SQLite 队列 + 五层串跑,夜间演练一次(含模拟中断-恢复)。
6. **P2 人工闭环**:核查清单模板 + 每日 <30 分钟流程固化。

每步验收标准:产出可复核的数字(候选数/通过率/失败率),写入本文档 §5 对应行。

## 7. 运行命令速查

```bash
VENV=lit_triage/venv/bin
# 现有管线(OpenAlex 版,存档)
$VENV/python lit_triage/pipeline.py --rounds 1
# ASReview 模拟/导入
$VENV/asreview simulate lit_triage/smoke/asreview_H2_top20.csv --n-query 3 --n-stop 2
# ReviewAid UI(beam 已在 .env 配置)
cd lit_triage/tools/ReviewAid && ../../$VENV/streamlit run app.py   # 实际: ../../lit_triage/venv/bin/streamlit
# beam 直连测试(密钥只在进程内,不落盘)
```

UI 使用:provider=OpenAI,model=beam-contributor,API Key=OPENCODE_CONSOLE_TOKEN(仅 UI 输入)。

## 8. 安全与密钥

- 所有密钥不写入仓库/文档;`.env` 只含 URL 与非敏感头。
- 历史遗留:排查中 DEEPSEEK_API_KEY 曾显示于对话,建议轮换(与本项目无直接依赖)。
- OpenCode 控制台"允许…训练"选项需保持开启(beam 可用前提,用户配置注释载明)。

## 9. 未验证声明

本文档中所有标注"未验证"的项均为设计假设,未经实测;迭代时以实测数字替换,勿直接引用为结论。