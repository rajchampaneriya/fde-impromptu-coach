"""Behaviour tests for Ennico mode (references/ennico_design.md).

The scenarios live in tests/features/ennico_mode.feature (Gherkin, the readable
spec). Each scenario has exactly one test here, named after it, written Given /
When / Then; TestFeatureFilesStayInSync fails if a scenario has no test or a
test no longer has a scenario. Run from the skill folder:

    python3 -m unittest discover -s scripts/tests -v
"""
from __future__ import annotations

import copy
import datetime as dt
import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path

from test_coach import Home  # noqa: E402  (also puts scripts/ on sys.path)
from test_exec_mode import bank_question, cards, scenario_test_name, scenarios, slides  # noqa: E402

from fdecoach import answers as A  # noqa: E402
from fdecoach import ennico as E  # noqa: E402
from fdecoach import questions as Q  # noqa: E402
from fdecoach.config import DEFAULTS, Paths, load_config, unslop_problems  # noqa: E402
from fdecoach.deck import build_deck  # noqa: E402
from fdecoach.state import History, Runtime  # noqa: E402

SENIOR = ("exec", "account_leader")
SHAPE = "Ask → Fear or passion → Fix → After → Verdict"
TURN_ON = "ennico_mode.enabled=true"


def ennico_ids() -> set:
    return {q["id"] for q in Q.bank()["questions"] if Q.is_ennico(q)}


def thirty_days():
    return [dt.date(2026, 10, 1) + dt.timedelta(days=d) for d in range(30)]


# --------------------------------------------------------------------------- Feature: Ennico slots

