# Emoji Cog

- 文件：`cogs/emoji.py`
- 配置：`emoji.enabled` + `emoji.base_url` / `emoji.max_results`
- 指令：`/e`、`/emoji info`、`/emoji update`
- 限速：全局 `ratelimit`，模块名 `emoji`，指令 `e` / `emoji info` / `emoji update`

## 实现

- `on_ready` 拉取 `base_url/emoji.json`，缓存名称用于搜索 / 自动补全。
- 发送时下载 `base_url/<name>` 并作为文件发送，走顶层 `proxy`。
- `/emoji update` 需要 `u.Permission.ADMIN`，审计 `emoji-update`。
- 交互：`/e` 与 `/emoji update` 先 `defer()`（公开），成功结果编辑原消息；可见性在 defer 时锁定、之后无法更改，因此失败分支不能靠 `followup.send(ephemeral=True)` 变成私密，而是用 `edit_original_response()` 写入错误后延迟删除。

## 注意

- 经用户确认，`/e` 与 tools 模块的 `/random`、`/uuid`、`/to-file` 共四个顶层斜杠指令显式使用全参数装饰器：`@app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)` 与 `@app_commands.allowed_installs(guilds=True, users=True)`；`/e` 保持公开回复，前缀行为不变，不修改命令树默认值。
- 安装类型与使用上下文只能在顶层 Group 设置，不能分别设置子命令，因此不为 `emoji` 组开放用户安装及他人私聊 / 群聊 DM；`/emoji info` 与 `/emoji update` 的元数据保持不变，不据此断言其绝对不可见。

- 远程源不可达时返回明确错误，不要让自动补全抛异常。
- `max_results` 过大会导致 Discord autocomplete 调用失败。
- 新增指令时在 `_check_rate_limit()` 传入 `emoji` 模块与完整指令名。
