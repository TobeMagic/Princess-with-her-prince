# Workspace 插件 Skill / MCP 评测验收交接文档

这份文档面向**完全没有上下文的新 Agent**。目标是让它按同一事实源、同一评测链路、同一判定口径和同一发布样式，复现 `luckee-workspace` 插件包在 dev 6466 的评测验收。

## 1. 不可变结论与当前基线

本轮基线是 runtime pinned 的 workspace 插件包 `luckee-workspace 0.3.14`。云端 latest pointer 是 `contentVersion=0.3.16`，但 `/api/codex-plugins` 的 `pinnedContentVersion=0.3.14`，`workspaceEnabled=true`，且 0.3.16 和 0.3.14 的 `luckee-workspace` 版本都是 0.3.14。验收口径按 runtime 实际生效包。

清单数量：

| 类别 | 数量 | 归因 |
|---|---:|---|
| Skill | 33 | bundle `luckee-workspace/skills/<name>/SKILL.md` |
| MCP server | 15 | bundle `luckee-workspace/.mcp.json` |
| 具名 MCP tool | 247 | 运行态 `tools/list` + 插件包 daemon + backend `toolCatalog` 常量 |
| product-workspace 模板 | 4 | `/__cloud/api/home-scenarios` 中 `executionTarget=product-workspace` |
| 评测 case | 52 | 33 Skill + 15 MCP server + 4 模板 |

本轮评测在真实商品工作区 `amazon-ad-b0gdx7pzdh` 上执行：UK 站、店铺 `GarveeHome_UK`、ASIN `B0GDX7PZDH`。所有 52 次真实提交复用同一活跃 thread：`1f6920b0-21b4-4297-a13c-d4277fa4b5b3`。不能声称有 52 个独立 thread。

本轮真实判定：52 条都有 thread 链接、完整终态回复、长截图和 LLM-as-Judge 轨迹总结；**46 条通过，6 条未通过**。6 条未通过都发生在 MCP 连接级 case：

- `ws-mcp-lingxing`
- `ws-mcp-luckee-approvals`
- `ws-mcp-luckee-tracking-items`
- `ws-mcp-amazon-product`
- `ws-mcp-sif-mcp`
- `ws-mcp-sellersprite-mcp`：工具真实出现，但上游返回 `-32000 / SESSION_NOT_FOUND`，额度未取得，不能算连接通过

失败语义是：当前 workspace Agent 的工具目录没有暴露指定具名 tool，也没有加载入口，因此没有发生上游调用。Agent 的终态回复明确写了「本次连接验收未完成 / 不能判定连接通过 / 未调用到上游」。这些边界必须保留为红字失败，不能因「有完整回复和截图」就算通过。

日志复核已确认右侧长摘要存在 turn 串线：报告旧版 Judge 从整页 `traceText` 取最后 40 条工具行，把相邻 turn 的真实日志混进当前 case。当前在线报告的 52 条摘要与工具列已按 `history` 的 `turnSeq` 事件切片重算；上述 5 个失败 case 的当前 turn 只有 `thinking + commentary`，没有 `type=mcp` item。

特殊边界：

- `tune-ads` Skill 与 MCP 都改成只读 `get_tune_ads_status`，`run_id=run_workspace_*_eval_probe`，返回 `TUNE_ADS_NOT_FOUND`。不得启动 `start_tune_ads`、等待 `wait_tune_ads` 或真实广告调整。
- `skill_to_ui.emit_structured_block` 用未知 schema 触发 `Unknown schema_name`，服务已响应，按连接可达计入通过。
- `write-validated-json` 会写 `eval/workspace-mcp-write-validated-json.json`，`luckee_email.create_email` 会创建一条通知草稿；这两项是已授权的评测副作用，不要扩散到生产环境。

## 2. 参考链接

### 在线报告与数据

