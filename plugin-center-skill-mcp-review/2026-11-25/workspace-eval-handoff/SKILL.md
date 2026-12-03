---
name: workspace-plugin-eval-handoff
description: 全新上下文 Agent 接手 Luckee 2.0 dev 6466 workspace 插件 Skill / MCP 评测验收时读取。按同一事实源、真实执行链路、结论口径、报告样式和验收标准复现产出；不要依赖聊天历史或猜测。
---

# Workspace 插件评测接手

这是一个文档型 Skill。新 Agent 只需要读取本文件，然后按下列顺序打开在线文档与脚本即可。

## 必读

1. [README.md](https://tobemagic.github.io/Princess-with-her-prince/plugin-center-skill-mcp-review/2026-11-25/workspace-eval-handoff/README.md)：完整评测流程、产出和结论口径。
2. [ACCEPTANCE.md](https://tobemagic.github.io/Princess-with-her-prince/plugin-center-skill-mcp-review/2026-11-25/workspace-eval-handoff/ACCEPTANCE.md)：通过/失败判定与最终验收清单。
3. [REFERENCES.md](https://tobemagic.github.io/Princess-with-her-prince/plugin-center-skill-mcp-review/2026-11-25/workspace-eval-handoff/REFERENCES.md)：在线报告、dev API、commit、校验和、版本事实。
4. [manifest.json](https://tobemagic.github.io/Princess-with-her-prince/plugin-center-skill-mcp-review/2026-11-25/workspace-eval-handoff/manifest.json)：交接包文件哈希。
5. [scripts/fetch_workspace_sources.py](https://tobemagic.github.io/Princess-with-her-prince/plugin-center-skill-mcp-review/2026-11-25/workspace-eval-handoff/scripts/fetch_workspace_sources.py)：权威事实源抓取入口。

## 执行契约

- 严格按 README 的第 4 节执行，按 ACCEPTANCE 做最终验收。
- 先抓实时事实源，再生成 case / tool 清单；数量变化必须解释版本漂移。
- 真实串行跑评测，保留每条终态回复、thread 链接、长截图、LLM-as-Judge 轨迹总结。
- 只有工具真实调用且回复没有「未调用到上游 / 连接验收未完成 / Turn interrupted」等失败语义，才算通过。
- 报告保持浅色三章、A-2 同章折叠具名 tool、截图内嵌 data URI、云端共享备注。
- 发布只到 `tobemagic.github.io/Princess-with-her-prince`；不触发生产 release/deploy workflow。
- 口令只从环境变量读取，禁止写入仓库、日志、报告或回复。

## 最终交付

按 README 第 5 节和 ACCEPTANCE 第 7 节输出：在线报告 URL、版本与 bundle sha、清单数量、通过/失败 case、失败原因、发布 commit、Pages 与浏览器验收证据、未覆盖边界。
