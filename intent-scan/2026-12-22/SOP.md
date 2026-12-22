# Luckee 2.0 云端用户意图扫描链路 SOP · v1.1

> 适用：对 Luckee 2.0 **生产环境**云端服务做**全量用户会话（含多轮）意图扫描**，产出「交付版在线交互报告 + 意图明细 CSV + Linear 跟踪单」。
> 首版执行：2026-12-22 ｜ 跟踪单：LUC-2977 ｜ 报告：`https://tobemagic.github.io/Princess-with-her-prince/intent-scan/2026-12-22/index.html`
> 所有操作在 **AIMAGICIAN 的 Debian WSL** 里执行（`wsl -- bash -lc '...'`），**不要用 Mac（H9366TJ2FD）**。

---

## 0. TL;DR（9 步链路）

```
S=/mnt/c/Users/AImagician/DoubaoWork/chats/2026-12-22/new-chat-23/intent-scan   # 脚本目录（新扫描时复制一份改日期）
cd ~/luckee-intent-scan

python3 $S/db_dump_meta.py           # ① MySQL 元数据 → meta/*.json
python3 $S/build_accounts.py         # ② userId→email 映射 → meta/email_map.json
gsutil -m cp -r gs://luckee-transcripts-production/transcripts ~/luckee-intent-scan/raw/transcripts/   # ③ 原始数据
python3 $S/parse_transcripts_mp.py   # ④ 解析 → parsed/threads.jsonl + turns_raw.jsonl
python3 $S/parse_rollouts.py         # ④b rollout（新主 Agent）
python3 $S/build_dataset.py          # ⑤ 统一 turn/thread 数据集 + 账号分层 → final/
python3 $S/prep_labels.py            # ⑥ 唯一提问池 → label/unique_queries.jsonl
python3 $S/llm_label.py --workers 3  # ⑦ LLM 意图标注（断点续跑）→ label/cache.jsonl
python3 $S/aggregate.py              # ⑧ 聚合 → final/stats.json + sessions.jsonl + intent_detail_*.csv
python3 $S/build_report.py           # ⑨ 生成 index.html → gh api 上传 GitHub Pages
```

---

## 1. 前置条件

| 项 | 说明 |
|---|---|
| 执行机 | AIMAGICIAN 的 Debian WSL（`wsl -- bash -lc`），24 核 |
| gcloud | `~/.local/bin/gcloud`，登录 daizhaoji12345@gmail.com，project `hip-rain-461209-e6` |
| MySQL | `gcloud secrets versions access latest --secret=luckee-cloud-backend-mysql-url-production` → `luckee_cloud_production`（gcloud 在 WSL 里可直接取） |
| LLM 标注 | `AGNES_API_KEY`（存在 `~/.bashrc`，**非交互 shell 读不到** → 脚本内用正则从 `~/.bashrc` 取）；`https://apihub.agnes-ai.com/v1/chat/completions`，model `agnes-3.0-flash` |
| Python | `pymysql` 已装；`urllib` 调 LLM；无其它依赖 |
| gh CLI | `C:\Program Files\GitHub CLI\gh.exe` 已登录 TobeMagic |
| 汇报仓库 | `TobeMagic/Princess-with-her-prince`（**public**）→ 公开页面**必须脱敏**（见 §5） |
| 工作根目录 | `~/luckee-intent-scan/{raw,parsed,meta,label,final}` |

---

## 2. 数据源版图

| 数据源 | 位置 | 量级（2026-12-22） | 用途 |
|---|---|---|---|
| **transcript store（主源）** | `gs://luckee-transcripts-production/transcripts/<userId>/<workspaceId>/<threadId>/<byteStart>-<byteEnd>-<hash>.jsonl.gz` | 24,996 chunk / 6,521 thread / 63 user / 348.6 MiB gz（原文 ~7.9 GB） | dialog（uuid 线程）+ scheduled |
| **cloud-agent rollouts（补充源）** | `gs://luckee-cloud-agent-production/rollouts/<userId>/<threadId>/<runId>.jsonl` | 329 thread / 457 turn / 12 user / 175 MB | 新云端主 Agent 架构；与 transcript thread **零重叠** |
| transcript_threads / transcript_chunks | MySQL `luckee_cloud_production` | 6,521 / 24,996 | 元数据（是否过期、字节数、归属） |
| spend_record | 同上 | 13,529 thread / 76 user | 覆盖面核查（**9,778 线程无 transcript 原文**） |
| workspace_members / feedback_submissions / credit_requests / inbox_email_digests | 同上 | 41 用户有邮箱 | userId → email |
| ADMIN_EMAILS / ADMIN_EXTERNAL_USER_IDS | Cloud Run env（production） | `dylan@motse.ai,arsenal.xiahuan@gmail.com` / `43010415…` | 内部账号判定 |

