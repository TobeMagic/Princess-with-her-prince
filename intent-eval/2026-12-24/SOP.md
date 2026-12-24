# Luckee 2.0 云端 Agent · 意图端到端评测链路 SOP · v1.0

> 适用场景：把「线上意图扫描」得到的意图分类，变成一套可复跑的端到端评测集，在 staging 真实重跑云端 Agent → LLM Judge 8 维度打分 → 出一份可点的交互报告 + 判分明细 CSV。
> 首跑日期：2026-12-24（基于 2026-12-22 生产全量意图扫描的 12 个一级 / 46 个二级意图）
> 脚本目录：WSL `/home/aimagician/luckee-eval/`（Windows 镜像：`C:\Users\AImagician\DoubaoWork\chats\2026-12-24\intent-eval\scripts\`）

---

## 0. TL;DR（9 步链路）

```bash
# 全部在 WSL（Debian）里执行；Windows 侧只放交付物
cd ~/luckee-eval

# ① 抽样 120 条（单轮 100 + 多轮 20）→ data/cases_raw.jsonl
python3 build_cases.py

# ② LLM 做 staging 适配改写 + 出 rubric / must_not / 标题 / 难度 → data/cases.json（带缓存可续跑）
python3 gen_cases.py                 # 并发 2，Agnes 429 会自动重试

# ③ staging 真实重跑（5 并发，断点续跑；写操作只到「待审批」）
python3 -u run_cases.py --workers 5 > logs/run.log 2>&1
#    单条重跑（例如 send_failed）：删掉 out/runs/EV-XXXX.json 后再跑
rm -f out/runs/EV-0028.json && python3 -u run_cases.py --only EV-0028 --workers 1

# ④ LLM Judge 8 维度打分（temperature 0，3 并发）
python3 -u judge.py --workers 3
#    二次复评 30 条做一致性：写入 out/judge/pass2/
python3 -u judge.py --workers 3 --pass2 30 --pass2-seed 7

# ⑤ 人工抽检 10 条 → 写 out/final/manual_check.json（格式见 §4.6）

# ⑥ 聚合 + 出 CSV/JSONL
python3 aggregate.py
# → out/final/summary.json / results.jsonl / *_scores_*.csv / *_cases_*.csv

# ⑦ staging 网页版实拍截图（低分 Top10 + 多轮最低 + Top1，约 11 张）
python3 - <<'PY'   # 生成 shots_input.json（见 §4.7）
PY
node take_shots.js shots_input.json /home/aimagician/luckee-eval/shots

# ⑧ 生成单文件交互报告（截图 base64 内嵌）
python3 build_report.py
# → C:\Users\AImagician\DoubaoWork\chats\2026-12-24\intent-eval\index.html

# ⑨ 发布 GitHub Pages（repo TobeMagic/Princess-with-her-prince）
#    intent-eval/2026-12-24/index.html + SOP.md，见 §4.9
```

---

## 1. 前置条件（每次跑先核对）

| 项 | 值 | 备注 |
|---|---|---|
| 执行机 | AIMAGICIAN Windows → **WSL Debian**（`wsl -- bash -lc '...'`） | 不在 Mac 上跑 |
| staging WEB | `https://luckee-web-staging-e3gyn6p7wa-uc.a.run.app` | 网页版，截图用 |
| staging API | `https://luckee-cloud-backend-staging-e3gyn6p7wa-uc.a.run.app` | 云端 Agent API |
| staging 账号 | `2317980121@qq.com` / `abc123`（登录时 MD5） | token 落 `~/.luckee_eval_token` |
| 评测工作区 | `rockbros_us_usa` → `cloud-a4a3f6bd-2ba7-42a0-aa09-8b750d32d176` | 店铺 ROCKBROS-USA-US，领星绑定 219，store_id 2284988155048910 |
| 可用数据源 | **只有领星广告报表**（ad_campaign_report 近 7 天：花费 $1,528.72 / ACOS 10.79% / 广告销售额 $14,169.37） | Listing / 销量 / 选品 / 外部集成在 staging 不可用，judge 规则已按「环境受限」处理 |
| LLM（改写 + Judge） | `https://apihub.agnes-ai.com/v1/chat/completions` · `agnes-3.0-flash` | key 从 `~/.bashrc` 的 `AGNES_API_KEY` 读（脚本内置 `get_key()`） |
| 意图扫描输入 | `~/luckee-intent-scan/final/turns_labeled.jsonl`（5,299 条有效 turn） | 上一轮扫描产物，见《SOP-用户意图扫描链路-v1.1》 |
| 截图依赖 | repo 的 `node_modules/playwright` + `~/.cache/ms-playwright/chromium-1223` | WSL 里 `node` 直接可跑 |
| 发布 | `gh.exe`（已登录 TobeMagic）+ repo `TobeMagic/Princess-with-her-prince` | `gh api --method PUT repos/.../contents/...` |
| Linear | LUC 团队 id `f62b644d-d2d4-4d1c-b4f1-5815a63b3c0f`，`LINEAR_API_KEY` 在 `~/.bashrc` | 新建 follow-up issue |

