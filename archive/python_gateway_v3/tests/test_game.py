from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from jolly.config import load_season
from jolly.game import Game
from jolly.heat import HeatEngine, InvalidGuess
from jolly.store import GameError, Store


class Fixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = HeatEngine()
        cls.season = load_season()

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "game.sqlite3"
        self.store = Store(self.path)
        self.now = self.season.midnight(self.season.start) + timedelta(hours=12)
        self.game = Game(self.season, self.engine, self.store, clock=lambda: self.now, cooldown=0)
        self.counter = 0

    def submit(self, word, *, guild=100, user=200, day=None, request=None, name="Player"):
        self.counter += 1
        return self.game.submit(guild=guild, user=user, name=name, text=word,
            request_id=request or f"test-{self.counter}", expected_day=day)

    def expect_error(self, code, word, **kwargs):
        with self.assertRaises(GameError) as context:
            self.submit(word, **kwargs)
        self.assertEqual(context.exception.code, code)

    def history(self, guild=100, user=200, day=1):
        return self.store.history(self.season.event_id, guild, user, day)


class HeatTests(Fixture):
    def test_all_fifteen_answers_and_aliases(self):
        for p in self.engine.puzzles:
            for answer in [p["answer"], *p["aliases"]]:
                with self.subTest(day=p["day"], alias=answer):
                    result = self.engine.evaluate(p["day"], answer)
                    self.assertTrue(result.solved)
                    self.assertEqual(result.percent, 100)

    def test_exact_heat_table(self):
        self.assertEqual(set(self.engine.feedback), {str(i) for i in range(1,101)})
        self.assertEqual(len(set(self.engine.feedback.values())), 100)
        self.assertIn("HOT HOT HOT", self.engine.feedback["100"])

    def test_neighbors_never_accidentally_win(self):
        for p in self.engine.puzzles:
            for word, heat in p["neighbors"].items():
                with self.subTest(day=p["day"], word=word):
                    result = self.engine.evaluate(p["day"], word)
                    self.assertFalse(result.solved)
                    self.assertEqual(result.percent, heat)

    def test_semantics_are_not_just_spelling(self):
        for day, close, far in [(1,"holly","laptop"), (2,"cookie","truck"), (3,"deer","pizza"),
                (4,"sock","ocean"), (5,"ice crystal","guitar"), (6,"ballet","potato"),
                (7,"garland","cat"), (8,"greenery","robot"), (9,"sled","custard"),
                (10,"song","shoe"), (11,"decoration","tea"), (12,"flue","candy"),
                (13,"milk","tinsel"), (14,"peppermint","hearth"), (15,"reindeer","soup")]:
            with self.subTest(day=day):
                self.assertGreater(self.engine.evaluate(day,close).percent, self.engine.evaluate(day,far).percent)

    def test_ontology_handles_words_not_in_curated_neighbors(self):
        self.assertGreater(self.engine.evaluate(3,"mammal").percent, 1)
        self.assertGreater(self.engine.evaluate(10,"violin").percent, 1)
        self.assertGreater(self.engine.evaluate(14,"spearmint").percent, 1)

    def test_plural_neighbors(self):
        self.assertEqual(self.engine.evaluate(2,"cookies").percent, self.engine.evaluate(2,"cookie").percent)

    def test_typo_is_close_but_not_solved(self):
        r = self.engine.evaluate(1,"misteltoe")
        self.assertGreater(r.percent, 60)
        self.assertLess(r.percent, 100)
        self.assertFalse(r.solved)

    def test_case_spacing_articles_accents_and_hyphens(self):
        for value in ["  MISTLETOE!  ", "the mistletoe", "místletoe"]:
            self.assertTrue(self.engine.evaluate(1,value).solved)
        self.assertTrue(self.engine.evaluate(14,"candy-cane").solved)
        self.assertTrue(self.engine.evaluate(15,"SANTA CLAUS!!!").solved)
        self.assertTrue(self.engine.evaluate(15,"St. Nick").solved)

    def test_answer_plus_extra_words_is_not_a_solve(self):
        self.assertFalse(self.engine.evaluate(1,"mistletoe santa").solved)

    def test_unknown_is_still_a_valid_cold_guess(self):
        self.assertEqual(self.engine.evaluate(1,"qzxvbn").percent, 1)

    def test_injection_lists_and_malformed_inputs(self):
        for word in ["", "x", "🎄", "123", "<@123>", "@everyone", "santa,reindeer", "santa;reindeer", "snow/elf", "https://example.com", "a b c d e", "x"*65, "=SUM(A1)"]:
            with self.subTest(word=word), self.assertRaises(InvalidGuess):
                self.engine.evaluate(1,word)

    def test_deterministic(self):
        self.assertEqual(self.engine.evaluate(3,"horse"), self.engine.evaluate(3,"horse"))