**原文格式（transcript jsonl）**：每行一个事件，`type` ∈ `metadata`(thread/user/workspace/agent) / `user_message`(字段 `user_query`) / `complete`(outcome) / `error_update` / `commentary`(流式 delta) / `agent_message` / `turn_state` / `tool_execution` / `tool_completed`。chunk 文件按文件名 `byteStart-byteEnd` 数值排序拼接即为完整线程。

---

## 3. 口径（每次跑都要先确认这 7 条）

1. **chat-ping 心跳线程剔除**：`thread_id` 以 `chat-ping-` 开头的 11 个线程共 **15,705** 条 user_message（全是「你好」/「You MUST call a read-only tool…」探针），是保活心跳，**不是意图**。
2. **scheduled 定时任务单列**：`thread_id` 含 `_scheduled_` 的 5,487 线程 / 5,508 turn 是定时任务的一次性执行，**不进对话意图主统计**，报告单独一章（含模板 Top / 异常模板）。
3. **系统注入 / 空消息剔除**：`Questions skipped by the user…`（93）、空 query（19）。
4. **QA 回归消息保留但打标**：`回归A｜…`、`【…回归…】…`、`库存复测…`、`QA-…` → `qa_reg=1`（42 条 / 22 会话）。
5. **rollout 系统探针剔除**：主 Agent rollout 里 `CLOUD_SCHED_OK` 开头/包含的系统探针（`Reply with exactly: CLOUD_SCHED_OK_…`，254 条）不是真人意图 → `probe=1` 在 `aggregate.py` 里剔除（否则 rollout 的 L1 会被 `system` 带偏）。
6. **账号分层**（`build_dataset.py` 顶部 `TIER` 字典，**每次扫描前人工维护**）：
   - `internal`：dylan@motse.ai（43010415，创始人/Admin）、amber@luckee.ai、market@luckee.ai、linxx@motse.ai、arsenal.xiahuan@gmail.com（ADMIN_EMAILS）、dudongyang03@gmail.com（部署者）
   - `test`：2317980121@qq.com（Mario，QA/评测）、29231550114@qq.com（疑似 QA）、125F7770…（无邮箱，只剩 chat-ping 心跳 → 不进对话统计）
   - `external`：其余有邮箱用户。`external_user_id='0'` 只在 spend_record 出现（221 条 / 216 线程，无 transcript 原文）；dialog 里另有 6 条 turn 的 thread 没记 user_id → 归 `system`
7. **统计单元**：`turn` = 一条 `user_message`；`session` = 一个 thread（uuid 线程 1:1；chat-ping 不能当 session）。**会话主意图** = 会话内出现最多的 l1（并列取最早出现的）；**多轮** = 会话内有效 turn ≥ 2；**短追问继承**：`fu=1 且 l1=other` 时继承同线程上一条有效意图（`inherited=1`，211 条）。

---

## 4. 步骤详解

### Step 1 · MySQL 元数据（`db_dump_meta.py` / `build_accounts.py`）
- 导 5 张表 → `meta/{transcript_threads,spend_threads,workspace_members,workspaces,feedback}.json`；`build_accounts.py` 把 4 个来源的 email 合并成 `meta/email_map.json`。
- 连接串当场从 gcloud secret 取（不落盘）。