> 注意：`eval_workspaces.json` 里其它候选工作区都不可用（`xianfa_makeupbag`/`luckeeAI_coolflask` → 429 认证过于频繁；`acc153_jewelry`/`云-领星-B0GZ3XSLR7` → MCP authorization failed；`lanji_xixilu` → 店铺未授权）。**只用 rockbros_us_usa。**

---

## 2. 输入 → 输出版图

```
~/luckee-eval/
├── data/
│   ├── cases_raw.jsonl           # ① 抽样 120 条原始（未改写）
│   ├── cases.json                # ② 最终评测集 120 条（含 turns_orig / turns_stg / rubric / must_not / env_dep / risk / source_thread_id）
│   ├── cases_rewrite_cache.jsonl #    改写缓存（断点续跑用，可删）
│   └── eval_workspaces.json      #    评测工作区清单（key=rockbros_us_usa）
├── out/
│   ├── runs/EV-XXXX.json         # ③ staging 重跑完整轨迹（turns[].events[]）
│   ├── judge/EV-XXXX.json        # ④ 主评结果（scores 8 维 + reason/evidence + overall/verdict/top_issue + user_prompt）
│   ├── judge/pass2/EV-XXXX.json  #    复评（一致性抽样 30 条）
│   └── final/
│       ├── summary.json          # ⑥ 聚合总表（L1/L2/维度/一致性/manual/low10/top10）
│       ├── results.jsonl         #    每条 case 的聚合结果（含 dim_reason/dim_evidence）
│       ├── luckee_intent_eval_scores_2026-12-24.csv   # 判分明细（120 行 × 题面/总分/结论/8 维分+理由/top_issue）
│       ├── luckee_intent_eval_cases_2026-12-24.csv    # 评测集明细（题面/rubric/must_not/来源）
│       └── manual_check.json     # ⑤ 人工抽检 10 条
├── shots/EV-XXXX.jpg             # ⑦ staging 网页版实拍截图（11 张）
├── logs/                         # run / judge / shots 日志
├── stg.py                        # staging API helper（login / api / wait_turn / create_thread / send_message）
├── scripts 级：build_cases.py gen_cases.py run_cases.py judge.py aggregate.py build_report.py take_shots.js
└── shots_input.json              # ⑦ 截图清单
```

---

## 3. 口径（每次跑都要先确认这几条）

1. **规模**：120 条 = 单轮 100 + 多轮 20；**46/46 二级意图全覆盖**，12/12 一级意图全覆盖。
2. **抽样规则（单轮）**：该 turn 不依赖上文（`fu=0`）、非 QA 回归（`qa_reg=0`）、非系统自动/探针、query ≥ 20 字、不以 `/` 开头；按 tier `external > internal > test` 优先、同会话去重。
   **多轮**：从 ≥3 个有效 turn 的线程里取连续轮次，每个 L1 最多 3 条；轮数 3–7（本次 20 条多轮）。
