"""Behaviour tests for the interview classics layer of Case Drill.

The scenarios live in tests/features/case_classics.feature. Each scenario has exactly one test here,
named after it and written Given / When / Then; test_every_scenario_has_one_test_and_back fails if the
two drift apart. Dry-run like the rest of the suite. Run from the skill folder:

    python3 -m unittest discover -s scripts/tests -p "test_case_classics.py" -v
"""
from __future__ import annotations

import copy
import csv
import datetime as dt
import io
import json
import re
import unittest
from pathlib import Path

from test_case import (CaseHome, FRI, MON, NEXT_MON, NEXT_TUE, SAT, THU, TUE, WED, advances,  # noqa: E402
                       slide_xml, x)

from fdecoach import case_classics, case_deck, case_score  # noqa: E402
from fdecoach.config import load_config, Paths  # noqa: E402

TESTS = Path(__file__).resolve().parent
FEATURE = TESTS / "features" / "case_classics.feature"
SKILL_DIR = TESTS.parents[1]          # fde-impromptu-coach/
REPO = SKILL_DIR.parent               # the clone's root
IN_CLONE = (REPO / "AGENTS.md").is_file() and (SKILL_DIR / "link_skills.sh").is_file()
WEEK3_MON = "2026-11-23"

OPENER_TEXT = ("I lead forward deployed teams that turn messy legacy rules into working AI systems. "
               "Last year my team cut a claims backlog by forty percent in one quarter with the same people. "
               "That record is why this role fits, and I can walk you through the claims story next.")


def scenarios() -> list:
    return re.findall(r"^\s*Scenario: (.+?)\s*$", FEATURE.read_text(encoding="utf-8"), re.MULTILINE)


def scenario_test_name(scenario: str) -> str:
    slug = re.sub(r"['’]", "", scenario.lower())
    return "test_" + re.sub(r"[^a-z0-9]+", "_", slug).strip("_")


def opener_script(opener_text: str = OPENER_TEXT) -> list:
    """A phase 1 session with a 90-second opener (no offset) as [start, end, word]: the opener answer
    from 0:17, a 300-word story from 1:46 with the headline at 1:50, then follow-ups of 20, 30 and 25
    seconds and a question back."""
    out = [[round(17.0 + 0.4 * i, 2), round(17.3 + 0.4 * i, 2), w] for i, w in enumerate(opener_text.split())]
    hook = "Their churn model was accurate and still lost them customers.".split()
    rest = "I recommend we rank every overdue account by recovery".split()
    body = "the pattern holds in every region and every team this quarter".split()
    story = hook + rest
    while len(story) < 300:
        story += body
    for i, w in enumerate(story[:300]):
        s = 106.0 + 0.4 * i
        out.append([round(s, 2), round(s + 0.3, 2), w])

    def answer(start: float, n: int) -> list:
        return [[round(start + 0.5 * j, 2), round(start + 0.5 * j + 0.4, 2), w] for j, w in enumerate((body * 20)[:n])]

    return out + answer(482.0, 40) + answer(557.0, 60) + answer(632.0, 50) + answer(707.0, 10)


def opener_session(classic: int = 1, wording: int = 0, rating=None) -> dict:
    """An injected, recorded session that asked one classic (rating = the learner's blind opener score)."""
    card = case_classics.classic(classic)
    s = {"recorded": True, "kind": "new", "phase": 1, "opener": {
        "classic": classic, "question": card["question"], "text": card["wordings"][wording], "wording": wording,
        "receiver": {"role": "Recruiter", "cares": "fit and a clear story"}, "seconds": 90, "target": ""}}
    if rating is not None:
        s["opener_self"] = {"score": rating, "at": "2026-11-01T08:00:00"}
    return s