- 当前在线报告：https://tobemagic.github.io/Princess-with-her-prince/plugin-center-skill-mcp-review/2026-11-25/workspace-eval-v3/results.html
- 当前在线 `report-data.json`：https://tobemagic.github.io/Princess-with-her-prince/plugin-center-skill-mcp-review/2026-11-25/workspace-eval-v3/report-data.json
- 当前在线 `inventory.json`：https://tobemagic.github.io/Princess-with-her-prince/plugin-center-skill-mcp-review/2026-11-25/workspace-eval-v3/inventory.json
- 当前在线 `tool-inventory.json`：https://tobemagic.github.io/Princess-with-her-prince/plugin-center-skill-mcp-review/2026-11-25/workspace-eval-v3/tool-inventory.json
- 当前在线 `judge-summaries.json`：https://tobemagic.github.io/Princess-with-her-prince/plugin-center-skill-mcp-review/2026-11-25/workspace-eval-v3/judge-summaries.json
- 在线共享备注 `notes.json`：https://tobemagic.github.io/Princess-with-her-prince/plugin-center-skill-mcp-review/2026-11-25/notes.json
- 上一轮主 Agent 评测报告：https://tobemagic.github.io/Princess-with-her-prince/plugin-center-skill-mcp-review/2026-11-25/eval-results-v2/results-v2.html
- GitHub Pages 仓库：`TobeMagic/Princess-with-her-prince`
- 本交接包在仓库中的路径：`plugin-center-skill-mcp-review/2026-11-25/workspace-eval-handoff/`

### dev 6466 权威 API

- runtime 插件状态：`http://34.143.132.97:6466/api/codex-plugins`
- 云端 latest pointer：`http://34.143.132.97:6466/__cloud/api/codex-plugins/latest`
- bundle 内容：`http://34.143.132.97:6466/__cloud/api/codex-plugins/bundles/<sha256>.json`
- 版本列表：`http://34.143.132.97:6466/__cloud/api/codex-plugins/versions`
- 系统场景目录：`http://34.143.132.97:6466/__cloud/api/home-scenarios?type=scenario&placement=catalog&locale=zh-CN&page=1&pageSize=50`
- 工作区列表：`http://34.143.132.97:6466/api/workspaces`
- 工作区 MCP server：`http://34.143.132.97:6466/api/workspaces/<workspaceId>/mcp-servers`
- Agent MCP catalog：`http://34.143.132.97:6466/api/workspaces/<workspaceId>/agents/mcp-catalog`
- thread 历史：`http://34.143.132.97:6466/api/workspaces/<workspaceId>/agent-threads/<threadId>/history?limitTurns=20`
- 活跃 thread 页面：`http://34.143.132.97:6466/workspace/amazon-ad-b0gdx7pzdh/chat?thread_id=1f6920b0-21b4-4297-a13c-d4277fa4b5b3`

`__cloud` 路径需要登录 token。登录方式是 `POST /legacy/user/luckee/user/web/user/login.do`，body 为 `{"userName":"Mario","password":md5(<password>)}`，之后把 `data.token` 放到 `Luckee-Authorization` / `x-user-token` / `X-User-Token` / `Authorization: Bearer`。**口令只从环境变量读取，禁止写入仓库、日志、文档或报告。**

`/__cloud/api/home-scenarios` 的 `pageSize=50` 是已验证可用的值；`pageSize=100` 或 `200` 会返回 400。目录共 23 条，其中 4 条 `executionTarget=product-workspace`。

## 3. 交接包文件

```text
workspace-eval-handoff/
├── README.md                         # 本文档
├── NEW_AGENT_PROMPT.md               # 直接复制给全新会话的 Prompt
├── ACCEPTANCE.md                     # 通过/失败与验收清单
├── REFERENCES.md                     # 链接、commit、校验和、数据源速查
├── cases.json                        # 52 条基线 case
├── inventory.json                    # 33 Skill / 15 MCP / 4 模板的归因清单
├── tool-inventory.json               # 15 server / 247 具名 tool 清单
├── judge-summaries.json              # 52 条真实 LLM-as-Judge 轨迹总结
├── report-data.json                  # 最终报告数据、KPI、verdict
├── final.json                        # runner 汇总结果
├── manifest.json                     # 文件哈希
└── scripts/                          # 可复现脚本与历史参考脚本
```

`scripts/` 中一部分是当次原样脚本，保留绝对路径作为历史证据；新 Agent 应以 `scripts/fetch_workspace_sources.py` 为新的通用入口，按 README 传环境变量和目录参数。不要把 `/tmp` 路径当成永久数据源。

## 4. 评测流程

### 4.1 抓权威事实源

先运行 `scripts/fetch_workspace_sources.py`。它会在 `OUT_DIR/facts` 里产出：

- `runtime-codex-plugins.json`：runtime pinned 版本和开关；
- `latest.json` / `bundle.json`：云端 latest pointer 与 bundle 内容；
- `scenarios.json`：云端 home-scenarios；
- `workspaces.json`：工作区列表；
- `summary.json`：33 / 15 / 4 / 52 的数量核对。