class EnnicoSlotsFeature(unittest.TestCase):
    feature = "ennico_mode.feature"

    def setUp(self):
        self.h = None
        self.tmp = Path(tempfile.mkdtemp(prefix="fdecoach-ennico-"))

    def tearDown(self):
        if self.h:
            self.h.cleanup()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_ennico_mode_stays_off_until_the_learner_turns_it_on(self):
        # Given a fresh install
        paths = Paths(self.tmp)
        paths.ensure()
        cfg = load_config(paths)
        self.assertFalse(cfg["ennico_mode"]["enabled"])
        history, runtime = History(paths), Runtime(paths)
        # When thirty days of sets are planned and filled from the bank
        formats, picked = [], []
        for date in thirty_days():
            plan = Q.plan_slots(history, runtime, cfg, date)
            formats += [s.get("format") for s in plan["slots"]]
            picked += Q.pick_from_bank(plan["slots"], history, plan["level"], date)
        # Then no slot asks for the Ennico format
        self.assertNotIn(Q.ENNICO, formats)
        # And no Ennico question is picked
        self.assertEqual([q["id"] for q in picked if Q.is_ennico(q)], [])

    def test_ennico_focus_turns_one_slot_into_an_ennico_slot(self):
        # Given ennico_mode.enabled is true
        self.h = Home()
        self.h.run("config", "--set", TURN_ON, now="2026-10-01T05:00:00")
        log = self.h.dir / "prompts.log"
        # When today's set is planned and written by Claude
        self.h.run("generate", now="2026-10-01T05:30:00", extra={"FAKE_CLAUDE_PROMPT_LOG": str(log)})
        s = self.h.history()["sessions"]["2026-10-01"]
        # Then exactly 1 of 5 questions has the Ennico format
        found = [q for q in s["questions"] if Q.is_ennico(q)]
        self.assertEqual(len(found), 1, [q["format"] for q in s["questions"]])
        self.assertEqual((found[0]["source"], found[0]["framework"]), ("claude", SHAPE))
        # And its listener is not an executive or account leader
        self.assertNotIn(found[0]["audience"], SENIOR)
        self.assertFalse(found[0]["exec"])
        # And the prompt asks Claude for format "ennico" on that slot
        prompt = log.read_text(encoding="utf-8").split("=====")[0]
        slot_line = next(line for line in prompt.splitlines() if line.startswith(f"- slot {found[0]['slot']}: "))
        self.assertIn("format `ennico`", slot_line)
        self.assertIn("not an executive or account leader", slot_line)
        self.assertEqual(prompt.count("format `ennico`:"), 1, "only one slot asks for it")

    def test_ennico_focus_survives_the_offline_fallback(self):
        # Given ennico_mode.enabled is true and Claude is unreachable
        self.h = Home(claude=False)
        self.h.run("config", "--set", TURN_ON, now="2026-10-01T05:00:00")
        # When today's set is built from the question bank
        self.h.run("generate", now="2026-10-01T05:30:00")
        s = self.h.history()["sessions"]["2026-10-01"]
        self.assertEqual(s["source"], "bank")
        # Then exactly 1 of 5 questions is an Ennico question from the bank
        found = [q for q in s["questions"] if Q.is_ennico(q)]
        self.assertEqual(len(found), 1)
        self.assertIn(found[0]["id"], ennico_ids())
        self.assertNotIn(found[0]["audience"], SENIOR)

    def test_a_question_written_in_another_shape_is_rejected(self):
        # Given an Ennico slot
        self.h = Home()
        self.h.run("config", "--set", TURN_ON, now="2026-10-01T05:00:00")
        # When Claude writes that question in another format
        self.h.run("generate", now="2026-10-01T05:30:00", extra={"FAKE_CLAUDE_MODE": "wrong_format"})
        s = self.h.history()["sessions"]["2026-10-01"]
        # Then the question is rejected with the reason
        self.assertTrue(any("an Ennico slot needs format `ennico`" in n for n in s["notes"]), s["notes"])
        # And the slot is filled from the bank with an Ennico question
        found = [q for q in s["questions"] if Q.is_ennico(q)]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["source"], "bank")
        self.assertIn(found[0]["id"], ennico_ids())

    def test_ennico_slides_show_the_shape_and_the_six_checks(self):
        # Given an Ennico question at level 4
        cfg = load_config(Paths(self.tmp / "unused"))
        q = Q._finish(bank_question("INF-22"), "bank")
        q["slot"] = 1
        Q.apply_exec_mode([q], cfg, dt.date(2026, 10, 2))
        self.assertFalse(q["exec"])
        session = {"date": "2026-10-02", "day_number": 3, "level": 4, "questions": [q]}
        # When the deck is built
        pptx, _ = build_deck(session, {"current": 2, "best": 2, "total": 2}, cfg, self.tmp)
        with zipfile.ZipFile(pptx) as z:
            xml = z.read("ppt/slides/slide2.xml").decode()
        # Then the slide shows "Ennico shape: Ask → Fear or passion → Fix → After → Verdict"
        self.assertIn("Ennico shape:", xml)
        self.assertIn(SHAPE, xml)
        self.assertIn('advTm="60000"', xml)
        # And the wrap-up cue reads "Land the verdict"
        self.assertIn("Land the verdict", xml)
        self.assertNotIn("Wrap up", xml)
        # And the speaker notes list the six Ennico checks
        _, notes = slides(str(pptx))[1]
        for check in E.CHECKS:
            self.assertIn("[ ] " + check, notes)

    def test_the_answer_key_adds_the_ennico_answer(self):
        # Given a recorded day with an Ennico slot
        self.h = Home()
        self.h.run("config", "--set", TURN_ON, now="2026-10-01T05:00:00")
        # When the answer key is written
        self.h.run("session", now="2026-10-01T06:00:00", answers="About right")
        s = self.h.history()["sessions"]["2026-10-01"]
        ak = s["answer_key"]
        self.assertEqual(ak["status"], "ready", ak)
        idx = next(i for i, q in enumerate(s["questions"]) if Q.is_ennico(q))
        page = cards(Path(ak["path"]))
        card = page[idx]
        # Then that card shows the Ennico answer tagged Ask, Fear or passion, Fix, After and Verdict
        self.assertIn("The Ennico answer", card)
        for move in E.REQUIRED_MOVES:
            self.assertIn(f'class="chip e-{move}">{E.MOVE_LABELS[move]}</span>', card)
        self.assertIn("When did a late approval last cost your team a weekend?", card)
        # And it lists the six checks to score the take
        self.assertIn("Score your take", card)
        for check in E.CHECKS:
            self.assertIn(check, card)
        # (every other card keeps the exec answer only)
        self.assertTrue(all("The Ennico answer" not in c for i, c in enumerate(page) if i != idx))

    def test_an_ennico_answer_that_skips_the_opening_question_is_rejected(self):
        # Given Claude returns an Ennico answer whose first sentence is not a question
        session = {"questions": [Q._finish(bank_question("TEC-21"), "bank")]}
        raw = {
            "slot": 1,
            "headline": "The pick list catches a wrong shelf before the truck leaves.",
            "answer": [{"move": "headline", "text": "The new pick list catches a wrong shelf before the box is sealed."},
                       {"move": "so_what", "text": "Your team makes the evening truck without late recounts."},
                       {"move": "offer", "text": "Happy to show you the first week's numbers."}],
            "detail": ["It flags a wrong shelf in under a second.", "Your team keeps the final say."],
            "trap": "Explaining the model: she hears a risk to her team, not help.",
            "ennico": [{"move": "question", "text": "Let me tell you about the new pick list."},
                       {"move": "fear", "text": "Your worry is a mis-pick that misses the evening truck."},
                       {"move": "fix", "text": "The list flags a wrong shelf before the box is sealed, and your team keeps "
                                               "the final say."},
                       {"move": "after", "text": "Picture eight o'clock with the truck full and on time, and everyone "
                                                 "heading home."},
                       {"move": "verdict", "text": "Same team, fewer late nights."}],
        }
        # When the answer key is validated
        ok, errors = A.validate([raw], session, DEFAULTS, [1])
        # Then that answer is rejected with the reason
        self.assertEqual(ok, {})
        self.assertIn("must open with a question to the listener", errors[0])
        # (the same answer opening with a real question passes)
        fixed = copy.deepcopy(raw)
        fixed["ennico"][0]["text"] = "When did a mis-pick last cost you the evening truck?"
        ok, errors = A.validate([fixed], session, DEFAULTS, [1])
        self.assertEqual(errors, [])
        self.assertEqual([p["move"] for p in ok[1]["ennico"]], list(E.REQUIRED_MOVES))


