# Tools Cog

- 文件：`cogs/tools.py`
- 清理服务：`modules/clear_message.py`
- 配置：`tools.enabled`、`tools.clear_single_delete_max`
- 指令：`random`、`uuid`、`to-file`（所有人）；`delete`、`clear-message`、`move-channel`（Mod）
- 限速：全局 `ratelimit`，模块名 `tools`，指令 `random` / `uuid` / `to-file`

## 关键入口

- `_handle_random` / `_handle_uuid` / `_handle_to_file`
- `_handle_delete`
- `_handle_clear_message`（实际逻辑在 `ClearMessageService`）
- `_handle_move_channel`
- `_check_rate_limit` 统一调用 `u.resolve_rate_limit()`

## 注意

- 经用户确认，`/random`、`/uuid`、`/to-file` 与 emoji 模块的 `/e` 共四个顶层斜杠指令显式使用全参数装饰器：`@app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)` 与 `@app_commands.allowed_installs(guilds=True, users=True)`；不要修改命令树默认值，也不要依赖单一上下文装饰器收窄继承设置。
- 上述支持仅扩展斜杠指令的安装与使用范围，前缀行为不变；`random` / `to-file` 保持公开回复，`uuid` 保持私密回复。其他指令元数据保持不变，不据此断言其绝对不可见。

- `clear-message` 的斜杠参数与前缀 flag 要同步维护（`_parse_flags`）。
- 批量清理不要逐条审计，服务层只写汇总。
- 结果消息带 `[clear-message]` 标记，清理时应跳过，避免误删。
- 斜杠 `clear-message` 用 `defer(ephemeral=True)`：结果含确认按钮且仅供操作者查看，而可见性在 defer 时锁定，若用公开 defer 则后续 `followup.send(ephemeral=True)` 会被忽略、结果对全频道可见。
- 新增指令时接入限速、审计、lang 文案和用户文档。