### Step 2 · 原始数据下载
```bash
# transcript（348.6 MiB gz，25.0k 文件）
gsutil -m cp -r gs://luckee-transcripts-production/transcripts ~/luckee-intent-scan/raw/transcripts/
# rollout（175 MB，329 文件；路径清单见 rollouts_paths.txt，落盘扁平成 <runId>.jsonl + rollout_index.json）
gsutil -m ls -r gs://luckee-cloud-agent-production/rollouts/ > ~/luckee-intent-scan/rollouts_paths.txt
```
检查：`tail -3 ~/luckee-intent-scan/transcripts_cp.log` 应出现 `DONE`；`ls raw/transcripts/transcripts | wc -l` ≈ thread 数。

### Step 3 · 解析
- `parse_transcripts_mp.py`（multiprocessing Pool，24 核 4.5s）→ `parsed/threads.jsonl`（6,521 行：thread_id,user_id,workspace_id,mode,agent_slug,n_chunks,n_user_msgs,n_completes,outcomes,n_errors,err_sample,type_counts,ts_min,ts_max,bad_lines,first_query）+ `parsed/turns_raw.jsonl`（26,421 行：thread_id,turn_index,ts,query,message_id,scenario,outcome,user_id,workspace_id,agent_slug）
- `parse_rollouts.py` → `parsed/rollout_threads.jsonl`（329）+ `parsed/rollout_turns_raw.jsonl`（457）
- `stats_parsed.py` 打印分布做 sanity check。

### Step 4 · 统一数据集 + 账号分层（`build_dataset.py`）
- 合并 transcript（dialog/scheduled/chat_ping）+ rollout → `final/turns.jsonl`（26,878 行）、`final/threads.jsonl`（6,850）、`final/users.json`（66 个 key，含 `(none)`）。
- turn 字段：turn_id(`T:`/`R:` 前缀)、source、kind(dialog/scheduled/rollout/chat_ping)、thread_id、turn_index、ts、user_id、workspace_id、agent_slug、scenario、outcome、query、tier、qkey。

### Step 5 · 意图分类法（taxonomy，12 个 L1 / 46 个 L2，见 `llm_label.py` 的 `TAXONOMY`）

| L1 | 含义 | L2 |
|---|---|---|
| `ad_diag` | 广告诊断与分析 | perf_review 表现分析 · inspection 巡检 · metric_query 指标查询 · root_cause 归因 · report_gen 复盘报告 |
| `ad_exec` | 广告调整与执行 | bid_budget 调价/预算 · pause_enable 暂停开启 · neg_kw 否词加词 · create_campaign 新建活动 · approval_action 审批/actions · bulk_adjust 日常批量调整 |
| `ad_strategy` | 广告目标与策略 | goal_set 目标设定 · strategy_gen 策略生成 · goal_eval 目标评估 · budget_plan 预算规划 |
| `keyword` | 关键词与词库 | kw_library 词库生成 · search_term 搜索词 · kw_research 拓词调研 · kw_metric 词数据 |
| `listing` | Listing 与素材 | listing_diag 诊断 · listing_copy 文案优化 · creative 图片/A+ · review_analysis 评论分析 |
| `research` | 选品与市场调研 | product_selection 选品 · competitor 竞品 · market 市场类目 · product_improve 商品改良 |
| `store_ops` | 库存与店铺运营 | inventory 库存 · store_inspection 店铺巡检 · sales_analysis 销量/利润分析 |
| `automation` | 定时任务与自动化 | schedule_create 定时任务 · daily_report 日报周报 · sched_inspect 定时巡检 · auto_flow 自动触发 |
| `system` | 系统/账号/集成 | datasource_bind 数据源绑定 · member_perm 权限成员 · im_integration 飞书/IM · skill_mcp 技能MCP |
| `office` | 通用办公与文件 | doc_report 文档报告 · sheet_data 表格数据 · file_ops 文件处理 · web_search 联网搜索 |
| `chat` | 闲聊/能力咨询/测试 | greeting 问候 · capability 能力询问 · feature_test 功能测试 · feedback 反馈吐槽 |
| `other` | 其他/未归类 | other |

> L0 域（报告展示用）：广告运营 = ad_diag+ad_exec+ad_strategy+keyword；商品与内容 = listing+research；店铺与库存 = store_ops；自动化任务 = automation；系统与办公 = system+office；闲聊/测试/其他 = chat+other。