class RulesTests(Fixture):
    def test_five_guesses_then_stop(self):
        for word in ["pizza","banana","chair","laptop","ocean"]:
            self.submit(word)
        self.expect_error("limit", "tiger")
        self.assertEqual(len(self.history()), 5)

    def test_daily_reset_at_central_midnight(self):
        for word in ["pizza","banana","chair","laptop","ocean"]:
            self.submit(word)
        self.now = self.season.midnight(self.season.date_for(2))
        r = self.submit("pizza")
        self.assertEqual(r.day, 2)
        self.assertEqual(r.attempts, 1)
        self.assertEqual(len(self.history()), 5)

    def test_no_unused_guesses_carry_over(self):
        self.submit("pizza")
        self.now = self.season.midnight(self.season.date_for(2))
        for word in ["pizza","banana","chair","laptop","ocean"]:
            self.submit(word)
        self.expect_error("limit", "tiger")

    def test_invalid_guess_is_free(self):
        self.expect_error("invalid", "🎅")
        self.assertEqual(self.history(), [])

    def test_duplicate_is_free_even_with_case_punctuation_and_spaces(self):
        self.submit("pine cone")
        self.expect_error("duplicate", "PINE-CONE!")
        self.assertEqual(len(self.history()),1)

    def test_solve_finishes_day_and_bonus_is_once(self):
        r = self.submit("mistletoe")
        self.assertEqual(r.points,1500)
        self.expect_error("solved","holly")
        self.expect_error("duplicate","MISTLETOE!")
        self.assertEqual(self.store.personal(self.season.event_id,100,200)["points"],1500)

    def test_best_only_not_sum_and_worse_guess_does_not_lose_points(self):
        first = self.submit("pizza")
        second = self.submit("holly")
        third = self.submit("banana")
        self.assertEqual(first.points,10)
        self.assertEqual(second.points,940)
        self.assertEqual(second.delta,930)
        self.assertEqual(third.points,940)
        self.assertEqual(third.delta,0)

    def test_correct_guess_after_close_guess_awards_only_difference(self):
        self.submit("holly")
        r = self.submit("mistletoe")
        self.assertEqual(r.points,1500)
        self.assertEqual(r.delta,560)

    def test_event_season_ceiling(self):
        for p in self.engine.puzzles:
            self.now = self.season.midnight(self.season.date_for(p["day"]))
            self.submit(p["answer"])
        totals=self.store.personal(self.season.event_id,100,200)
        self.assertEqual(totals["points"],22500)
        self.assertEqual(totals["solves"],15)

    def test_users_and_guilds_are_independent(self):
        self.submit("holly")
        self.assertEqual(self.submit("holly",user=201).attempts,1)
        self.assertEqual(self.submit("holly",guild=101).attempts,1)
        self.assertEqual(len(self.history()),1)

    def test_request_replay_does_not_charge_again(self):
        first=self.submit("holly", request="same")
        again=self.submit("holly", request="same")
        self.assertTrue(again.replayed)
        self.assertEqual(first.points,again.points)
        self.assertEqual(len(self.history()),1)

    def test_request_id_cannot_be_reused_for_a_different_user(self):
        self.submit("holly",request="same")
        self.expect_error("request","holly",user=201,request="same")

    def test_midnight_invalidates_stale_modal(self):
        self.now=self.season.midnight(self.season.date_for(2))
        self.expect_error("expired","gingerbread",day=1)
        self.assertEqual(self.history(day=2),[])

    def test_cooldown_is_free(self):
        self.game.cooldown=2
        self.submit("holly")
        self.expect_error("cooldown","kiss")
        self.now+=timedelta(seconds=2)
        self.assertEqual(self.submit("kiss").attempts,2)

    def test_pause_survives_restart_and_resume_keeps_attempts(self):
        self.submit("holly")
        self.store.set_paused(self.season.event_id,100,True)
        second=Store(self.path)
        self.assertTrue(second.is_paused(self.season.event_id,100))
        self.expect_error("paused","kiss")
        self.store.set_paused(self.season.event_id,100,False)
        self.assertEqual(self.submit("kiss").attempts,2)

    def test_restart_preserves_progress(self):
        self.submit("holly")
        self.game=Game(self.season,self.engine,Store(self.path),clock=lambda:self.now,cooldown=0)
        self.assertEqual(self.submit("kiss").attempts,2)

    def test_rule_changes_cannot_rewrite_a_live_season(self):
        self.submit("holly")
        with self.assertRaises(ValueError):
            Game(replace(self.season,solve_bonus=1000),self.engine,self.store)

    def test_new_event_starts_clean_without_deleting_history(self):
        self.submit("holly")
        new_season=replace(self.season,event_id="christmas-next")
        Game(new_season,self.engine,self.store)
        self.assertEqual(self.store.personal(new_season.event_id,100,200)["points"],0)
        self.assertEqual(len(self.history()),1)

    def test_backup_contains_committed_progress(self):
        self.submit("holly")
        target=Path(self.temp.name)/"backup.sqlite3"
        self.store.backup(target)
        self.assertEqual(Store(target).personal(self.season.event_id,100,200)["points"],940)
        with self.assertRaises(ValueError):
            self.store.backup(self.path)

    def test_storage_integrity(self):
        self.submit("holly")
        with self.store.connection() as db:
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0],"ok")

    def test_simultaneous_guesses_cannot_exceed_five(self):
        def attempt(index):
            try:
                return self.game.submit(guild=100,user=200,name="Player",text=f"word{chr(97+index)}",request_id=f"parallel-{index}")
            except GameError as exc:
                return exc.code
        with ThreadPoolExecutor(max_workers=12) as pool:
            results=list(pool.map(attempt,range(20)))
        self.assertEqual(sum(not isinstance(r,str) for r in results),5)
        self.assertEqual(results.count("limit"),15)
        self.assertEqual(len(self.history()),5)

    def test_simultaneous_duplicate_only_records_once(self):
        def attempt(index):
            try:
                return self.game.submit(guild=100,user=200,name="Player",text="holly",request_id=f"same-word-{index}")
            except GameError as exc:
                return exc.code
        with ThreadPoolExecutor(max_workers=8) as pool:
            results=list(pool.map(attempt,range(12)))
        self.assertEqual(results.count("duplicate"),11)
        self.assertEqual(len(self.history()),1)