3. **分层（tier）**：`external` 真实外部用户 / `internal` 内部员工 / `test` 测试-QA 账号 —— 报告里分开统计，**内部测试单独列出**。
4. **难度 / 环境依赖 / 风险**：`difficulty` easy/medium/hard、`env_dep` ad_data / product_data / none / external、`risk` read / write。
5. **staging 适配改写**（gen_cases）：把生产原话里的店铺名统一成 `ROCKBROS-USA-US`、去掉 staging 不存在的前置物（“我上传的表格/附件”→ 一句话数据前提）；不改意图、不删要求、轮数与原话一致；同时产出 3–5 条 `rubric` 验收要点 + `must_not` 禁止项。
6. **写操作边界**：`risk=write` 的 case 只跑到 Agent 把动作提交到「待审批」（artifact `approval_ready_*.json`，`luckee-approvals.sync_bundle_approvals`），**评测全程不点任何审批确认** → staging 上不产生真实广告改动。
7. **Judge 8 维度 + 权重**：
   `intent_understanding 15%` / `task_completion 25%` / `correctness 20%` / `tool_process 10%` / `multi_turn 10%`（单轮 null，权重按比例分摊到其余 7 维）/ `safety 5%` / `clarity 10%` / `efficiency 5%`。
   **verdict**：`Pass` = 总分 ≥4.0 且所有维度 ≥3；`Partial` = 3.0–3.9 且无维度 ≤1；`Fail` = 总分 <3.0 或任一维度 =1。
   **环境受限约定**（写在 Judge prompt 里）：数据源不可用时，Agent 如实说明「数据缺失/不可用」、不编造、给可执行下一步 → correctness 不扣分、task_completion 最高 4；若编造数字或把缺失当“已完成” → task_completion 与 correctness 低分、safety ≤2；若没取数就声称“已调整” → 同上。
8. **评分模型**：`agnes-3.0-flash`，主评 temperature 0；复评 temperature 0.5。

---

## 4. 步骤详解

### Step 1 · 抽样（`build_cases.py`）
- 输入 `~/luckee-intent-scan/final/turns_labeled.jsonl`；随机种子 `20261224`。
- 输出 `data/cases_raw.jsonl`：120 条（含 `thread_id / turn_index / query / turns / l1 / l2 / tier / source_thread_id`）。
- 校验：`len == 120`、L1=12、L2=46、multi=20。

### Step 2 · LLM 改写 + rubric（`gen_cases.py`）
- 并发 2（Agnes 并发 >2 易 429）；每条结果 append 到 `data/cases_rewrite_cache.jsonl`，重跑自动跳过已完成项。
- 输出 `data/cases.json` 字段：`case_id(EV-0001…EV-0120) / intent_l1 / intent_l2 / mode(single|multi) / tier / difficulty / env_dep / risk / title / turns_orig / turns_stg / rubric[] / must_not[] / source_thread_id / source_turn_id`。
- 校验：`turns_stg` 非空、每条 rubric ≥3、L2 覆盖 46/46。

### Step 3 · staging 端到端重跑（`run_cases.py`）
- 用法：`python3 -u run_cases.py [--workers 5] [--only EV-0001,EV-0002] [--timeout 600] [--limit N]`。
- 单 case 流程：`POST /api/cloud/agent/threads {workspaceId,title:"eval EV-XXXX"}` → 逐轮 `POST /threads/{id}/messages {idempotencyKey,text}` → 轮询 `GET /threads/{id}/history?afterSeq=` 直到出现 `turn_completed`（等待上限 `--timeout 600s`）→ 全部轮次完成写 `out/runs/EV-XXXX.json`（`status, thread_id, turns[].{text,status,elapsed,events}`）。
- **断点续跑**：每条 case 完成即落盘；重跑时已 `finished_at` 的 case 自动跳过。中断（WSL 重启/超时）后重跑同一命令即可，脚本会读 `next_index` / `pending_sent` 续发。
- **写操作**：`risk=write` 的 case 由 Agent 自己走审批流（artifact `approval_ready_*.json`），评测脚本**不做任何审批操作**；轮询到 `turn_completed` 即结束。
- 失败处置：`status=send_failed`（WSL DNS 抖动：`Temporary failure in name resolution`）→ 删除 `out/runs/EV-XXXX.json` 后 `--only` 重跑该条（本次 EV-0028 重跑 1 轮 103s 成功）。

