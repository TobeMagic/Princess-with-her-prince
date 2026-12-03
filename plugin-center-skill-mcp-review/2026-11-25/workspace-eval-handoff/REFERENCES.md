# 参考链接、版本事实与校验和

## 在线交付

| 用途 | URL |
|---|---|
| 当前 workspace 报告 | https://tobemagic.github.io/Princess-with-her-prince/plugin-center-skill-mcp-review/2026-11-25/workspace-eval-v3/results.html |
| 当前 report-data.json | https://tobemagic.github.io/Princess-with-her-prince/plugin-center-skill-mcp-review/2026-11-25/workspace-eval-v3/report-data.json |
| 当前 inventory.json | https://tobemagic.github.io/Princess-with-her-prince/plugin-center-skill-mcp-review/2026-11-25/workspace-eval-v3/inventory.json |
| 当前 tool-inventory.json | https://tobemagic.github.io/Princess-with-her-prince/plugin-center-skill-mcp-review/2026-11-25/workspace-eval-v3/tool-inventory.json |
| 当前 judge-summaries.json | https://tobemagic.github.io/Princess-with-her-prince/plugin-center-skill-mcp-review/2026-11-25/workspace-eval-v3/judge-summaries.json |
| 当前 screenshot-data-uris.json | https://tobemagic.github.io/Princess-with-her-prince/plugin-center-skill-mcp-review/2026-11-25/workspace-eval-v3/screenshot-data-uris.json |
| 共享 notes.json | https://tobemagic.github.io/Princess-with-her-prince/plugin-center-skill-mcp-review/2026-11-25/notes.json |
| 主 Agent 旧评测 | https://tobemagic.github.io/Princess-with-her-prince/plugin-center-skill-mcp-review/2026-11-25/eval-results-v2/results-v2.html |
| Feishu CLI 评审页样式参考 | https://tobemagic.github.io/Princess-with-her-prince/feishu-cli-bot-runtime/2026-11-25/index.html#decisions |
| 仓库 | https://github.com/TobeMagic/Princess-with-her-prince |

## dev 6466 实时接口

| 事实 | URL |
|---|---|
| runtime 插件状态 | http://34.143.132.97:6466/api/codex-plugins |
| latest pointer | http://34.143.132.97:6466/__cloud/api/codex-plugins/latest |
| bundle | http://34.143.132.97:6466/__cloud/api/codex-plugins/bundles/ad8b41a324c836715c97eefa986c06cb180a0ba4fe93b01b31652df18d4eb868.json |
| versions | http://34.143.132.97:6466/__cloud/api/codex-plugins/versions |
| home-scenarios | http://34.143.132.97:6466/__cloud/api/home-scenarios?type=scenario&placement=catalog&locale=zh-CN&page=1&pageSize=50 |
| workspaces | http://34.143.132.97:6466/api/workspaces |
| workspace MCP | http://34.143.132.97:6466/api/workspaces/amazon-ad-b0gdx7pzdh/mcp-servers |
| agent MCP catalog | http://34.143.132.97:6466/api/workspaces/amazon-ad-b0gdx7pzdh/agents/mcp-catalog |
| thread history | http://34.143.132.97:6466/api/workspaces/amazon-ad-b0gdx7pzdh/agent-threads/1f6920b0-21b4-4297-a13c-d4277fa4b5b3/history?limitTurns=20 |
| workspace chat | http://34.143.132.97:6466/workspace/amazon-ad-b0gdx7pzdh/chat?thread_id=1f6920b0-21b4-4297-a13c-d4277fa4b5b3 |

## 本轮版本事实

- runtime pinned `contentVersion=0.3.14`；`pinnedContentVersion=0.3.14`；`workspaceEnabled=true`。
- latest pointer `contentVersion=0.3.16`，`sha256=ad8b41a324c836715c97eefa986c06cb180a0ba4fe93b01b31652df18d4eb868`。
- 0.3.16 和 0.3.14 的 `luckee-workspace` 版本均为 `0.3.14`。
- 最新 bundle 文件表可解析出 33 个 Skill、15 个 MCP server；home-scenarios 目录 23 条，其中 4 条 `executionTarget=product-workspace`。
- 具名 tool 总数 247：SellerSprite 32、Sorftime 126、SIF 37、skill_to_ui 1、amazon-product 2，以及 local / forwarded server 的 49 个源码常量工具。

## Commit 与 Pages

| commit | 用途 |
|---|---|
| `933e5739e72d3962a211ac6450eee313ab0835b7` | 全量 52 结果、52 PNG、JSON 和未内嵌图片的 HTML 基线发布 |
| `d2a70e201d56bc0fec03066f8e9c309863f04abd` | 首次把 52 张截图改为 data URI 内嵌 |
| `a26f0df203d5e03a906244805ac38dea470efad6` | 去掉 lazy loading；内嵌图片显示版；Pages 构建 success |
| `86577cff5608a7563f80c0570f81f667f4b983b7` | turn 隔离版：52 条 Judge 摘要、工具列与交接脚本修正；当前显示版；Pages 构建 success |

turn 隔离版浏览器结果：`.shot img` 52/52 加载成功，点击放大长图加载成功，requestfailed=0；5 个失败 case 右侧摘要不含相邻 turn 的 SellerSprite / 64 字符 / PDF 日志。

## 本地基线文件 SHA256

| 文件 | bytes | sha256 |
|---|---:|---|
| results.html | 9303894 | `a0bc9b086e2fdc83e0a83142dce79bd4c213852f3a4bfca5dbf3062d96b46f06` |
| report-data.json | 194096 | `a2cc3c9bb692a8f00b71276b7e41b45a2a242b58613d7bbd34c1b8d3f25c4d66` |
| cases.json | 72,605 | `295b9e88a1015f6c9122b06b7eada078334f868fbc0fcca3f8e9f124998f64b8` |
| inventory.json | 9,938 | `f245fc2fbd01c4fbfa06eec9732108ade3241436bdb49995f97d3a10585e4d9d` |
| tool-inventory.json | 68,118 | `a238efe1d58839e484d0470ccb354830934977c5a1d243d139148b3d204ce19a` |
| judge-summaries.json | 46973 | `741a9b4d13d34816cc94c3300a36a50a0219abf6e7bad15a011dea0a81729cef` |
| screenshot-data-uris.json | 4,547,387 | `834f8f433b795388301bfc843208b2095776f6e532b1cb71d2574a03f2c13908` |
| final.json | 11,651 | `d3a7a942cdddc2e566ebfca8c96e0ed7150bb00748a3b7ab990dabc00c080003` |

`manifest.json` 记录交接包所有文件的逐项哈希；新 Agent 在提交前可用它确认自己没有漏文件或改坏基线。

## 用户偏好与边界

- 中文、结论先行、证据驱动；区分「已验证」和「推断」。
- 实际 fix 要区分「已提交」和「线上验证通过」。
- 发布到 `tobemagic.github.io/Princess-with-her-prince`，不要发到 `casperdai.pages.woa.com`。
- 生产 signed release / deploy workflow 不能由 Agent 自行触发；静态报告发布属于本任务授权范围。
- 口令、GitHub token、任何 credential 都不能出现在公开页面、报告、日志或最终回复。