如果 `summary.json` 的数量与本轮基线不同，先停下核对版本漂移。不要直接复用 `cases.json` 当作「最新」。若数量一致但 bundle sha 或版本变化，仍要重新生成 cases 和 tool inventory，并在报告中写清新旧差异。

### 4.2 生成评测 case

`scripts/build_workspace_cases.py` 的逻辑：

1. 从 bundle 文件表中取 `luckee-workspace/skills/([^/]+)/SKILL.md`，生成 33 个 Skill case；
2. 从 `luckee-workspace/.mcp.json` 取 15 个 MCP server，生成连接级 case；
3. 从 home-scenarios 过滤 `executionTarget=product-workspace`，生成 4 条模板 case；
4. 所有 case 固定输入：UK、`GarveeHome_UK`、`B0GDX7PZDH`、最近 7 个完整数据日、1000 美元、`patio umbrella` / `garden parasol` / `outdoor umbrella`、TOS/ROS/PP；
5. 明确要求 Agent 直接执行，不反问、不要求上传、不询问确认；
6. 输出 `cases.json` 和 `inventory.json`。

当次最终修正后的 MCP case 还要求每个 server 指定一个**具名 tool 和明确参数**，不能出现「可用只读工具」「可用工具」等占位符。当前基线 `cases.json` 已是修正后的版本，新 Agent 应直接照它生成等价 case。

安全 case 约定：

| server | tool | 参数与边界 |
|---|---|---|
| display-files | `display_files` | `files_to_display` 一条评测记录 |
| write-validated-json | `write_validated_json` | `output_path=eval/workspace-mcp-write-validated-json.json`，固定 payload 和 inline schema |
| lingxing | `list_lingxing_accounts` | 无参数；不调用需要 binding id 的写接口 |
| ads-strategy | `get_keyword_library_status` | 只读状态，不启动策略/词库 |
| tune-ads | `get_tune_ads_status` | `run_id=run_workspace_mcp_eval_probe`，不启动/等待工作流 |
| luckee_activity | `get_latest_activity` | 当前 ASIN 与 7 日窗口只读查询 |
| luckee-approvals | `sync_bundle_approvals` | 不存在的 bundle 路径，仅触发结构化错误 |
| luckee_email | `create_email` | 固定 subject/body，收件人由服务默认解析 |
| luckee_scheduled_tasks | `list_scheduled_tasks` | `status=active&page=1&page_size=5` |
| luckee_tracking_items | `list_tracking_items` | 当前 workspace、分页只读查询 |
| skill_to_ui | `emit_structured_block` | `schema_name=workspace_mcp_eval_probe` 和固定 payload |
| amazon-product | `fetch_product` | `asin=B0GDX7PZDH&country=UK&force_fetch=false` |
| sellersprite-mcp | `quota_remaining` | 无参数 |
| sorftime-mcp | `get_time` | 无参数 |
| sif-mcp | `ping` | `returnFields=["pong","timestamp"]` |

### 4.3 生成具名 tool 清单

`scripts/build_workspace_tool_inventory.py` 用以下来源生成 `tool-inventory.json`：

- 运行态 MCP `initialize` + `tools/list`：SellerSprite 32、Sorftime 126、SIF 37、skill_to_ui 1、amazon-product 2；
- workspace 插件包 `bin/luckee-plugin-mcp-daemon.mjs` 与 `bin/local-file-tools.mjs`；
- backend `ads-strategy-mcp`、`tune-ads-mcp`、`activity-mcp`、`approvals`、`email-delivery`、`scheduled-tasks`、`tracking-items`、`lingxing-mcp` 的 toolCatalog 常量；
- 合计 247 个具名 tool，按 server 展示在报告 A-2 的折叠表中。

工具名不能靠猜。若新版本无法读取运行态 `tools/list`，必须在报告里标明「归因来源：源码常量 / 未经过运行态确认」。

### 4.4 真实跑评测

使用 `scripts/run_workspace_serial.cjs`。要点：