### Step 6 · LLM 标注（`prep_labels.py` → `llm_label.py`）
1. **去重**：`norm(q)`（压缩空白）→ 4,364 条唯一文本（覆盖 11,052 条 turn，省 60% 调用）。
2. **每批 ≤16 条 / ≤5,000 字符**，`temperature=0`，`workers=3`（8 并发会 429）。**遇 429 退避 15/30/45/60s、重试 5 次**。本次 4,364 条 = 233 批 ≈ 15 分钟。
3. **输出**：`{"i":编号,"l1","l2","fu":0/1,"sent":-1/0/1,"iss":"fail|wrong|slow|missing|unclear|other|none"}`；`fu`=是否依赖上文的追问/续答。
4. **缓存** `label/cache.jsonl`（每批 flush）；**只有 `l1` 非空才算完成** → 直接重跑即可断点续跑/补失败。
5. **后处理（aggregate.py）**：`fu=1 且 l1=other` → 继承同线程上一条有效意图，`inherited=1`。
6. 质量抽检：`python3 llm_label.py --pilot 24` 人工看 24 条高频结果。

### Step 7 · 聚合（`aggregate.py`）
输出 `final/stats.json`（overview / tiers / intents(all,external,internal,test) / multiturn / chains / transitions / sentiment / outcome / scheduled / rollout / users / accounts_all / gaps），`final/sessions.jsonl`，`final/intent_detail_<date>.csv`（UTF-8 BOM，22 列：turn 级 意图/追问/情绪/issue/outcome/query…）。

### Step 8 · 报告 & 发布（`build_report.py` + `gh api`）
- 单文件 `index.html`：沿用权限验收报告视觉（`--brand:#1f5135`，hero + KPI 卡 + section + 表格），**内嵌 CSS/JS、无外部依赖、无任何水印**。
- 交互：口径切换（全部/外部/内部/测试）→ L1 条形图、L2 明细、会话主意图联动；点 L1 行看 L2 与示例。
- 上传（参考 `upload3.ps1`）：
```powershell
$repo='TobeMagic/Princess-with-her-prince'; $path='intent-scan/2026-12-22/index.html'
$sha = gh api "repos/$repo/contents/$path" --jq '.sha'   # 新文件时跳过
$b64 = [Convert]::ToBase64String([IO.File]::ReadAllBytes($file))
# PUT /repos/$repo/contents/$path  {message,content,sha,branch:'main'}
```
- 访问：`https://tobemagic.github.io/Princess-with-her-prince/intent-scan/2026-12-22/index.html`（Pages 约 1 分钟生效）。

### Step 9 · 收尾
- Linear **LUC-2977**：贴报告链接 / CSV / SOP / 关键结论；状态改 In Review → Done。
- 报告里披露的数据缺口、异常（如定时任务「你的asin是什么？」）→ 另开 issue 跟进。
- 明细 CSV 通过交付附件给用户（**不上公开仓库**）。

---

## 5. 脱敏规则（公开仓库必读）
- 外部用户邮箱打码：`2317****@qq.com` / `r***@u.nus.edu`；内部员工邮箱可原文。
- 公开报告**不展示外部客户原文**（示例只引用 internal/test 账号原文，或脱敏摘要）。
- 完整 query 原文 + 邮箱只在交付 CSV（本地）里。
- 报告页脚不得出现任何「豆包」字样/水印（用户偏好）。

---

## 6. 已知坑（踩过的）

1. `source ~/.bashrc` 不生效（非交互 shell 开头就 return）→ python 正则读 key。
2. `nohup ... &` 在 `wsl -- bash -lc` 里活不过命令结束 → 用 PowerShell 工具的 `run_in_background`。
3. Agnes 8 并发 → 429；3 并发稳定（~5.8s/批，233 批 ≈ 15 分钟；最后 115 条补齐 27s）。
4. `chat-ping` 占 58% turn、`你的asin是什么？` 占 scheduled 89.9%（4,950 次）、rollout 系统探针 254 条 → 不拆开就完全带偏。
5. scheduled thread 的 `user_id`/`workspace_id` 多为 NULL（5,478/5,487），无法归属到人。
6. `spend_record` 13,529 thread 里只有 3,702 和 transcript 有交集 → **9,778 个线程（72.3%）无原文**，报告必须披露「覆盖缺口」。
7. transcript thread 与 rollout thread 零重叠（两套架构），需并集。
8. 中文 heredoc 在 `wsl -- bash -lc '...'` 里易乱码 → 脚本写到 Windows 目录用 `python3 /mnt/c/...` 跑。
9. Windows PowerShell 5.1 读无 BOM 的 .ps1 中文会乱码 → 用 pwsh7 或直接 WSL python。
10. 报告里 `outcome` 为 `None` 的 306 条（dialog）不是失败，是没写 complete 事件。
11. `sessions` 只统计有效对话 turn（剔除 chat-ping / scheduled / probe）；`turns.jsonl` 仍保留全部 26,878 行，口径过滤都在 `aggregate.py` 里做，改口径只需改这一处。