class CalendarAndRevealTests(Fixture):
    def test_opening_boundary(self):
        self.now=self.season.midnight(self.season.start)-timedelta(microseconds=1)
        self.expect_error("not_started","mistletoe")
        self.now+=timedelta(microseconds=1)
        self.assertEqual(self.submit("mistletoe").day,1)

    def test_christmas_midnight_closes_guesses_and_opens_board(self):
        self.now=self.season.midnight(self.season.reveal)-timedelta(microseconds=1)
        self.assertEqual(self.submit("santa").day,15)
        with self.assertRaises(GameError):
            self.game.public_board(100)
        self.now+=timedelta(microseconds=1)
        self.expect_error("closed","santa",user=201)
        self.assertEqual(self.game.public_board(100)[0]["points"],1500)

    def test_utc_is_converted_to_central(self):
        self.now=datetime(2026,12,25,5,59,59,tzinfo=timezone.utc)
        self.assertEqual(self.game.active_day(),15)
        self.assertFalse(self.season.revealed(self.now))
        self.now+=timedelta(seconds=1)
        self.assertTrue(self.season.revealed(self.now))

    def test_no_automatic_new_year_season(self):
        self.now=datetime(2027,12,10,12,tzinfo=self.season.zone)
        self.expect_error("closed","mistletoe")

    def test_naive_clock_rejected(self):
        with self.assertRaises(ValueError):
            self.season.day_at(datetime(2026,12,10))

    def test_hints_unlock_simultaneously_and_are_free(self):
        for hour,count in [(0,1),(7,1),(8,2),(15,2),(16,3),(23,3)]:
            self.now=self.season.midnight(self.season.start)+timedelta(hours=hour)
            self.assertEqual(len(self.game.hints()),count)
        self.assertEqual(self.history(),[])

    def test_share_card_contains_no_words(self):
        self.submit("holly")
        self.submit("mistletoe")
        card=self.game.share(100,200)
        self.assertNotIn("holly",card.casefold())
        self.assertNotIn("mistletoe",card.casefold())
        self.assertIn("🌟",card)

    def test_future_share_is_blocked(self):
        with self.assertRaises(GameError):
            self.game.share(100,200,2)

    def test_board_is_sealed_but_personal_progress_available(self):
        self.submit("holly")
        with self.assertRaises(GameError) as context:
            self.game.public_board(100)
        self.assertEqual(context.exception.code,"sealed")
        self.assertEqual(self.store.personal(self.season.event_id,100,200)["points"],940)

    def test_ties_use_solves_then_fewer_attempts_then_shared_rank(self):
        self.submit("mistletoe",user=201)
        self.submit("mistletoe",user=202)
        self.submit("holly",user=203)
        self.submit("mistletoe",user=203)
        self.now=self.season.midnight(self.season.reveal)
        board=self.game.public_board(100)
        self.assertEqual([x["rank"] for x in board],[1,1,3])

    def test_daily_and_total_aggregate_do_not_mix_guilds(self):
        self.submit("mistletoe",guild=101)
        self.assertEqual(self.store.activity(self.season.event_id,100,1)["players"],0)
        self.assertEqual(self.store.board(self.season.event_id,100),[])


if __name__ == "__main__":
    unittest.main()