# --------------------------------------------------------------------------- the spec and the tests stay together

class TestFeatureFilesStayInSync(unittest.TestCase):
    def test_every_scenario_has_one_test_and_back(self):
        cls = EnnicoSlotsFeature
        wanted = {scenario_test_name(s) for s in scenarios(cls.feature)}
        have = {n for n in dir(cls) if n.startswith("test_")}
        self.assertEqual(wanted - have, set(), f"{cls.feature}: scenarios without a test")
        self.assertEqual(have - wanted, set(), f"{cls.__name__}: tests without a scenario")


class TestEnnicoBank(unittest.TestCase):
    def test_every_competency_but_executive_communication_has_an_ennico_question(self):
        b = Q.bank()
        self.assertEqual(b["frameworks"][Q.ENNICO], SHAPE)
        mine = [q for q in b["questions"] if Q.is_ennico(q)]
        self.assertEqual({q["category"] for q in mine}, set(b["categories"]) - {"exec_comm"})
        for q in mine:
            self.assertNotIn(q["audience"], SENIOR, q["id"])
            self.assertTrue(q["listener"] and q["cares"] and q.get("coach_note"), q["id"])
            self.assertEqual(unslop_problems(" ".join((q["text"], q["coach_note"], q["cares"]))), [], q["id"])
        self.assertGreaterEqual(sum(Q.ENNICO in c["formats"] for c in b["constraints"]), 4)

    def test_ennico_slots_never_take_an_exec_slot(self):
        tmp = Path(tempfile.mkdtemp(prefix="fdecoach-ennico-plan-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        paths = Paths(tmp)
        paths.ensure()
        cfg = load_config(paths)
        cfg["ennico_mode"]["enabled"] = True
        for date in thirty_days():
            plan = Q.plan_slots(History(paths), Runtime(paths), cfg, date)
            marked = [s for s in plan["slots"] if s.get("format") == Q.ENNICO]
            self.assertEqual(len(marked), 1, date)
            self.assertFalse(marked[0].get("audience"), date)

    def test_the_slide_the_notes_and_the_answer_key_share_one_checklist(self):
        self.assertEqual(len(E.CHECKS), 6)
        self.assertEqual(unslop_problems(" ".join(E.CHECKS)), [])
        design = (Path(__file__).resolve().parents[2] / "references" / "ennico_design.md").read_text(encoding="utf-8")
        for check in E.CHECKS:
            self.assertIn(f"| {check.split(':')[0]} |", design, "each check has a row in the rubric table")


if __name__ == "__main__":
    unittest.main()
