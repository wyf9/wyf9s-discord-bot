import unittest
from unittest import mock

import discord

from cogs.voice import VoiceCog


def _make_interaction(*, done: bool) -> mock.Mock:
    interaction = mock.Mock(spec=discord.Interaction)
    interaction.response.is_done.return_value = done
    interaction.response.defer = mock.AsyncMock()
    interaction.edit_original_response = mock.AsyncMock()
    return interaction


class VoiceDeferTest(unittest.IsolatedAsyncioTestCase):
    async def test_defer_keeps_response_public(self):
        interaction = _make_interaction(done=False)

        await VoiceCog._defer_interaction(interaction)

        interaction.response.defer.assert_awaited_once_with()

    async def test_defer_skipped_when_already_responded(self):
        interaction = _make_interaction(done=True)

        await VoiceCog._defer_interaction(interaction)

        interaction.response.defer.assert_not_awaited()


class VoiceRespondTest(unittest.IsolatedAsyncioTestCase):
    async def test_respond_edits_original_response_after_defer(self):
        interaction = _make_interaction(done=True)

        await VoiceCog._respond(interaction, "joined")

        interaction.edit_original_response.assert_awaited_once_with(content="joined")

    async def test_respond_error_edits_then_deletes(self):
        interaction = _make_interaction(done=True)
        message = mock.Mock()
        message.delete = mock.AsyncMock()
        interaction.edit_original_response.return_value = message

        await VoiceCog._respond_error(interaction, "failed")

        message.delete.assert_awaited_once_with(delay=10)


class VoiceReconnectGuardTest(unittest.IsolatedAsyncioTestCase):
    """换频道后, 旧频道的断开事件不应触发重连把 bot 拉回去"""

    def _cog(self) -> VoiceCog:
        bot = mock.Mock()
        bot.config = mock.Mock()
        bot.config.voicechannel.reconnect = True
        bot.config.voicechannel.enabled = True
        bot.audit = None
        bot.lang_store = None
        bot.user = mock.Mock(id=1)
        return VoiceCog(bot)

    def _member(self, guild: mock.Mock) -> mock.Mock:
        member = mock.Mock(spec=discord.Member)
        member.id = 1
        member.guild = guild
        return member

    async def test_moved_to_other_channel_does_not_reconnect(self):
        cog = self._cog()
        guild = mock.Mock()
        guild.id = 10
        guild.voice_client = mock.Mock()
        guild.voice_client.channel = mock.Mock(id=200)
        before = mock.Mock(channel=mock.Mock(id=100, name="old"))
        after = mock.Mock(channel=None)

        with (
            mock.patch.object(
                cog, "_attempt_reconnect", new_callable=mock.AsyncMock
            ) as reconnect,
            mock.patch("asyncio.create_task"),
        ):
            await cog.on_voice_state_update(self._member(guild), before, after)

        reconnect.assert_not_awaited()

    async def test_unexpected_disconnect_still_reconnects(self):
        cog = self._cog()
        guild = mock.Mock()
        guild.id = 10
        guild.voice_client = None
        before = mock.Mock(channel=mock.Mock(id=100, name="old"))
        after = mock.Mock(channel=None)

        with (
            mock.patch.object(
                cog, "_attempt_reconnect", new_callable=mock.AsyncMock
            ) as reconnect,
            mock.patch("asyncio.create_task") as create_task,
        ):
            await cog.on_voice_state_update(self._member(guild), before, after)
            create_task.call_args.args[0].close()

        create_task.assert_called_once()
        reconnect.assert_called_once()


if __name__ == "__main__":
    unittest.main()
