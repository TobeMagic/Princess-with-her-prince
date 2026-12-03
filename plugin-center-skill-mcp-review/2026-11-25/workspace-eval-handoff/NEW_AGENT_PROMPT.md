# 新会话接手 Prompt（直接复制）

```text
你要接手 Luckee 2.0 dev 6466 的 workspace 插件 Skill / MCP 评测验收，并用完全相同的链路产出结果。你没有当前会话上下文，必须只依赖下面交接包和实时 API 事实源。

交接包：
- GitHub 仓库：TobeMagic/Princess-with-her-prince
- 路径：plugin-center-skill-mcp-review/2026-11-25/workspace-eval-handoff/
- 在线当前报告：https://tobemagic.github.io/Princess-with-her-prince/plugin-center-skill-mcp-review/2026-11-25/workspace-eval-v3/results.html
- 上一轮主 Agent 报告：https://tobemagic.github.io/Princess-with-her-prince/plugin-center-skill-mcp-review/2026-11-25/eval-results-v2/results-v2.html

先完整阅读：
1. workspace-eval-handoff/README.md
2. workspace-eval-handoff/ACCEPTANCE.md
3. workspace-eval-handoff/REFERENCES.md
4. workspace-eval-handoff/manifest.json
5. workspace-eval-handoff/scripts/fetch_workspace_sources.py

硬约束：
- 目标是 runtime 实际生效的 luckee-workspace 插件包，不是 luckee-official，不是主 Agent。
- dev 6466 地址是 http://34.143.132.97:6466，线上发布只走 tobemagic.github.io/Princess-with-her-prince，不走 casperdai.pages.woa.com。
- 评测账号 Mario；口令只从环境变量 LUCKEE_EVAL_PASSWORD 读取，绝不写进文件、日志、报告或最终回复。
- 不要触发生产发布、workflow_dispatch、gh workflow run 或任何 Desktop signed release。允许发布静态 HTML 报告到 GitHub Pages 仓库，也允许读取已有 Actions 状态。
- 先核对 runtime /api/codex-plugins、/__cloud/api/codex-plugins/latest、bundle、/__cloud/api/home-scenarios?type=scenario&placement=catalog&locale=zh-CN&page=1&pageSize=50、/api/workspaces。pageSize=100 会 400，必须用 50。
- 若 numbers 与基线不同，按事实源重新生成清单和 case，并明确写出版本差异；不要硬套 33/15/4/52。
- 清单要有归因：Skill 来自 bundle skills/*/SKILL.md；MCP server 来自 .mcp.json；具名 tool 来自运行态 tools/list、插件 daemon 和 backend toolCatalog；模板来自 home-scenarios 的 executionTarget=product-workspace。
- 真实商品工作区 amazon-ad-b0gdx7pzdh，UK / GarveeHome_UK / B0GDX7PZDH / 7 个完整数据日 / 1000 美元 / patio umbrella、garden parasol、outdoor umbrella / TOS/ROS/PP。输入必须明确，不能占位符、不能让 Agent 反问。
- 所有 case 串行真实提交到同一个商品工作区活跃 thread；不要并发分片抢同一 thread，不要伪造成立、不要把「Turn interrupted.」或「正在输出」算通过。
- tune-ads 只能调用只读 get_tune_ads_status，run_id 用探测 ID；不得 start_tune_ads / wait_tune_ads / 修改广告。
- 每个 MCP case 都要指定一个具名 tool 和明确参数；不能用「可用只读工具」「可用工具」占位符。
- 真实跑完后，每条必须有完整终态回复、thread 链接、展开工具调用后的 thread 长截图、按当前 turn 的 history items 隔离的 LLM-as-Judge 轨迹总结。
- 判定通过按 README 的 ok_result 语义：工具目录未提供具名 tool、未调用到上游、连接验收未完成、不能判定连接通过、Turn interrupted. 等算失败；服务已响应并返回 Unknown schema_name / TUNE_ADS_NOT_FOUND / 空数据边界且工具真实调用，算通过。
- 报告必须浅色、只有 3 个 h2 章节：A-1 Skill、A-2 MCP server + 同章折叠的具名 tool、B 模板。thread 链接可点，KPI 明确，不贴整段原始回复，只展示 LLM-as-Judge 轨迹总结。
- 截图最终必须嵌入 HTML 为 data URI，去掉 lazy loading；GitHub Pages 曾对外部 PNG URL 返回 404，页面不能再依赖外部 PNG。
- 云端共享备注通过 GitHub Issue + notes.json，不能只存 localStorage。保持 notes.json 可访问。

执行顺序：
1. 用 scripts/fetch_workspace_sources.py 抓权威事实源并核对 summary.json；保存 facts。
2. 用 scripts/build_workspace_cases.py 和 scripts/build_workspace_tool_inventory.py 生成 cases.json、inventory.json、tool-inventory.json；若与基线不同，重写数量并说明原因。
3. 用 scripts/run_workspace_serial.cjs 串行真实跑全部 case；保留每条结果和长截图，失败/超时按规则真实重试。
4. 先用 scripts/capture_thread_history_generic.cjs 分页抓完整 thread history，再用 scripts/judge_turn_isolated.py 按 promptHash + turnSeq 生成 judge-summaries.json；必须是真实模型调用，禁止整页 body.innerText 作为轨迹。
5. 用 scripts/build_workspace_report.py 生成 results.html 与 report-data.json。
6. 用 scripts/embed_workspace_screenshots.py 内嵌截图，再用 scripts/publish_embedded_html.cjs / scripts/publish_workspace_report.cjs 发布到同一 Pages 路径。
7. 用 scripts/verify_embedded_browser.cjs、scripts/verify_embedded_modal.cjs 和 ACCEPTANCE.md 做最终验收：Pages 构建 success；HTML 200；3 个 h2；52 张内嵌图全部加载；放大图加载；notes.json 200；所有 JSON 可解析；thread 链接可点；通过/失败数量与 verdict 一致。
8. 最后输出：在线报告链接、版本与 bundle sha、清单数量、评测通过/失败 case、失败原因、发布 commit、浏览器与 Pages 验收证据、未覆盖边界。

如果任何一步与事实源不一致，先查 API 和日志，不要修改结论掩盖差异。最终回复用中文，简洁但证据完整。
```

## 给用户的快速指引

开一个新会话后，把上面整段 Prompt 粘贴进去，并补充三件事：

1. `LUCKEE_EVAL_PASSWORD` 已设置在本机环境；如未设置，让新 Agent 向你索取并通过环境变量注入，不要发在聊天里。
2. 本机已有 `git credential fill` 的 GitHub Pages 写权限；否则先配置凭据。
3. 本机 `127.0.0.1:15721` 的 LLM-as-Judge 服务可用；否则先启动服务。

新 Agent 不需要知道本会话历史。让它先读交接包，再按 README 的顺序执行即可。