class ClassicsHome(CaseHome):
    def __init__(self, claude: bool = True):
        super().__init__(claude=claude, opener=True)

    def inject(self, sessions: dict) -> None:
        data = self.state()
        for date, row in sessions.items():
            data["sessions"][date] = dict(row, date=date)
        path = self.dir / "home" / "state" / "case.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data), encoding="utf-8")

    def library(self, stories: list) -> None:
        path = self.dir / "home" / "case" / "library.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"stories": stories}), encoding="utf-8")

    def config(self, *items: str) -> None:
        args = []
        for item in items:
            args += ["--set", item]
        self.run("config", *args, now="2026-11-01T09:00:00")

    def scorecard(self, day: str) -> str:
        page = self.run("case", "scorecard", "--date", day, now=f"{day}T09:00:00").stdout.strip()
        return Path(page).read_text(encoding="utf-8")


def growth_session(date: str, self_scores: dict, coach_scores: dict) -> dict:
    """A recorded, blind-scored session as the growth layer stores it."""
    dims = ("storytelling", "strategy", "domain", "system_design", "product", "leadership")
    return {"date": date, "recorded": True, "kind": "new", "phase": 1,
            "self": {"scores": {k: self_scores.get(k, 4) for k in dims}},
            "coach": {"scores": {k: coach_scores.get(k, 4) for k in dims}, "fix": "Name the decision first.",
                      "fix_dimension": "strategy", "moves": {k: False for k in case_score.MOVE_KEYS}},
            "case": {"listener": {"role": "CFO", "cares": "cost"}},
            "follow_ups": [{"seat": "listener", "text": "a"}, {"seat": "skeptic", "text": "b"},
                           {"seat": "people", "text": "c"}],
            "analysis": {"status": "done", "metrics": {"freezes": 0, "pressure_filler_delta": 0.4,
                                                       "thinking_time": 3.0, "follow_up_seconds": [20, 30, 40],
                                                       "follow_up_ran_over": [False, False, False]}}}


