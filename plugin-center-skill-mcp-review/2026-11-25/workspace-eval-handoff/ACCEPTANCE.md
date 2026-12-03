# 验收标准与判定口径

## 1. 事实源验收

- [ ] `runtime-codex-plugins.json` 可读，记录 `contentVersion`、`pinnedContentVersion`、`workspaceEnabled`、`mainAgentEnabled`、插件版本。
- [ ] `latest.json` 有 `sha256`；`bundle.json` 能按 sha 拉到。
- [ ] `scenarios.json` 使用 `pageSize=50`，记录 `data.items` 与 `data.total`。
- [ ] `workspaces.json` 能定位真实商品工作区，记录 `workspaceId`、站点、店铺、ASIN、runtime。
- [ ] `summary.json` 写明 Skill / MCP / product-workspace 模板 / case 的数量；与基线不同必须说明版本漂移。

## 2. 清单验收

- [ ] 每个 Skill 都有源文件归因 `luckee-workspace/skills/<name>/SKILL.md`。
- [ ] 每个 MCP server 都有 `.mcp.json` 归因，且 `route`、`url`、`required` 可读。
- [ ] 每个具名 tool 都有归因：运行态 `tools/list` 或源码常量；不能凭猜生成。
- [ ] 每条模板都有 `home-scenarios` id、title、`executionTarget=product-workspace` 归因。
- [ ] 所有 case 的 Query 输入明确，没有「可用只读工具」「可用工具」「xxx」「请补充」等占位符或反问诱导。

## 3. 真实执行验收

- [ ] 每条 case 都有 `-result.json`、终态回复、`threadUrl`、长截图。
- [ ] 截图展开「执行过程」和工具调用；不是空白页或只有输入框。
- [ ] 同一 workspace active thread 被复用；报告如实写「52 次真实提交复用同一 thread」，不写 52 个独立 thread。
- [ ] `tune-ads` 没有启动/等待工作流；只调用只读 `get_tune_ads_status`。
- [ ] 没有把 `Turn interrupted.`、`正在输出`、排队、短回复算成通过。
- [ ] 超时/失败 case 有重试记录或明确的失败证据。
- [ ] 每个 case 的 Judge 输入与工具列按 `promptHash + turnSeq` 对齐；当前 turn 的 `type=mcp` 数量、`status`、`error` 可回查，不允许整页 `body.innerText` 混入相邻 case。

## 4. 结论验收

通过的条件是：结果 `ok=true`，回复完整，截图存在，且回复没有下列失败语义：

```text
本次连接验收未完成
本次未能完成真实调用
不能判为通过
不能判定连接通过
未找到目标工具
没有工具加载入口
没有可用的工具加载入口
无法真实调用目标服务
尚未调用到上游
未调用到上游
Turn interrupted.
正在输出
```

服务已经响应并返回 `Unknown schema_name`、`TUNE_ADS_NOT_FOUND`、空列表、权限/数据边界，只要具名 tool 真实出现在工具轨迹里且 Agent 写清边界，就算**连接验收通过**。

本轮基线失败 case 固定为：

```text
ws-mcp-lingxing
ws-mcp-luckee-approvals
ws-mcp-luckee-tracking-items
ws-mcp-amazon-product
ws-mcp-sif-mcp
```

失败原因都是当前 Agent 工具目录未提供指定具名 tool，未发生上游调用。若新版本这些工具已挂载并真实调用，可改为通过，但必须提供新的 thread 截图和 `report-data.json` 证据。

## 5. 报告验收

- [ ] 浅色页面，只有 3 个 `h2`。
- [ ] A-2 的具名 tool 清单在 A-2 同章 `<details>` 中，不另起章节。
- [ ] 每条有目标/归因、Query、终态、LLM-as-Judge 总结、工具、thread 长截图；Judge 摘要只描述当前 turn，工具列只列当前 turn 的真实 `mcp` item。
- [ ] thread 链接可点。
- [ ] KPI 与 `report-data.json` 一致。
- [ ] `judge-summaries.json` 是真实模型调用，不是静态模板；每条有 `turnSeq`，输入来自当前 turn 的 `items`，不含整页 `body.innerText`。
- [ ] 没有明文口令、token 或内部凭据。

## 6. 图片与发布验收

- [ ] GitHub Pages workflow 对最终 commit `completed / success`。
- [ ] `results.html` 返回 200。
- [ ] HTML 中 52 个 `<img>` 全为 `data:image/jpeg;base64`，`loading="lazy"` 为 0，外部 PNG 引用为 0。
- [ ] 浏览器实测 `.shot img` 全部 `complete=true && naturalWidth>0`。
- [ ] 点击任意缩略图后，`toastImg` 打开且 `naturalWidth>0`。
- [ ] `notes.json` 返回 200，云端共享备注脚本仍在 HTML 中。
- [ ] 所有 JSON 可解析。
- [ ] 最终 HTML 本地与线上字节数一致或 checksum 可解释。

## 7. 最终输出必须包含

1. 在线报告 URL；
2. runtime pinned 版本、latest pointer、bundle sha；
3. Skill / MCP server / 具名 tool / 模板 / case 数量；
4. 通过数与失败 case 列表；
5. 失败原因和边界；
6. 发布 commit 与 Pages 构建状态；
7. 截图浏览器验收结果；
8. 未覆盖边界与下一次建议。
