import inspect
import unittest
from unittest import mock

import discord

import utils as u


class DeferVisibilityTest(unittest.IsolatedAsyncioTestCase):
    """交互可见性在 defer 时锁定, 之后 followup / edit 的 ephemeral 参数都会被忽略"""

    def test_clear_message_defers_ephemerally(self):
        from cogs.tools import ToolsCog

        # 结果含确认按钮且仅供操作者查看, defer 必须带 ephemeral=True
        callback = ToolsCog.slash_clear_message.callback
        assert callback is not None
        source = inspect.getsource(callback)
        self.assertIn("interaction.response.defer(ephemeral=True)", source)
        self.assertNotIn("interaction.response.defer()\n", source)

    async def test_send_msg_after_defer_cannot_change_visibility(self):
        # send_msg 本身不会把已 defer 的交互改回私密: 它只会走 followup
        interaction = mock.Mock(spec=discord.Interaction)
        interaction.response.is_done.return_value = True
        interaction.followup.send = mock.AsyncMock(return_value=None)

        await u.send_msg(interaction, "hi", ephemeral=True)

        interaction.response.send_message.assert_not_called()
        interaction.followup.send.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