class CaseClassicsFeature(unittest.TestCase):
    def setUp(self):
        self.h = ClassicsHome(claude=False)

    def tearDown(self):
        self.h.cleanup()

    def claude_home(self) -> ClassicsHome:
        self.h.cleanup()
        self.h = ClassicsHome(claude=True)
        return self.h

    # ------------------------------------------------------------------ the opener on camera

    def test_a_weekday_case_opens_with_one_hidden_classic(self):
        # Given today's case on an opener day
        out = self.h.gen(MON)
        s = self.h.session(MON)
        op = s["opener"]
        # When the deck is built
        xml = slide_xml(out["deck"])
        # Then an opener slide sits after the intro and before the cold brief and the story
        self.assertIn(x(op["text"]), xml[1])
        self.assertIn("OPENER", xml[1])
        self.assertIn("THE STORY", xml[2].upper())
        self.h.set_phase(3)
        cold = slide_xml(self.h.gen(TUE)["deck"])
        self.assertIn("OPENER", cold[1])
        self.assertIn("COLD BRIEF", cold[2].upper())
        self.assertIn("THE STORY", cold[3].upper())
        # And its wording stays off the case card, the problem map, status and history until the day is recorded
        self.assertEqual(out["opener"], "hidden until its slide")
        prep = json.loads(self.h.run("case", "prep", "--no-open", "--json", now=f"{MON}T06:31:00").stdout)
        card = Path(prep["page"]).read_text(encoding="utf-8")
        self.assertIn("interview classic", card)
        status = self.h.run("case", "status", "--json", now=f"{MON}T06:35:00").stdout
        history = self.h.run("case", "history", "--json", now=f"{MON}T06:35:00").stdout
        diagram = Path(prep["diagram"]).read_text(encoding="utf-8") if prep.get("diagram") else ""
        for text in (op["text"], op["question"]):
            for where in (json.dumps(out), card, diagram, status, history):
                self.assertNotIn(text, where)
        self.h.record(MON)
        rows = json.loads(self.h.run("case", "history", "--json", now=f"{MON}T08:00:00").stdout)
        mine = next(r for r in rows if r["date"] == MON)
        self.assertEqual(mine["opener"]["question"], op["question"])

    def test_the_first_opener_of_the_week_asks_for_the_positioning_answer(self):
        wordings = case_classics.classic(1)["wordings"]
        # Given the first opener day of a week in any phase
        # When the opener is picked
        picks = [self.h.gen(MON) and self.h.session(MON)["opener"]]
        picks.append(self.h.gen(TUE) and self.h.session(TUE)["opener"])      # Monday was never recorded
        self.h.set_phase(2)
        picks.append(self.h.gen(NEXT_MON) and self.h.session(NEXT_MON)["opener"])
        self.h.set_phase(3)
        picks.append(self.h.gen(WEEK3_MON) and self.h.session(WEEK3_MON)["opener"])
        # Then it is a wording of "Tell us a bit about yourself"
        for op in picks:
            self.assertEqual(op["classic"], 1)
            self.assertEqual(op["question"], "Tell us a bit about yourself.")
            self.assertIn(op["text"], wordings)

    def test_the_other_opener_days_rotate_the_classics_by_due_date(self):
        # Given ratings for past openers (a rating of 1 comes back in 2 days, 4 in 14 and 5 in 30)
        self.h.inject({
            "2026-10-26": opener_session(1), "2026-10-27": opener_session(2, rating=5),
            "2026-10-28": opener_session(3, rating=5), "2026-10-29": opener_session(4, rating=1),
            "2026-11-02": opener_session(1), "2026-11-03": opener_session(5, rating=4),
            "2026-11-04": opener_session(8, rating=4), "2026-11-05": opener_session(9, rating=4),
            MON: opener_session(1, wording=2),
        })
        # When the second opener of the week is picked
        self.h.gen(TUE)
        tue = self.h.session(TUE)["opener"]
        # Then the classic with the earliest next-drill date comes first, from the export's spacing table
        self.assertEqual(tue["classic"], 4)
        self.assertEqual(tue["text"], case_classics.classic(4)["wordings"][1])   # its second time, a new wording
        # And the classic asked yesterday never comes straight back, however due it is
        self.h.inject({TUE: dict(self.h.session(TUE), recorded=True,
                                 opener_self={"score": 1, "at": f"{TUE}T08:00:00"})})
        self.h.gen(WED)
        self.assertEqual(self.h.session(WED)["opener"]["classic"], 5)

    def test_the_receiver_and_the_clock_tighten_with_the_phase(self):
        expected = {1: ("Recruiter", 90), 2: ("Hiring manager", 75), 3: ("VP and Chief Architect", 60)}
        for phase, day in ((1, MON), (2, NEXT_MON), (3, WEEK3_MON)):
            # Given the learner is in phase 1, 2 or 3
            self.h.set_phase(phase)
            # When the opener slide is built
            out = self.h.gen(day)
            op = self.h.session(day)["opener"]
            role, seconds = expected[phase]
            # Then the receiver is a recruiter, a hiring manager, or a VP with a Chief Architect
            self.assertEqual(op["receiver"]["role"], role)
            self.assertIn(x(f"TO THE {role.upper()}"), slide_xml(out["deck"])[1])
            # And the opener runs 90, 75 or 60 seconds
            self.assertEqual(op["seconds"], seconds)
            self.assertEqual(advances(out["deck"])[1], seconds * 1000)

    def test_the_opener_bank_refuses_an_incomplete_probe_card(self):
        # Given assets/opener_bank.json
        data = case_classics.bank()
        # When validate_opener_bank runs
        problems = case_classics.validate_opener_bank()
        # Then every classic has three to five wordings, a shape, a trap and the assets it reads from
        self.assertEqual(problems, [])
        self.assertEqual([c["id"] for c in data["classics"]], list(range(1, 11)))
        for c in data["classics"]:
            self.assertTrue(3 <= len(c["wordings"]) <= 5, c["id"])
            self.assertTrue(c["shape"] and c["trap"] and c["assets"], c["id"])
        broken = copy.deepcopy(data)
        broken["classics"][3].pop("trap")
        broken["classics"][4]["wordings"] = broken["classics"][4]["wordings"][:2]
        broken["classics"][5]["assets"] = ["gut_feeling"]
        broken["classics"][6]["wordings"][0] = "What’s your greatest achievement?"
        found = " | ".join(case_classics.validate_opener_bank(broken))
        for needle in ("classic 4: trap", "classic 5: 3 to 5 wordings", "classic 6: unknown asset gut_feeling",
                       "classic 7: curly quote"):
            self.assertIn(needle, found)

    def test_turning_the_opener_off_keeps_the_old_timeline(self):
        # Given case.opener.enabled is false, and a session recorded before openers existed
        self.h.config("case.opener.enabled=false")
        old = {"story_seconds": 360, "follow_ups": [{}, {}, {}]}
        # When Monday's deck is built and the old session's speaking windows are measured
        out = self.h.gen(MON)
        windows = case_deck.windows(old, load_config(Paths(self.h.dir / "home")))
        # Then neither has an opener slide and the story starts right after the intro
        self.assertNotIn("opener", self.h.session(MON))
        self.assertNotIn("OPENER", slide_xml(out["deck"])[1])
        self.assertIsNone(windows["opener"])
        self.assertEqual(windows["story"][0][0], 15.0)

    def test_asking_for_a_classic_swaps_todays_opener_and_keeps_the_case(self):
        # Given today's unrecorded Monday case
        self.h.gen(MON)
        company = self.h.session(MON)["case"]["company"]
        # When fde-coach case generate --classic 5 runs
        out = self.h.gen(MON, "--classic", "5")
        s = self.h.session(MON)
        # Then the opener asks "Why should we hire you?" and the company is unchanged
        self.assertEqual((s["opener"]["classic"], s["opener"]["question"]), (5, "Why should we hire you?"))
        self.assertEqual(s["case"]["company"], company)
        self.assertIn(x(s["opener"]["text"]), slide_xml(out["deck"])[1])
        refused = self.h.run("case", "generate", "--classic", "6", now=f"{MON}T06:40:00", check=False)
        self.assertEqual(refused.returncode, 2)
        self.assertIn("Friday", refused.stdout)

    def test_a_saturday_redo_repeats_the_days_classic_in_a_new_wording(self):
        # Given the week's weakest case had an opener
        self.h.gen(MON)
        self.h.record(MON, TUE)
        self.h.score(MON, "--self", "2,2,2,2,2,2")
        self.h.score(TUE, "--self", "4,4,4,4,4,4")
        mon = self.h.session(MON)["opener"]
        # When the redo is built
        out = json.loads(self.h.run("case", "redo", now=f"{SAT}T10:05:00").stdout)
        redo = self.h.session(SAT)
        # Then its opener asks the same classic in a wording not used that week
        self.assertEqual((out["redo_of"], redo["kind"]), (MON, "redo"))
        self.assertEqual(redo["opener"]["classic"], mon["classic"])
        self.assertNotEqual(redo["opener"]["text"], mon["text"])
        self.assertIn(redo["opener"]["text"], case_classics.classic(mon["classic"])["wordings"])

    def test_fridays_story_answers_the_weaker_story_question(self):
        # Given a Friday and promoted stories that cover question 6 but not question 7
        self.h.library([{"date": "2026-11-06", "kind": "story", "title": "Your story", "probes": [6, 9],
                         "best_for": "A time your first plan failed", "scores": {
                             "storytelling": 4, "strategy": 4, "domain": 4, "system_design": 4, "product": 4,
                             "leadership": 4}}])
        # When the story is generated
        out = self.h.gen(FRI)
        s = self.h.session(FRI)
        xml = slide_xml(out["deck"])
        # Then the story slide frames the brief as "Greatest professional achievement"
        self.assertEqual(s["story_classic"], 7)
        self.assertIn("What is your greatest professional achievement?", s["case"]["ask"])
        self.assertTrue(any(x("What is your greatest professional achievement?") in sl for sl in xml))
        self.assertNotIn("opener", s)
        # And the question back reads "Do you have any questions for us?"
        self.assertEqual(s["question_back"], "Do you have any questions for us?")
        self.assertTrue(any("Do you have any questions for us?" in sl and "QUESTIONS FOR US" in sl.upper()
                            for sl in xml))

    # ------------------------------------------------------------------ scoring the opener

    def test_the_opener_is_scored_blind_and_apart_from_the_six_dimensions(self):
        # Given a recorded session with a transcript
        h = self.claude_home()
        h.use_whisper()
        env = dict(h.words(opener_script()), FAKE_CLAUDE_OPENER_SCORE="4")
        h.gen(MON)
        h.record(MON, extra=env)
        hidden = json.loads(h.score(MON, "--json").stdout)
        self.assertNotIn("coach", json.dumps(hidden.get("opener") or {}))
        # When the learner scores with --self and --opener
        out = json.loads(h.score(MON, "--self", "3,3,3,3,3,3", "--opener", "2", "--fix", "Answer first.",
                                 "--json").stdout)
        # Then the scorecard shows the opener's score, moves, trap check and model answer only after the blind score
        self.assertEqual((out["opener"]["self"], out["opener"]["coach"], out["opener"]["gap"]), (2, 4, -2))
        page = h.scorecard(MON)
        for needle in ("The opener", "Tell us a bit about yourself.", "Answer first", "Proof with a number",
                       "Trap avoided", "Say it back", "I turn messy legacy rules into working AI systems"):
            self.assertIn(needle, page)
        metrics = h.session(MON)["analysis"]["metrics"]
        self.assertLessEqual(metrics["opener_first_claim"], 10)
        self.assertFalse(metrics["opener_hedged"])
        # And the six dimension scores, trends and phase gates are unchanged
        s = h.session(MON)
        self.assertEqual(s["coach"]["scores"], {k: 3 for k in case_score.DIM_KEYS})
        self.assertEqual(s["coach"]["opener"]["score"], 4)
        report = json.loads(h.run("case", "growth", "--json", now=f"{MON}T09:00:00").stdout)
        dims = {row["key"]: row["value"] for row in report["scoreboard"] if row["key"] in case_score.DIM_KEYS}
        self.assertEqual(set(dims.values()), {3.0})
        # And an opener score given after the coach's is visible is refused: it must be blind
        h.gen(TUE)
        h.record(TUE, extra=h.words(opener_script()))
        h.score(TUE, "--self", "3,3,3,3,3,3")
        late = h.score(TUE, "--opener", "5", check=False)
        self.assertEqual(late.returncode, 2)
        self.assertIn("blind", late.stdout)

    def test_an_opener_move_needs_a_verbatim_quote(self):
        # Given the coach marks an opener move as a hit with a quote that is not in the transcript
        words = [{"s": s, "e": e, "w": w} for s, e, w in opener_script()]
        transcript = {"words": words, "duration": words[-1]["e"]}
        session = {"date": MON, "kind": "new", "phase": 1, "follow_ups": [{}, {}, {}],
                   "opener": opener_session(1)["opener"]}
        real = "I lead forward deployed teams that turn"
        hit = {"hit": True, "quote": real, "at": "0:17"}
        raw = {"opener": {
            "score": 3, "quote": real, "at": "0:17", "feedback": "Put the number in your second sentence, then stop.",
            "moves": {"opener_answer_first": hit, "opener_receiver": hit, "opener_bridge": hit,
                      "opener_proof": {"hit": True, "quote": "we will triple revenue with quantum magic", "at": "0:20"}},
            "trap": {"avoided": True, "quote": "", "at": ""},
            "model_answer": {"headline": "I turn messy rules into working AI systems.",
                             "proof": "My team cut a claims backlog by forty percent.",
                             "bridge": "That is the work this role needs."}}}
        # When the coach JSON is validated
        ok, errors = case_score.validate_coach(raw, session, transcript)
        # Then that move is stored as missing without a retry
        self.assertIsNone(ok["opener"]["moves"]["opener_proof"]["hit"])
        self.assertTrue(ok["opener"]["moves"]["opener_answer_first"]["hit"])
        self.assertFalse([e for e in errors if "opener" in e], errors)

    # ------------------------------------------------------------------ the evidence index

    def test_stories_build_a_coverage_table_of_the_classics(self):
        # Given three promoted Friday stories tagged by the coach
        def story(date, probes, score, label):
            return {"date": date, "kind": "story", "title": "Your story", "brief": "PRIVATE BRIEF " + date,
                    "probes": probes, "best_for": label,
                    "scores": {k: score for k in case_score.DIM_KEYS}}
        self.h.library([story("2026-10-30", [6, 9], 4, "A cutover that failed first"),
                        story("2026-11-06", [6, 7], 3, "The claims backlog I cleared"),
                        story("2026-11-13", [2], 5, "The habit I fixed on camera")])
        # When the growth report runs
        report = json.loads(self.h.run("case", "growth", "--json", now="2026-11-21T09:00:00").stdout)
        text = self.h.run("case", "growth", now="2026-11-21T09:00:00").stdout
        self.h.run("case", "growth", "--open", now="2026-11-21T09:00:00")
        page = (self.h.dir / "home" / "case" / "growth_2026-11-21.html").read_text(encoding="utf-8")
        # Then each of classics 1, 2, 5, 6, 7 and 9 shows its strongest story or "no story yet"
        rows = {row["classic"]: row for row in report["coverage"]}
        self.assertEqual(sorted(rows), [1, 2, 5, 6, 7, 9])
        self.assertIsNone(rows[1]["story"])
        self.assertIsNone(rows[5]["story"])
        self.assertEqual(rows[2]["story"]["date"], "2026-11-13")
        self.assertEqual(rows[6]["story"]["date"], "2026-10-30")       # the stronger of the two
        self.assertEqual(rows[7]["story"]["date"], "2026-11-06")
        self.assertEqual(rows[9]["story"]["best_for"], "A cutover that failed first")
        self.assertIn("no story yet", text)
        self.assertIn("A cutover that failed first", page)
        for where in (json.dumps(report), text, page):
            self.assertNotIn("PRIVATE BRIEF", where)

    def test_a_weakness_answer_is_checked_against_the_growth_data(self):
        # Given four weeks of blind-scored sessions and a strengths and weaknesses opener
        h = self.claude_home()
        h.use_whisper()
        days = ("2026-10-20", "2026-10-22", "2026-10-27", "2026-10-29", "2026-11-03", "2026-11-05", "2026-11-10",
                "2026-11-12")
        h.inject({d: growth_session(d, {"strategy": 5, "leadership": 4}, {"strategy": 2, "leadership": 5})
                  for d in days})
        h.gen(NEXT_TUE, "--classic", "2")
        log = h.dir / "prompts.log"
        # When the coach scores the opener
        h.record(NEXT_TUE, extra=dict(h.words(opener_script()), FAKE_CLAUDE_SELF_MATCH="false",
                                      FAKE_CLAUDE_PROMPT_LOG=str(log)))
        h.score(NEXT_TUE, "--self", "3,3,3,3,3,3", "--opener", "3")
        page = h.scorecard(NEXT_TUE)
        prompt = log.read_text(encoding="utf-8")
        # Then the scorecard puts the weakness the learner named beside the top growth area and its trend
        self.assertIn("# Self-evidence", prompt)
        self.assertIn("Strategy", prompt.split("# Self-evidence", 1)[1].split("\n#", 1)[0])
        self.assertIn("Top growth area", page)
        self.assertIn("Strategy", page)
        self.assertIn("trend steady", page)
        # And a mismatch reads "You named X. Your data shows Y."
        self.assertRegex(page, r"You named [^<]+\. Your data shows [^<]+\.")

    def test_a_self_answer_is_not_checked_before_the_data_is_ready(self):
        # Given fewer than four blind-scored sessions and a strengths and weaknesses opener
        h = self.claude_home()
        h.use_whisper()
        h.inject({d: growth_session(d, {"strategy": 5}, {"strategy": 2}) for d in ("2026-11-03", "2026-11-05")})
        h.gen(NEXT_TUE, "--classic", "2")
        log = h.dir / "prompts.log"
        # When the coach checks the answer against the growth data anyway
        h.record(NEXT_TUE, extra=dict(h.words(opener_script()), FAKE_CLAUDE_SELF_MATCH="false",
                                      FAKE_CLAUDE_PROMPT_LOG=str(log)))
        h.score(NEXT_TUE, "--self", "3,3,3,3,3,3", "--opener", "3")
        prompt = log.read_text(encoding="utf-8").split("# Self-evidence", 1)[1].split("\n#", 1)[0]
        self.assertIn("Set calibrated_self to null and leave out self_check", prompt)
        self.assertNotIn("write `self_check`", prompt)
        # Then calibrated self is kept as not applicable and no self-check is stored
        day = dt.date.fromisoformat(NEXT_TUE)
        coach = json.loads(case_score.coach_path(Paths(h.dir / "home"), day).read_text(encoding="utf-8"))
        self.assertIsNone(coach["opener"]["moves"]["calibrated_self"]["hit"])
        self.assertNotIn("self_check", coach["opener"])
        self.assertEqual(h.session(NEXT_TUE)["analysis"]["coach"], "ready")
        self.assertIsNone(h.session(NEXT_TUE)["coach"]["opener"]["self_match"])
        # And the scorecard says there are not enough blind-scored sessions yet
        page = h.scorecard(NEXT_TUE)
        self.assertIn("not enough blind-scored sessions yet", page)
        self.assertNotIn("You named", page)

    def test_an_answer_that_strays_from_the_positioning_line_is_named(self):
        # Given case.positioning is set and a why should we hire you opener
        h = self.claude_home()
        h.use_whisper()
        line = "I turn legacy business rules into working AI systems for operations teams."
        h.config(f"case.positioning={line}")
        h.gen(MON, "--classic", "5")
        log = h.dir / "prompts.log"
        # When the coach scores the opener
        h.record(MON, extra=dict(h.words(opener_script()), FAKE_CLAUDE_POSITIONING="strays",
                                 FAKE_CLAUDE_PROMPT_LOG=str(log)))
        h.score(MON, "--self", "3,3,3,3,3,3", "--opener", "3")
        page = h.scorecard(MON)
        # Then the scorecard says whether the answer agrees with the line
        prompt = log.read_text(encoding="utf-8")
        self.assertIn("# The learner's positioning line", prompt)
        self.assertIn(line, prompt)
        self.assertIn("Positioning line", page)
        self.assertIn("strays from it", page)

    # ------------------------------------------------------------------ export, privacy, recitation

    def test_openers_feed_the_trackers_motivation_fit_rows(self):
        # Given recorded openers since a date
        h = self.claude_home()
        for day, rating in ((MON, "4"), (TUE, "3"), (NEXT_MON, "2")):
            h.gen(day)
            h.record(day)
            h.score(day, "--self", "3,3,3,3,3,3", "--opener", rating)
        mon, nxt = h.session(MON)["opener"], h.session(NEXT_MON)["opener"]
        self.assertEqual((mon["classic"], nxt["classic"]), (1, 1))
        self.assertNotEqual(mon["text"], nxt["text"])
        # When fde-coach case export runs
        text = h.run("case", "export", "--since", MON, now=f"{NEXT_MON}T09:00:00").stdout
        rows = [r for r in csv.DictReader(io.StringIO(text)) if r["Category"] == "Motivation & fit"]
        # Then each classic is one Questions row in Motivation & fit, merged across wordings, with the better answer
        # headline first
        self.assertEqual(len(rows), 2)
        about = next(r for r in rows if r["Question"] == "Tell us a bit about yourself.")
        self.assertEqual((about["Times asked"], about["My rating (1-5)"], about["Last drilled"]), ("2", "2", NEXT_MON))
        self.assertTrue(about["Better answer (headline first)"].startswith(
            "I turn messy legacy rules into working AI systems"))
        self.assertNotIn(nxt["text"], [r["Question"] for r in rows])

    def test_private_names_in_an_opener_are_flagged_and_redacted(self):
        # Given case.private_names holds an employer's name
        h = self.claude_home()
        h.use_whisper()
        h.config('case.private_names=["Globex"]')
        h.gen(MON)
        log = h.dir / "prompts.log"
        # When an opener transcript says it
        h.record(MON, extra=dict(h.words(opener_script("At Globex I lead forward deployed teams. " + OPENER_TEXT)),
                                 FAKE_CLAUDE_PROMPT_LOG=str(log)))
        out = json.loads(h.score(MON, "--skip-self", "--json").stdout)
        # Then the scorecard flags it and the coach sees [name]
        prompt = log.read_text(encoding="utf-8")
        self.assertNotIn("Globex", prompt)
        self.assertIn("At [name] I lead", prompt)
        self.assertTrue(any("Globex" in flag for flag in out["name_check"]), out["name_check"])

    def test_a_recited_opener_is_flagged(self):
        # Given two recorded answers to the same classic
        self.h.use_whisper()
        env = self.h.words(opener_script())
        self.h.gen(MON)
        self.h.record(MON, extra=env)
        self.h.gen(NEXT_MON)
        self.assertEqual(self.h.session(NEXT_MON)["opener"]["classic"], self.h.session(MON)["opener"]["classic"])
        # When the second repeats more than 40% of the first's four-word phrases after its first sentence
        self.h.record(NEXT_MON, extra=env)
        self.h.score(NEXT_MON, "--skip-self")
        page = self.h.scorecard(NEXT_MON)
        # Then the scorecard flags self read-back
        self.assertIsNone(self.h.session(MON)["analysis"]["metrics"]["self_readback"])
        self.assertGreater(self.h.session(NEXT_MON)["analysis"]["metrics"]["self_readback"], 40)
        self.assertIn("Self read-back", page)
        # And a stable first sentence alone is allowed: the positioning line may repeat
        first = OPENER_TEXT.split(". ")[0] + "."
        fresh = first + " This quarter we shipped a pricing engine that customers now trust every single day."
        to_words = lambda text: [{"w": w, "s": 0.0, "e": 0.0} for w in text.split()]   # noqa: E731
        self.assertEqual(case_classics.self_readback(to_words(OPENER_TEXT), to_words(fresh)), 0.0)

    # ------------------------------------------------------------------ the skill

    @unittest.skipUnless(IN_CLONE, "needs a clone of the repo (the deployed copy has no skills/ or AGENTS.md)")
    def test_the_case_skill_routes_the_classics(self):
        import fde_coach
        from test_skill_routing import fde_coach_commands
        # Given the case skill
        text = (REPO / "skills" / "case" / "SKILL.md").read_text(encoding="utf-8")
        commands = {tuple(argv) for _, argv in fde_coach_commands(text)}
        # When the learner asks to practise a classic, set a positioning line or see story coverage
        expected = {("case", "generate", "--classic", "1"), ("config", "--set", "case.positioning=..."),
                    ("case", "growth", "--json")}
        parser = fde_coach.build_parser()
        for command in expected:
            parser.parse_args(list(command))
        # Then the skill runs fde-coach case generate --classic, fde-coach config --set or fde-coach case growth --json
        self.assertTrue(expected.issubset(commands), commands)
        lowered = text.lower()
        for needle in ("interview classic", "tell me about yourself", "positioning line", "story coverage"):
            self.assertIn(needle, lowered)
        hidden_rule = next(line for line in text.splitlines() if "**Keep the follow-ups hidden.**" in line)
        self.assertIn("opener", hidden_rule)
        self.assertIn("--opener", text)
        agents = (REPO / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("classic <n>", agents)
        self.assertIn("`fde-coach case generate --classic 1`", agents)

    def test_every_scenario_has_one_test_and_back(self):
        wanted = {scenario_test_name(s) for s in scenarios()} | {"test_every_scenario_has_one_test_and_back"}
        have = {n for n in dir(self) if n.startswith("test_")}
        self.assertEqual(wanted - have, set(), "scenarios without a test")
        self.assertEqual(have - wanted, set(), "tests without a scenario")


if __name__ == "__main__":
    unittest.main()