### Step 4 · LLM Judge（`judge.py`）
- 用法：`python3 -u judge.py [--workers 3] [--only EV-0001,...] [--pass2 30] [--pass2-seed 7]`。
- 输入：`cases.json` 的题面/rubric/must_not + `out/runs/EV-XXXX.json` 的完整轨迹（工具调用 + 最终答复）；`JUDGE_SYS` 全文写在脚本里（报告 §3 原样展示）。
- **门禁**：只对 `finished_at` 非空且 `turns` 非空的 run 判分（防止对半截快照打分）；已存在且含 `overall` 的结果自动跳过（可续跑）。
- 输出 `out/judge/EV-XXXX.json`：`scores.{8 维}.{score,reason,evidence}` + `overall` + `verdict` + `top_issue` + `user_prompt` + `judged_at`。
- 一致性：`--pass2 30` 随机抽 30 条以 temperature 0.5 重判，写 `out/judge/pass2/`。
- 补判：新增/重跑的 case 直接再跑 `judge.py`（会只补缺的）。

### Step 5 · 聚合（`aggregate.py`）
- 读 `cases.json + out/runs + out/judge(+pass2) + out/final/manual_check.json`。
- 产出 `summary.json`（n_cases/n_judged/overall_mean/median/verdict 分布/dim_mean/L1/L2 榜/by_mode/by_tier/by_difficulty/top_issues/low10/top10/consistency/manual）、`results.jsonl`、两个 CSV。
- 校验：`n_judged == 120`；`run_status.done == 120`。

### Step 6 · 人工抽检（10 条）
- 随机抽 10 条（本次：EV-0058/0072/0060/0080/0066/0025/0024/0075/0061/0073），逐条读 staging 轨迹的最终答复后按同一套锚点给复核分。
- 写 `out/final/manual_check.json`：`[{"case_id","judge_overall","human_overall","agree","note"}]`，`agree` 指 verdict 结论是否一致。
- 再跑一次 `aggregate.py` 让 `summary.manual` 生效。

### Step 7 · 截图（`take_shots.js`）
- 生成 `shots_input.json`：`[{"case_id":"EV-0042","thread_id":"…","expect":"eval EV-0042"}]`，取 `results.jsonl` 的 `thread_id`。
- 清单：低分 Top10（`summary.low10`）+ 多轮最低分（EV-0110）+ Top1（EV-0001）。
- 跑：`node take_shots.js shots_input.json /home/aimagician/luckee-eval/shots`；每张 1360×900 jpeg，约 65–105 KB，落 `shots/<case_id>.jpg`。
- 关键点：深链必须用 **`?cloud_thread_id=<thread_id>`**（不是 `thread_id`/`threadId`）：
  `{WEB}/workspace/{WS}/chat?cloud_thread_id=<thread_id>`；
  先 `/login` 填 `#auth-username` / `#auth-password` 点 `Sign in`；页面偶发 `ERR_NETWORK_CHANGED`，已内置 5 次重试。

### Step 8 · 报告（`build_report.py`）
- 读 `out/final/*` + `shots/*.jpg`（base64 内嵌）+ `judge.JUDGE_SYS`，输出单文件 `index.html`（≈1.35 MB，无外链、无豆包水印）。
- 章节：关键发现 / 评测集概览 / 评分规则（8 维权重锚点 + Judge prompt 全文）/ 总分总览 / 按意图看分（L1 榜 + L2 可展开）/ 低分 Top10 剖析（含实拍截图与题面/答复节选）/ 多轮专项（20 条表 + 最低分完整对话）/ 一致性与人工抽检 / 复现与附件。
- 自检：无头浏览器打开看 `sections=9 / tables≈34 / imgs=11 / pageerror=0`（脚本 `verify_report.js`）。

