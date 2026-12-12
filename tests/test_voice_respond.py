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


if __name__ == "__main__":
    unittest.main()