- Playwright 登录 `Mario`；口令从 `LUCKEE_EVAL_PASSWORD` 读取；
- 每条 case 打开 workspace 聊天页并提交；
- 串行执行，不允许并发分片抢同一个 active thread；
- 等待终态回复稳定：回复长度至少 220，排除「分析中 / 排队 / Turn interrupted. / 正在输出」等；
- 展开「执行过程」和最多 30 个工具调用；
- 截图时隐藏旧消息，只保留最后 2 条 article，并把聊天容器高度展开；
- 每条产出 `<id>-result.json` 和 `<id>-thread-full.png`；
- `EVAL_SKIP_DONE=1` 可保留有效结果续跑；
- `EVAL_TIMEOUT_MS=420000`、`EVAL_RETRIES=2` 是本轮基线。

当次 `tune-ads` 长流程曾因商品昵称超过 64 字符并启动云端工作流而卡住。现在必须使用只读 `get_tune_ads_status`，不要再调用 `start_tune_ads`。如果必须中断卡住的 turn，可用 `scripts/send_ws_interrupt.cjs` 向 `/agent/ws` 发 `{type:'interrupt'}`，但只应作为恢复手段，不能把「Turn interrupted.」算通过。

### 4.5 生成 LLM-as-Judge 轨迹总结

**必须按当前 turn 的事件切片做 Judge，禁止读取整页 `document.body.innerText` 作为工具轨迹。** 52 条 case 复用同一个 active thread，整页文本会包含历史消息和执行过程面板；旧版 `traceText` 曾把 `violation-detection` 的 SellerSprite `-32602`、`tune-ads` 的 64 字符拒绝、相邻 MCP case 的工具卡混入失败 case 摘要，导致报告右侧出现与本轮无关的长轨迹。

正确链路：

1. 用 `scripts/capture_thread_history_generic.cjs` 分页拉取 `history?limitTurns=20&beforeTurnSeq=...`，保留 `turnSeq / user.content / items / segments`。
2. 用 case 的 `promptHash` 匹配 `md5(user.content)`；同 prompt 有重试时，优先选 `status=complete` 且时间最接近 `-result.json.at` 的 `turnSeq`。保存 `judge-summaries.json` 里的 `turnSeq`、`turnStatus` 和 `source`。
3. `scripts/judge_turn_isolated.py` 只把该 turn 的 `items` 中 `mcp / tool_execution / tool_result / file / commentary / agent_message` 事件和 `-result.json.reply` 交给本地模型；`thinking` 可作诊断但不作为调用证据。
4. endpoint：`http://127.0.0.1:15721/v1/chat/completions`；model：`ttsw-codex-glm-5.3-flash-ioa`；stream：true，拼接 SSE `delta.content`。Prompt 只要求总结：用了什么工具/脚本、什么取数口径、终态是否形成完整结论；不得评价业务效果、不得编造。
5. 输出 `judge-summaries.json` 并记录 `mode=llm-as-judge-turn-isolated`；报告「工具」列也从该 turn 的 `type=mcp` item 生成，不从整页文本正则抓取。

轨迹总结必须来自真实模型调用，不能用静态模板冒充 LLM-as-Judge。`scripts/judge_workspace_results.py` 只保留作历史参考，不可用于新报告。

### 4.6 生成报告

`scripts/build_workspace_report.py` 生成浅色 HTML，硬性结构：

1. `评测 A-1 · 33 个 workspace Skill`
2. `评测 A-2 · 15 个 workspace MCP server / 247 个具名 tool`
3. `评测 B · 4 条 product-workspace 模板`

只允许这三个 `h2` 章节。A-2 的 247 个具名 tool 放在同一章的 `<details>` 折叠表，不新增独立章节。每行展示：评测目标/归因、Query、终态、LLM-as-Judge 轨迹总结、工具、thread 长截图。thread 链接必须可点。KPI 明确展示总数、Skill、MCP、模板、真实完成、可点 thread、LLM 轨迹总结、具名 tool。

判定 `ok_result` 的规则：

- `-result.json` 存在且 `ok=true`；
- `reply` 非空；
- `shot` 对应 PNG 存在；
- 回复不包含失败语义：`本次连接验收未完成`、`本次未能完成真实调用`、`不能判为通过`、`不能判定连接通过`、`未找到目标工具`、`没有工具加载入口`、`没有可用的工具加载入口`、`无法真实调用目标服务`、`尚未调用到上游`、`未调用到上游`、`Turn interrupted.`、`正在输出`；
- 通过显示 `真实完成`，未通过显示 `异常`。

业务空数据不是失败；但「工具目录未提供具名 tool、没有上游调用」必须失败。服务已响应但返回 `Unknown schema_name`、`TUNE_ADS_NOT_FOUND`、空活动列表，只要工具真实调用并写清边界，就算连接验收通过。