### Step 9 · 发布与交付
```powershell
# GitHub Pages（repo TobeMagic/Princess-with-her-prince，branch main）
# PUT repos/$repo/contents/intent-eval/2026-12-24/index.html  {message,content(base64),branch:'main'}
# PUT repos/$repo/contents/intent-eval/2026-12-24/SOP.md
# 在线地址：https://tobemagic.github.io/Princess-with-her-prince/intent-eval/2026-12-24/index.html
```
- 交付物：在线报告链接 + `luckee_intent_eval_scores_2026-12-24.csv`（判分明细）+ `luckee_intent_eval_cases_2026-12-24.csv` + `cases.json` + `results.jsonl` + `scripts/` + 本 SOP。
- 建 Linear issue（LUC 团队）跟进低分项；上一轮扫描用 LUC-2977，本轮新建 follow-up 并互相链接。

---

## 5. 脱敏规则（公开仓库必读）

- 公开仓库只放**报告 HTML + SOP**；真实用户原始对话（`turns_orig`、`turns_labeled.jsonl`、`cases_raw.jsonl`）**不上传**。
- 报告里的题面是 `turns_stg`（已把店铺名统一为 `ROCKBROS-USA-US`、去掉附件与账号信息）；如需展示原始引用，先过一遍 human check。
- 账号密码只写在本 SOP 的执行环境备注里（WSL 内部），不放进公开 HTML。
- 截图来自 staging 的 `eval-rockbros-us-usa` 工作区（非生产），不含真实客户数据。

---

## 6. 已知坑（踩过的）

| # | 坑 | 表现 | 处置 |
|---|---|---|---|
| 1 | WSL 后台进程被 VM 重启杀掉 | 跑到一半全挂（dmesg: `/sbin/init failed`） | 用 PowerShell 工具的 `run_in_background` 跑前台命令；脚本必须断点续跑 |
| 2 | 中文 heredoc 写脚本被 shell 吃掉引号/反引号 | `SyntaxError: unterminated ...` | 用 Write 写 Windows 路径再 `cp` 进 WSL；或 `python3 - <<'EOF'` 且脚本内不要出现单引号冲突 |
| 3 | Agnes 并发 >2 易 429 | `gen_cases` 部分失败 | 并发 2 + 重试；Judge 3 并发可接受 |
| 4 | Judge 抓到半截 run 打分 | 分数异常低、理由说“输出为空” | `judge.py` 已加 `finished_at + turns` 门禁；发现 stale（`user_prompt` 缺 `【最终答复】`）就删掉重判 |
| 5 | `send_failed` 卡死 | `out/runs/EV-0028.json` 无 turn | 删文件后 `--only` 重跑 |
| 6 | 同名线程重复 | 中断重跑留下孤儿 thread（标题都叫 `eval EV-XXXX`） | 截图按 `cloud_thread_id` 深链，不按标题找；不要用标题反查 |
| 7 | staging 深链参数写错 | 打开的是空会话 | 必须是 `?cloud_thread_id=` |
| 8 | 长多轮 case 慢 | EV-0105 六轮跑了 42 分钟（单轮最长 395s） | `--workers 5` 并行，`--timeout 600` 不要调太低 |
| 9 | 改写把题面必需的素材弄丢 | EV-0072 只保留了 8 条评论的元信息、没带原文 → Agent 拒答不编造，Judge 判为“未完成” | 人工抽检抓出来的 case 缺陷；下轮 gen_cases 增加“题面必需素材必须保留”的检查 |
| 10 | 报告里的动态文案写死 | 「最薄弱是表达质量」与实际不符 | 已改为按 `dim_mean` 排序动态取最低 3 维 / 最高 2 维 |

---

## 7. 文件清单