---

## 7. 文件清单（`intent-scan/` 脚本目录）

| 文件 | 作用 |
|---|---|
| `db_probe*.py` / `explore_*.py` | 初期侦察（表结构、bucket 结构） |
| `db_dump_meta.py` | MySQL → meta/*.json |
| `build_accounts.py` | email 映射 → meta/email_map.json |
| `build_index.py` | rollout_index.json |
| `parse_transcripts_mp.py` / `parse_rollouts.py` | 原文解析 |
| `stats_parsed.py` / `analyze_chatping.py` / `analyze_uuid_turns.py` | 分布 sanity check |
| `build_dataset.py` | 统一数据集 + 账号分层 |
| `prep_labels.py` / `llm_label.py` | 去重 + LLM 标注（含 taxonomy） |
| `aggregate.py` | 聚合 + CSV |
| `build_report.py` | 生成 index.html |
| `linear_create_issue.py` | 建 LUC 跟踪单模板 |
| `SOP-用户意图扫描链路-v1.0.md` | 本文件 |

WSL 数据目录：`~/luckee-intent-scan/{raw,parsed,meta,label,final}`。

---

## 8. 本次扫描基线数字（2026-12-22，用于下次对比）

- transcript thread 6,521（dialog 1,023 / scheduled 5,487 / chat-ping 11）；rollout thread 329；合计 6,850。
- turn 26,878 = chat-ping 15,705 + scheduled 5,508 + dialog 5,208 + rollout 457；剔除空/系统注入/probe 后**有效对话 turn 5,299**（external 1,606 / internal 1,214 / test 2,473 / 无归属 6）。
- 会话 1,096（多轮 560 = 51.1%，平均 4.83 轮，最长 349 轮）；追问/续答占比 43.2%；inherited 211。
- 账号：spend_record 76，transcript+rollout 出现 65（dialog 64）；external 56 / internal 6 / test 2。
- 消息时间 2026-09-18 → 2026-12-22（thread 最早 2026-08-25 创建）；月度 turn：9月 2,160 / 10月 7,484 / 11月 9,203 / 12月 8,031。
- 意图分布（全部）：ad_exec 1,358 (25.6%) · ad_diag 1,130 (21.3%) · ad_strategy 551 · chat 550 · research 446 · store_ops 343 · keyword 277 · listing 207 · system 203 · office 182 · automation 28 · other 24。
- 负面情绪 turn 429（8.1%）；issue 标注 505（unclear 181 / fail 129 / wrong 85 / missing 62 / other 36 / slow 12）。
- rollout（剔除 254 条探针后）203 turn / 75 thread / 12 user。
- 定时任务异常：`你的asin是什么？` 4,950 次（89.9%）；其它 scheduled 558 条。
- 数据缺口：spend_record 13,529 线程里 9,778（72.3%）无 transcript 原文。

---

## 9. 变更记录
- **v1.0 · 2026-12-22**：首版，落地全链路（元数据→下载→解析→标注→聚合→报告→发布），LUC-2977。
- **v1.1 · 2026-12-22**：口径补第 5 条（rollout `CLOUD_SCHED_OK` 系统探针 254 条剔除）与第 6 条账号分层说明（test 对话账号实为 2 个）；taxonomy L2 数 45→46；§6 已知坑 3/4/6/10/11 与 §8 基线数字全部对齐最终 `stats.json`（有效对话 5,299 / 会话 1,096 / 多轮 51.1% / neg 8.1%）；报告 §5 意图链示例补脱敏。