from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock

from PIL import Image

from jolly.config import load_settings
from jolly.discord_app import GuessModal, JollyBot, PlayView
from jolly.game import Game
from jolly.heat import HeatEngine
from jolly.presentation import board_csv, panel_embed, yesterday_embed
from jolly.store import Store


class Interaction:
    def __init__(self, guild=100, user=200, request=1000, admin=False):
        self.guild_id=guild
        self.user=SimpleNamespace(id=user,display_name="Player")
        self.id=request
        self.permissions=SimpleNamespace(manage_guild=admin)
        self.done=False
        self.response=SimpleNamespace(
            is_done=lambda:self.done, send_message=AsyncMock(),
            defer=AsyncMock(side_effect=self._defer), send_modal=AsyncMock())
        self.followup=SimpleNamespace(send=AsyncMock())

    async def _defer(self,**kwargs):
        self.done=True


class AdapterTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp=TemporaryDirectory()
        self.settings=replace(load_settings(require_token=False),guild_id=100,database=Path(self.temp.name)/"game.sqlite3",chat_cooldown=1)
        self.now=self.settings.season.midnight(self.settings.season.start)+timedelta(hours=12)
        self.game=Game(self.settings.season,HeatEngine(),Store(self.settings.database),clock=lambda:self.now,cooldown=0)
        self.app=JollyBot(self.settings,self.game)
        self.app._connection.user=SimpleNamespace(id=999)
        self.channel=SimpleNamespace(id=self.settings.game_channel_id,guild=SimpleNamespace(id=100))
        self.sent=[]
        self.messages={}

        async def send(**kwargs):
            message=SimpleNamespace(id=100+len(self.sent),author=SimpleNamespace(id=999),embeds=kwargs.get("embeds",[]),edit=AsyncMock())
            self.messages[message.id]=message
            self.sent.append(kwargs)
            return message

        async def fetch(message_id):
            return self.messages[message_id]

        async def history(limit):
            for message in reversed(list(self.messages.values())):
                yield message

        self.channel.send=AsyncMock(side_effect=send)
        self.channel.fetch_message=AsyncMock(side_effect=fetch)
        self.channel.history=history
        self.app._channel=AsyncMock(return_value=self.channel)

    async def asyncTearDown(self):
        await self.app.close()
        self.temp.cleanup()

    def history(self,user=200,day=1):
        return self.game.store.history(self.game.season.event_id,100,user,day)

    async def test_commands_register_without_connecting(self):
        names={c.name for c in self.app.tree.get_commands()}
        self.assertTrue({"guess","play","hint","jollyscore","leaderboard","share","yesterday","jolly","jollyart","jollyadmin"}<=names)
        self.assertTrue(self.app.tree.get_command("guess").guild_only)
        for command in self.app.tree.get_commands():
            self.assertLess(len(str(command.to_dict(self.app.tree))),8000)

    async def test_guess_option_has_no_answer_choices_or_autocomplete(self):
        param=self.app.tree.get_command("guess").parameters[0]
        self.assertFalse(param.choices)
        self.assertFalse(param.autocomplete)

    async def test_persistent_buttons_have_stable_ids(self):
        view=PlayView(self.app)
        self.assertTrue(view.is_persistent())
        self.assertEqual(len(view.children),5)
        self.assertEqual(len({b.custom_id for b in view.children}),5)

    async def test_form_pins_expected_day(self):
        i=Interaction()
        await self.app.open_form(i)
        form=i.response.send_modal.call_args.args[0]
        self.assertIsInstance(form,GuessModal)
        self.assertEqual(form.day,1)
        self.assertEqual(form.word.max_length,64)

    async def test_private_submit_defers_and_replies_ephemerally(self):
        i=Interaction()
        await self.app.guess(i,"holly")
        self.assertTrue(i.response.defer.call_args.kwargs["ephemeral"])
        self.assertTrue(i.followup.send.call_args.kwargs["ephemeral"])
        self.assertEqual(len(self.history()),1)

    async def test_success_reply_attaches_real_gif(self):
        i=Interaction()
        await self.app.guess(i,"mistletoe")
        kwargs=i.followup.send.call_args.kwargs
        self.assertEqual(kwargs["file"].filename,"guessathon_win.gif")
        self.assertTrue(kwargs["embed"].image.url.startswith("attachment://"))
        kwargs["file"].close()

    async def test_invalid_submit_replies_without_record(self):
        i=Interaction()
        await self.app.guess(i,"@everyone")
        self.assertIn("No guess was used",i.followup.send.call_args.kwargs["content"])
        self.assertEqual(self.history(),[])

    async def test_dm_guess_denied(self):
        i=Interaction(guild=None)
        await self.app.guess(i,"mistletoe")
        self.assertFalse(i.response.defer.called)
        self.assertEqual(self.history(),[])

    async def test_wrong_guild_denied(self):
        i=Interaction(guild=101)
        await self.app.guess(i,"mistletoe")
        self.assertFalse(i.response.defer.called)

    async def test_uncached_game_channel_can_resolve_guild_for_global_commands(self):
        self.app.game_guild_id=None
        i=Interaction()
        self.assertTrue(await self.app.guard(i))
        self.assertEqual(self.app.game_guild_id,100)

    async def test_modal_from_yesterday_cannot_spend_today_guess(self):
        self.now+=timedelta(days=1)
        i=Interaction()
        await self.app.guess(i,"gingerbread",expected_day=1)
        self.assertIn("fresh form",i.followup.send.call_args.kwargs["content"])
        self.assertEqual(self.history(day=2),[])

    async def test_non_admin_cannot_preview_answers(self):
        command=self.app.tree.get_command("jollyadmin").get_command("preview")
        i=Interaction(admin=False)
        await command.callback(i,1,"holly")
        content=i.response.send_message.call_args.kwargs["content"]
        self.assertIn("Manage Server",content)
        self.assertNotIn("mistletoe",content)

    async def test_admin_preview_is_private_and_never_scores(self):
        command=self.app.tree.get_command("jollyadmin").get_command("preview")
        i=Interaction(admin=True)
        await command.callback(i,1,"holly")
        kwargs=i.response.send_message.call_args.kwargs
        self.assertTrue(kwargs["ephemeral"])
        self.assertIn("mistletoe",kwargs["content"])
        self.assertEqual(self.history(),[])

    async def test_admin_cannot_force_early_public_reveal(self):
        i=Interaction(admin=True)
        await self.app.show_board(i,export=True)
        self.assertIn("sealed",i.response.send_message.call_args.kwargs["content"])
        self.assertNotIn("file",i.response.send_message.call_args.kwargs)

    async def test_share_is_private_and_has_no_answer(self):
        self.game.submit(guild=100,user=200,name="Player",text="holly",request_id="share")
        i=Interaction()
        await self.app.show_share(i)
        kwargs=i.response.send_message.call_args.kwargs
        self.assertTrue(kwargs["ephemeral"])
        self.assertNotIn("holly",kwargs["content"])
        self.assertNotIn("mistletoe",kwargs["content"])

    async def test_raw_chat_and_original_keywords_never_affect_game(self):
        destination=SimpleNamespace(id=300,send=AsyncMock())
        for index,text in enumerate(["jolly","help","rudolph","mistletoe","🎄","!guess mistletoe","jolly secret","!jollyart","!advent","!jollyscore"]):
            message=SimpleNamespace(author=SimpleNamespace(id=200+index,bot=False),guild=SimpleNamespace(id=100),channel=destination,content=text,add_reaction=AsyncMock())
            await self.app.on_message(message)
        self.assertEqual(self.game.store.activity(self.game.season.event_id,100,1)["attempts"],0)
        self.assertEqual(self.game.store.board(self.game.season.event_id,100),[])

    async def test_bot_messages_are_ignored(self):
        destination=SimpleNamespace(id=300,send=AsyncMock())
        message=SimpleNamespace(author=SimpleNamespace(id=200,bot=True),channel=destination,content="jolly")
        await self.app.on_message(message)
        destination.send.assert_not_called()

    async def test_casual_help_does_not_trigger_on_substrings(self):
        destination=SimpleNamespace(id=300,send=AsyncMock())
        message=SimpleNamespace(author=SimpleNamespace(id=200,bot=False),guild=SimpleNamespace(id=100),channel=destination,content="this is helpful",add_reaction=AsyncMock())
        await self.app.on_message(message)
        destination.send.assert_not_called()

    async def test_no_startup_or_daily_post_before_event(self):
        self.now-=timedelta(days=1)
        await self.app.publish_current()
        self.channel.send.assert_not_called()

    async def test_daily_scheduler_posts_once_and_updates_existing(self):
        await self.app.publish_current()
        await self.app.publish_current()
        self.assertEqual(self.channel.send.call_count,1)
        self.assertEqual(len(self.sent[0]["embeds"]),1)
        self.assertNotIn("mistletoe",str(self.sent[0]["embeds"][0].to_dict()).lower())

    async def test_daily_panel_changes_when_next_hint_unlocks(self):
        self.now=self.game.season.midnight(self.game.season.start)
        await self.app.publish_current()
        self.now+=timedelta(hours=8)
        await self.app.publish_current()
        self.assertTrue(self.messages[100].edit.called)
        self.assertEqual(self.channel.send.call_count,1)

    async def test_missed_days_do_not_spam_backlog(self):
        self.now+=timedelta(days=5)
        await self.app.publish_current()
        self.assertEqual(self.channel.send.call_count,1)
        first=self.sent[0]["embeds"][0]
        self.assertIn("DAY 6/15",first.title)
        self.assertEqual(len(self.sent[0]["embeds"]),2)

    async def test_send_before_crash_is_reconciled_by_marker(self):
        await self.app.publish_current()
        with self.game.store.connection(write=True) as db:
            db.execute("DELETE FROM announcements")
        await self.app.publish_current()
        self.assertEqual(self.channel.send.call_count,1)
        self.assertIsNotNone(self.game.store.announcement(self.game.season.event_id,100,"daily:1"))

    async def test_duplicate_manual_and_scheduled_posts_are_serialized(self):
        import asyncio
        await asyncio.gather(self.app.publish_current(),self.app.publish_current(manual=True),self.app.publish_current())
        self.assertEqual(self.channel.send.call_count,1)

    async def test_christmas_reveal_catches_up_once_after_downtime(self):
        self.game.submit(guild=100,user=200,name="Player",text="mistletoe",request_id="final")
        self.now=self.game.season.midnight(self.game.season.reveal)+timedelta(days=2)
        await self.app.publish_current()
        await self.app.publish_current()
        self.assertEqual(self.channel.send.call_count,1)
        self.assertIn("JOLLY CHRISTMAS BOARD",self.sent[0]["embeds"][0].title)
        self.assertEqual(len(self.sent[0]["files"]),1)

    async def test_scheduler_recovers_from_permissions_failure(self):
        self.app._channel.side_effect=ValueError("Misconfigured channel")
        with self.assertLogs("jolly",level="ERROR"):
            await self.app.season_tick()
        self.app._channel.side_effect=None
        await self.app.season_tick()
        self.assertEqual(self.channel.send.call_count,1)

    async def test_public_embeds_do_not_expose_current_answer(self):
        for day in range(1,16):
            self.now=self.game.season.midnight(self.game.season.date_for(day))+timedelta(hours=20)
            panel=panel_embed(self.game,100)
            self.assertLess(len(panel),6000)
            # The third clue can describe the answer but never includes its exact string.
            answer=self.game.engine.puzzle(day)["answer"]
            self.assertNotIn(answer,str(panel.to_dict()).casefold())

    async def test_yesterday_only_reveals_a_closed_puzzle(self):
        self.assertNotIn("mistletoe",str(yesterday_embed(self.game).to_dict()).casefold())
        self.now+=timedelta(days=1)
        text=str(yesterday_embed(self.game).to_dict()).casefold()
        self.assertIn("mistletoe",text)
        self.assertNotIn("gingerbread",text)

    async def test_csv_export_neutralizes_formula_names(self):
        self.game.submit(guild=100,user=200,name="=HYPERLINK(bad)",text="mistletoe",request_id="csv")
        self.now=self.game.season.midnight(self.game.season.reveal)
        content=board_csv(self.game,100).decode("utf-8-sig")
        self.assertIn("'=HYPERLINK",content)

    async def test_animation_has_multiple_real_frames(self):
        with Image.open(self.settings.winner_gif) as image:
            self.assertEqual(image.format,"GIF")
            self.assertGreater(image.n_frames,1)
            self.assertEqual(image.info["loop"],0)


if __name__ == "__main__":
    unittest.main()