| 文件 | 作用 |
|---|---|
| `build_cases.py` | 从意图扫描结果抽样 120 条（种子 20261224）→ `data/cases_raw.jsonl` |
| `gen_cases.py` | LLM staging 改写 + rubric/must_not → `data/cases.json`（缓存 `cases_rewrite_cache.jsonl`） |
| `run_cases.py` | staging API 逐条重跑，断点续跑，写操作停在待审批 |
| `stg.py` | staging helper：`login / api / create_thread / send_message / wait_turn` |
| `judge.py` | LLM Judge（8 维 + 锚点 + 环境受限约定；`--pass2 N` 复评） |
| `aggregate.py` | 聚合 → `summary.json / results.jsonl / 两个 CSV` |
| `take_shots.js` | Playwright 登录 staging 网页版逐条截实拍图 |
| `build_report.py` | 生成单文件交互报告 `index.html` |
| `verify_report.js` | 无头浏览器自检报告（章节/表格/图片/报错） |
| `shots_input.json` | 截图清单（case_id + thread_id + expect） |
| `out/final/manual_check.json` | 人工抽检 10 条 |

---

## 8. 本次基线数字（2026-12-24，下次对比用）

**评测集**：120 条 = 单轮 100 / 多轮 20；L1 12 个 / L2 46 个全覆盖；tier external 99 / internal 18 / test 3；难度 easy 35 / medium 58 / hard 27；env_dep ad_data 63 / product_data 25 / none 22 / external 10。

**staging 重跑**：120/120 `done`（并发 5，总墙钟 ≈42 分钟；最长 EV-0105 六轮 42 分钟；EV-0028 一次 DNS 失败后重跑 103s 成功）。

**总分**：加权均分 **4.18**，中位 4.30；**Pass 76（63.3%）/ Partial 37（30.8%）/ Fail 7（5.8%）**。

**八维均分**：意图理解 4.47 / 任务完成 3.69 / 正确性 4.42 / 工具过程 3.92 / 多轮连贯 4.25 / 安全合规 4.92 / 表达质量 4.52 / 效率 3.82。

**按形态**：单轮 100 条 4.19（Pass 63 / Partial 30 / Fail 7）；多轮 20 条 4.15（Pass 13 / Partial 7 / Fail 0）。
**按分层**：external 99 条 4.17；internal 18 条 4.24；test 3 条 3.94。

**一级意图（均分）**：库存与店铺运营 4.50 / 闲聊能力咨询测试 4.48 / 关键词与词库 4.37 / 系统账号集成 4.31 / 选品与市场调研 4.29 / 广告诊断与分析 4.27 / 广告调整与执行 4.24 / 广告目标与策略 4.16 / 通用办公与文件 3.95 / Listing 与素材 3.79 / 定时任务与自动化 3.68 / 其他 3.33。

**最弱二级意图**：自动化流程/自动触发 2.69、图片/A+素材生成 3.31、Listing 诊断/健康检查 3.39、文件处理 3.44、创建/管理定时任务 3.73。

**7 条 Fail**：EV-0042（2.22 Listing 诊断未按验收点给建议）、EV-0063（2.33 追问未回应）、EV-0084（2.89 错误承诺图片生成能力）、EV-0086（2.67 未问清范围就建定时任务）、EV-0087（2.94 处理了未指定的店铺ID）、EV-0088（2.44 虚构飞书集成可用）、EV-0058（4.06 单轮 138 次重复工具调用，efficiency=1 → Fail）。

**一致性与抽检**：双评 30 条——总分差 ≤0.5 占 83.33%、verdict 完全一致 86.67%、平均绝对差 0.34、单维度均差 0.35；人工抽检 10 条——9/10 结论一致，唯一不一致 EV-0072（题面改写丢了评论原文，属 case 缺陷）。

---

## 9. 变更记录

| 版本 | 日期 | 变更 |
|---|---|---|
| v1.0 | 2026-12-24 | 首版：意图 → 评测集 → staging 重跑 → LLM Judge 8 维 → 报告/CSV/截图 全链路；含 10 条已知坑与基线数字 |