### 4.7 发布与图片修复

`scripts/publish_workspace_report.cjs` 把结果、PNG、JSON 和 HTML 发布到 `TobeMagic/Princess-with-her-prince` 的 `plugin-center-skill-mcp-review/2026-11-25/workspace-eval-v3/`。发布用 `git credential fill` 获取 GitHub token 后调 GitHub API；`gh` 不需要，token 不能输出。

本轮发现 GitHub 仓库里 PNG 文件存在且有效，但 Pages 对外访问这些 PNG URL 返回 404。最终修复是 `scripts/embed_workspace_screenshots.py`：把 52 张本地 PNG 压缩成 JPEG data URI，直接替换 HTML 中 `img src` 与 `data-shot`，并去掉 `loading="lazy"`。`scripts/publish_embedded_html.cjs` 只发布 `results.html`、`report-data.json`、`screenshot-data-uris.json`。

最终 HTML 约 9.3 MB，包含 52 个 `data:image/jpeg;base64` 图片，外部 PNG 引用为 0。原始 PNG 仍保留在仓库做证据，但页面不依赖它们。共享备注通过 GitHub Issue + `.github/workflows/aggregate-plugin-review-notes.yml` 汇总到 `notes.json`，页面读取同一个 `notes.json`。

## 5. 验收流程

发布后必须完成 `ACCEPTANCE.md` 的所有检查。最低通过条件：

- GitHub Pages workflow 对最终 commit `success`；
- 在线 `results.html` 返回 200；
- HTML 中恰好 3 个 `h2`，52 个可点 thread 链接；
- 52 个 `<img>` 全部是 `data:image/jpeg;base64`，`loading="lazy"` 为 0，外部 PNG 引用为 0；
- 浏览器实测 `.shot img` 52/52 加载成功，`naturalWidth>0`；点击放大后 `toastImg` 也加载成功；
- `notes.json` 返回 200；
- 本地 52 个 `-result.json`、52 个 `-thread-full.png`、52 条 `judge-summaries.json`；
- `report-data.json` 的 `verdict.evaluated=52`、`verdict.complete=46`、`failedCases` 是上述 6 个 MCP case；
- HTML `badge pass=46`、`badge fail=6`；
- 所有 JSON 可解析；
- 不在公开页面、日志、脚本中写入登录口令或 GitHub token。

若只是复跑新版本，数量可以变化，但必须按同一规则重新计算 `verdict`，并明确写出版本差异、失败 case 与未覆盖边界。

## 6. 新会话如何快速接手

把 `NEW_AGENT_PROMPT.md` 全文复制到一个全新会话，并把以下信息作为最小外部输入提供给它：

1. 交接包 URL 或仓库路径；
2. dev 6466 的评测账号口令，作为环境变量 `LUCKEE_EVAL_PASSWORD`；
3. `TobeMagic/Princess-with-her-prince` 的 GitHub 写权限或已配置好的 `git credential fill`；
4. 本地可用的 Playwright、Python 3.9+、Pillow、Node 24；
5. 若要重跑 LLM-as-Judge，本地 `127.0.0.1:15721` 模型服务可用。

新 Agent 的第一条命令应是读取 `README.md`、`ACCEPTANCE.md`、`manifest.json` 和 `scripts/fetch_workspace_sources.py`，然后运行权威事实源抓取并核对 `summary.json`。不要先读报告 HTML 或截图，避免用旧结论倒推事实源。

## 7. 当前交付的固定证据

- 当前显示 commit：`f002e4ae95e37431c18c0c36f3be6cb6920965b1`（52 条 Judge 摘要按 turn 隔离重算；Pages 构建 success）
- 全量基线发布 commit：`933e5739e72d3962a211ac6450eee313ab0835b7`
- 当前在线 HTML SHA256：`efc41263ebe99157df1527a4b7dd90e78354ee081de1bcb6e93b0d13072a9305`
- 当前 `judge-summaries.json` SHA256：`741a9b4d13d34816cc94c3300a36a50a0219abf6e7bad15a011dea0a81729cef`
- 当前在线 report `verdict`：`52 evaluated / 46 complete / 6 failed`
- 浏览器验收：52/52 缩略图加载成功，0 请求失败；放大长图加载成功。

这些是本轮交付证据，不是未来版本的硬编码结论。新版本应从 API 和 bundle 重新生成所有数量。
