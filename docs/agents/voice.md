# Voice Cog

- 文件：`cogs/voice.py`
- 配置：`voicechannel.*`
- 指令：`/vc join`、`/vc leave`
- 权限：`_voice_permission`（白名单用户 → 服务器白名单 → Mod）
- 限速：`_handle_joinvc` / `_handle_leavevc` 入口调用 `u.check_rate_limit()`，模块名 `voicechannel`，指令 `vc join` / `vc leave`
- 交互：join / leave 在通过前置校验（限速、参数、已在目标频道）后才 `defer()`（非 ephemeral），连接耗时超过 3s 也不会失败。可见性在 defer 时即被锁定、之后不可更改，因此成功结果统一用 `edit_original_response()` 编辑原消息（公开），错误用 `_respond_error()` 编辑后 10s 删除；不要在 defer 后靠 `followup.send(ephemeral=...)` 切换可见性。

## 行为

- join 会 self-deaf + self-mute；已有连接会先断开再移动。
- 断线自动重连，指数退避，上限 `reconnect_max_delay`。
- `persist=true` 的会话写入 `voice.yaml`，重启后恢复。
- `/vc leave` 标记主动离开，不再重连。

## 注意

- DAVE 加密连接失败（4017）要给出明确提示。
- 重连任务要避免重复启动，注意 `_reconnecting` / `_intentional_disconnect` 状态。
- `/vc join` 换频道会先 `disconnect()` 再 `connect()`，前者会触发 `voice_state_update`；除标记 `_intentional_disconnect` 外，`on_voice_state_update` 还会在 bot 已连上其他频道时跳过对旧频道的重连（不依赖事件与 `disconnect()` 返回的先后顺序）。
- 修改连接逻辑后检查 `cog_unload` 是否清理任务。
