"""Behaviour tests for Case Drill (one analytics or applied-AI case a weekday, on camera).

The scenarios live in tests/features/case.feature. Each scenario has exactly one test here,
named after it and written Given / When / Then; test_every_scenario_has_one_test_and_back fails
if the two drift apart. Dry-run like the rest of the suite: no camera, upload, calendar,
network or transcriber. Run from the skill folder:

    python3 -m unittest discover -s scripts/tests -p "test_case.py" -v
"""
from __future__ import annotations

import csv
import html
import io
import json
import plistlib
import re
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from test_coach import Home  # noqa: E402  (also puts scripts/ on sys.path)

from fdecoach import case  # noqa: E402
from fdecoach.config import CLAUDE_SKILLS, Paths, load_config  # noqa: E402

TESTS = Path(__file__).resolve().parent
FEATURE = TESTS / "features" / "case.feature"
FAKE_WHISPER = TESTS / "fake_whisper.py"
SKILL_DIR = TESTS.parents[1]          # fde-impromptu-coach/
REPO = SKILL_DIR.parent               # the clone's root
IN_CLONE = (REPO / "AGENTS.md").is_file() and (SKILL_DIR / "link_skills.sh").is_file()

MON, TUE, WED, THU, FRI, SAT, SUN = ("2026-11-09", "2026-11-10", "2026-11-11", "2026-11-12", "2026-11-13",
                                     "2026-11-14", "2026-11-15")
NEXT_MON, NEXT_TUE, NEXT_WED, NEXT_FRI = "2026-11-16", "2026-11-17", "2026-11-18", "2026-11-20"
SEEDS = {("financial_services", "Chief Risk Officer"), ("telecom", "VP Customer Operations"), ("healthcare", "CFO"),
         ("retail", "COO"), ("insurance", "Head of Claims"), ("modernization", "CIO"),
         ("manufacturing", "VP Operations"), ("enterprise_knowledge", "Chief Commercial Officer")}


def scenarios() -> list:
    return re.findall(r"^\s*Scenario: (.+?)\s*$", FEATURE.read_text(encoding="utf-8"), re.MULTILINE)


def scenario_test_name(scenario: str) -> str:
    slug = re.sub(r"['’]", "", scenario.lower())
    return "test_" + re.sub(r"[^a-z0-9]+", "_", slug).strip("_")


def slide_xml(deck_path: str) -> list:
    with zipfile.ZipFile(deck_path) as z:
        names = sorted((n for n in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n)),
                       key=lambda n: int(re.search(r"(\d+)", n).group(1)))
        return [z.read(n).decode() for n in names]


def advances(deck_path: str) -> list:
    return [int(m.group(1)) if m else None
            for m in (re.search(r'advTm="(\d+)"', x) for x in slide_xml(deck_path))]


def x(text: str) -> str:
    """Text as it appears in slide XML."""
    return text.replace("&", "&amp;").replace("'", "&apos;").replace('"', "&quot;")


def script() -> list:
    """A phase 1 session (no offset) as [start, end, word]: a 300-word story from 0:16 with the
    headline at 0:20, one 4-second pause, five fillers, then follow-ups of 20, 30 and 72 seconds
    (the third still talking when its slide ends at 10:15) and a question back."""
    hook = "Their churn model was accurate and still lost them customers.".split()
    rest = "I recommend we rank every overdue account by recovery".split()
    body = "the pattern holds in every region and every team this quarter".split()
    story = hook + rest
    while len(story) < 300:
        story += body
    story = story[:300]
    for i, f in ((30, "um"), (60, "uh,"), (90, "um"), (120, "you"), (121, "know")):
        story[i] = f
    out = []
    for i, w in enumerate(story):
        s = 16.0 + 0.4 * i + (3.9 if i >= 150 else 0.0)
        out.append([round(s, 2), round(s + 0.3, 2), w])

    def answer(start: float, n: int, first: str = "") -> list:
        ws = ([first] if first else []) + (body * 20)[: n - (1 if first else 0)]
        return [[round(start + 0.5 * j, 2), round(start + 0.5 * j + 0.4, 2), w] for j, w in enumerate(ws)]

    out += answer(392.0, 40, "um") + answer(467.0, 60) + answer(542.0, 145) + answer(617.0, 10)
    return out


class CaseHome(Home):
    def __init__(self, claude: bool = True, opener: bool = False):
        super().__init__(claude=claude)
        if not opener:
            # These scenarios pin the timeline from before the interview classics layer: the opener slide
            # (on by default, Monday to Thursday) has its own feature, case_classics.feature.
            path = self.dir / "home" / "config.json"
            cfg = json.loads(path.read_text()) if path.exists() else {}
            cfg.setdefault("case", {}).setdefault("opener", {})["enabled"] = False
            path.write_text(json.dumps(cfg, indent=2))

    def state(self) -> dict:
        path = self.dir / "home" / "state" / "case.json"
        return json.loads(path.read_text()) if path.exists() else {"sessions": {}}

    def session(self, date: str) -> dict:
        return self.state()["sessions"][date]

    def set_phase(self, n: int) -> None:
        path = self.dir / "home" / "state" / "case.json"
        data = self.state()
        data["phase"] = {"current": n, "since": "2026-09-01", "how": "test"}
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data))

    def gen(self, day: str, *extra: str, **kw) -> dict:
        return json.loads(self.run("case", "generate", *extra, now=f"{day}T06:30:00", **kw).stdout)

    def record(self, *days: str, **kw) -> None:
        for day in days:
            self.run("case", "session", now=f"{day}T06:40:00", **kw)

    def use_whisper(self, engine: str = "whisper-cpp") -> None:
        key = "whisper_cpp_path" if engine == "whisper-cpp" else "mlx_whisper_path"
        self.run("config", "--set", f"transcription.engine={engine}", "--set", f"transcription.{key}={FAKE_WHISPER}",
                 "--set", f"transcription.whisper_cpp_model={FAKE_WHISPER}", now="2026-11-01T09:00:00")

    def words(self, words: list) -> dict:
        path = self.dir / "words.json"
        path.write_text(json.dumps(words))
        return {"FAKE_WHISPER_WORDS": str(path)}

    def score(self, day: str, *args: str, check: bool = True):
        return self.run("case", "score", "--date", day, *args, now=f"{day}T08:00:00", check=check)

    def scored_week(self, scores: dict, self_scores: str = "") -> None:
        """Record each day with the coach's scores for it (and the learner's, when given)."""
        env = self.words(script())
        for day, sc in scores.items():
            self.record(day, extra=dict(env, FAKE_CLAUDE_COACH_SCORES=sc))
            self.score(day, *(("--self", self_scores) if self_scores else ("--skip-self",)))


class CaseFeature(unittest.TestCase):
    def setUp(self):
        self.h = CaseHome(claude=False)

    def tearDown(self):
        self.h.cleanup()

    def claude_home(self) -> CaseHome:
        self.h.cleanup()
        self.h = CaseHome(claude=True)
        return self.h

    # ------------------------------------------------------------------ slice 1

    def test_mondays_case_comes_from_the_bank_when_claude_is_offline(self):
        # Given Claude is unreachable
        # When Monday's case is generated
        out = self.h.gen(MON)
        s = self.h.session(MON)
        # Then the deck is built from the bank with a fictional financial services company
        self.assertEqual((out["source"], out["kind"], out["domain"]), ("bank", "new", "Financial services"))
        self.assertEqual(s["domain"], "financial_services")
        bank_case = case.case_by_id(s["case"]["id"])
        self.assertEqual(bank_case["company"], out["company"])
        self.assertIsNone(case.real_name_in(out["company"]))
        self.assertTrue(Path(out["deck"]).exists())
        # And the follow-ups stay hidden until the day is recorded
        self.assertEqual(out["follow_ups"], "hidden until their slides")
        status = self.h.run("case", "status", "--json", now=f"{MON}T06:35:00").stdout
        history = self.h.run("case", "history", "--json", now=f"{MON}T06:35:00").stdout
        for q in s["follow_ups"] + s["spare_follow_ups"]:
            self.assertNotIn(q["text"], json.dumps(out) + status + history)
        self.h.record(MON)
        rows = json.loads(self.h.run("case", "history", "--json", now=f"{MON}T08:00:00").stdout)
        self.assertEqual(rows[0]["follow_ups"], [q["text"] for q in s["follow_ups"]])

    def test_claude_writes_the_case_and_a_repeat_falls_back_to_the_bank(self):
        # Given Claude is reachable
        h = self.claude_home()
        # When Monday's case is generated
        out = h.gen(MON)
        s = h.session(MON)
        # Then Claude wrote it with a fictional company and two sets of follow-ups
        self.assertEqual(out["source"], "claude")
        self.assertEqual(case.check_case(dict(s["case"], follow_ups=[s["follow_ups"], s["spare_follow_ups"]],
                                              interruption="Stop. Why should I believe that?")), [])
        self.assertNotEqual(s["follow_ups"], s["spare_follow_ups"])
        # And a case that repeats a past company or names a real one falls back to the bank
        tue = h.gen(TUE, extra={"FAKE_CLAUDE_CASE": "dupes"})
        self.assertEqual(tue["source"], "bank")
        self.assertTrue(any("used before" in n for n in tue["notes"]), tue["notes"])
        wed = h.gen(WED, extra={"FAKE_CLAUDE_CASE": "real_name"})
        self.assertEqual(wed["source"], "bank")
        self.assertTrue(any("real organisation" in n for n in wed["notes"]), wed["notes"])
        thu = h.gen(THU, extra={"FAKE_CLAUDE_CASE": "malformed"})
        self.assertEqual(thu["source"], "bank")

    def test_phase_1_tells_a_six_minute_story_with_the_seven_beats_on_screen(self):
        # Given the learner is in phase 1
        # When the deck is built
        out = self.h.gen(MON)
        s = self.h.session(MON)
        xml = slide_xml(out["deck"])
        # Then the story runs six minutes with the seven beats scaled to the story clock, a headline mark and a wrap-up cue
        self.assertEqual(advances(out["deck"]), [15000, 360000, 15000, 75000, 75000, 75000, 30000, None])
        story = xml[1]
        scaled = case.story_beats(s["story_seconds"], s["case"])
        self.assertEqual(sum(secs for _, _, secs, _ in scaled), 360)
        for i, (_, name, secs, _) in enumerate(scaled, 1):
            self.assertIn(f"{i} · {name}", story)
            self.assertIn(f"{secs} s", story)
        for text in ("CARE", "headline by 0:30", "Wrap up", "THE STORY  ·  6:00"):
            self.assertIn(text, story)
        self.assertIn("Carry today", xml[0])
        self.assertIsNone(s["interrupt_at"])
        # And three 75-second follow-ups and a 30-second question back follow a reset
        self.assertIn("RESET", xml[2])
        for i, q in enumerate(s["follow_ups"]):
            self.assertIn(x(q["text"]), xml[3 + i])
            self.assertIn(f"FOLLOW-UP {i + 1} OF 3", xml[3 + i])
            self.assertIn("Next step, then stop", xml[3 + i])
        self.assertIn("YOUR QUESTION BACK", xml[6])

    def test_the_case_card_aligns_timing_milestone_scope_and_case_fit_metrics(self):
        from fdecoach import case_card
        # Given a timeline-constrained fashion retail case
        self.h.gen(THU, "--source", "bank", "--brief", "fashion retailer markdown optimization")
        s = self.h.session(THU)
        self.assertEqual(s["case"]["id"], "ret-markdown-pricing")
        # When case prep runs
        out = json.loads(self.h.run("case", "prep", "--no-open", "--json", now=f"{THU}T06:31:00").stdout)
        page = Path(out["page"]).read_text(encoding="utf-8")
        diag = Path(out["diagram"]).read_text(encoding="utf-8")
        # Then the spine beat budgets sum to the session story clock and align the headline target
        beat_secs = [int(x) for x in re.findall(r"<td>(\d+) s</td>", page)]
        self.assertEqual(len(beat_secs), 7)
        self.assertEqual(sum(beat_secs), s["story_seconds"])
        self.assertEqual(sum(secs for _, _, secs, _ in case.story_beats(180)), 180)
        self.assertEqual(sum(secs for _, _, secs, _ in case.story_beats(300)), 300)
        self.assertEqual(sum(secs for _, _, secs, _ in case.story_beats(600)), 600)
        self.assertIn("Budget (6:00)", page)
        self.assertIn("by <b>0:30</b> (<b>0:20</b> for top-1%)", page)
        self.assertIn("(by 0:30)", diag)
        # And the card and problem map show only relevant primary and guardrail metrics without off-subsector noise
        self.assertIn("32% of seasonal units", page)
        self.assertIn("primary outcome:</b> realized gross margin %", page)
        self.assertNotIn("fresh waste", page.lower())
        self.assertNotIn("fresh waste", diag.lower())
        # And execution scopes the first decision-ready milestone to the deadline and invites honest value math over invented numbers
        self.assertIn("4-week decision-ready milestone", page)
        self.assertIn("4-week milestone", diag)
        self.assertNotIn("6-week slice", page)
        self.assertNotIn("6-week slice", diag)
        self.assertIn("missing denominators", page)
        self.assertIn("Prep focus (in order):", page)
        self.assertIn("Defer detailed architecture", page)

    def test_from_phase_2_an_interruption_cuts_into_the_story(self):
        # Given the learner is in phase 2
        self.h.set_phase(2)
        # When the deck is built
        out = self.h.gen(MON)
        s = self.h.session(MON)
        at = s["interrupt_at"]
        # Then an interruption slide lands 90 to 150 seconds into a five-minute story
        self.assertTrue(90 <= at <= 150, at)
        self.assertEqual(advances(out["deck"]),
                         [15000, at * 1000, 30000, (300 - at) * 1000, 15000, 75000, 75000, 75000, 30000, None])
        xml = slide_xml(out["deck"])
        self.assertIn(x(s["interruption"]), xml[2])
        # And the story slides show only the four cue words
        for story in (xml[1], xml[3]):
            self.assertIn("Hook  /  Headline  /  CARE  /  Open loop", story)
            self.assertNotIn("1 · Hook", story)

    def test_phase_3_is_cold_and_alternates_the_c_suite_and_the_deep_dive(self):
        # Given the learner is in phase 3
        self.h.set_phase(3)
        # When Monday's and Tuesday's decks are built
        mon = self.h.gen(MON)
        s = self.h.session(MON)
        self.h.record(MON)
        tue = self.h.gen(TUE)
        t = self.h.session(TUE)
        # Then the brief appears only on a two-minute cold brief slide
        xml = slide_xml(mon["deck"])
        self.assertEqual(advances(mon["deck"])[:2], [15000, 120000])
        self.assertIn(x(s["case"]["situation"]), xml[1])
        self.assertEqual(sum(x(s["case"]["situation"]) in sl for sl in xml), 1)
        self.assertEqual(tue["company"], "cold case (on its slide)")
        self.assertNotIn(t["case"]["company"], json.dumps(tue))
        card = Path(json.loads(self.h.run("case", "prep", "--no-open", "--json", now=f"{TUE}T06:31:00").stdout)["page"])
        self.assertNotIn(t["case"]["situation"].replace("'", "&#x27;"), card.read_text(encoding="utf-8"))
        # And the first story runs three minutes and the next ten
        self.assertEqual((s["variant"], s["story_seconds"]), ("csuite", 180))
        self.assertEqual((t["variant"], t["story_seconds"]), ("deep", 600))
        for story in (xml[2], xml[4]):
            self.assertNotIn("CARE", story)
            self.assertNotIn("1 · Hook", story)

    def test_the_case_card_opens_with_the_deck_and_hides_the_follow_ups(self):
        # Given today's case
        self.h.gen(MON)
        # When the scheduled run fires
        proc = self.h.run("case", "daily", now=f"{MON}T06:30:00", answers="Later")
        s = self.h.session(MON)
        # Then the deck and the case card open
        self.assertIn("_Case.pptx", proc.stderr)
        self.assertIn(f"{MON}_Case_card.html", proc.stderr)
        page = (self.h.dir / "home" / "case" / f"{MON}_Case_card.html").read_text(encoding="utf-8")
        # And the card shows the company, the data, the constraint, the listener and the spine
        c = s["case"]
        for text in (c["company"], c["situation"], c["data_reality"], c["constraint"], c["listener"]["role"], c["ask"]):
            self.assertIn(html.escape(text, quote=True), page)
        for _, name, _, _ in case.BEATS:
            self.assertIn(name, page)
        # And it never shows a follow-up or the interruption
        for q in s["follow_ups"] + s["spare_follow_ups"]:
            self.assertNotIn(html.escape(q["text"], quote=True), page)
        self.assertNotIn("Why should I believe", page)

    def test_a_draw_io_problem_map_opens_the_problem_space_without_giving_away_the_answer(self):
        from fdecoach import case_card
        # Given today's case
        self.h.gen(MON)
        s = self.h.session(MON)
        c = s["case"]
        # When case prep runs
        proc = self.h.run("case", "prep", "--diagram", "--json", now=f"{MON}T06:31:00")
        out = json.loads(proc.stdout)
        # Then a draw.io problem map is written beside the case card and linked from it
        card_file = Path(out["page"])
        diag_file = Path(out["diagram"])
        self.assertEqual(diag_file, self.h.dir / "home" / "case" / f"{MON}_Case_problem.drawio")
        self.assertTrue(card_file.is_file() and diag_file.is_file())
        self.assertIn(card_file.name, proc.stderr)
        self.assertIn(diag_file.name, proc.stderr)
        self.assertIn(f'href="{diag_file.name}"', card_file.read_text(encoding="utf-8"))
        # And it uses a light white canvas with minimal black ink and no visible grid
        raw_xml = diag_file.read_text(encoding="utf-8")
        self.assertEqual(case_card.inspect_diagram_xml(raw_xml, s), [])
        tree = ET.fromstring(raw_xml)
        self.assertEqual(tree.tag, "mxfile")
        model = tree.find(".//mxGraphModel")
        self.assertEqual((model.attrib.get("grid"), model.attrib.get("page"), model.attrib.get("background")),
                         ("0", "0", "#FFFFFF"))
        for bc in case.cases():
            sample = {"date": MON, "day_number": 1, "phase": 1, "story_seconds": 360, "domain": bc["domain"],
                      "domain_label": case.domain_label(bc["domain"]), "case": bc, "follow_ups": bc["follow_ups"][0],
                      "spare_follow_ups": bc["follow_ups"][1], "interruption": bc["interruption"]}
            self.assertEqual(case_card.inspect_diagram_xml(case_card.render_diagram(sample), sample), [], bc["id"])
        # And its mxGraph nodes map the messy data, broken state, hard constraint, listener and an empty Your Call canvas
        cells = {el.attrib["id"]: el for el in tree.findall(".//mxCell") if "id" in el.attrib}
        for cid in ("company", "situation", "constraint", "listener", "ask", "metrics", "your_call",
                    "call_headline", "call_clarity", "call_reality", "call_execution", "call_open_loop"):
            self.assertIn(cid, cells, cid)
        self.assertIn(html.escape(c["company"], quote=True), cells["company"].attrib["value"])
        self.assertIn(html.escape(c["situation"], quote=True), cells["situation"].attrib["value"])
        self.assertIn(html.escape(c["constraint"], quote=True), cells["constraint"].attrib["value"])
        self.assertIn(c["constraint_kind"].upper(), cells["constraint"].attrib["value"])
        self.assertIn(html.escape(c["listener"]["role"], quote=True), cells["listener"].attrib["value"])
        self.assertIn(html.escape(c["listener"]["cares"], quote=True), cells["listener"].attrib["value"])
        self.assertIn(html.escape(c["ask"], quote=True), cells["ask"].attrib["value"])
        self.assertIn("[ tension + recommendation + outcome ]", cells["call_headline"].attrib["value"])
        data_cells = [v for k, v in sorted(cells.items()) if k.startswith("data_")]
        self.assertTrue(1 <= len(data_cells) <= 3)
        edges = {(el.attrib.get("source"), el.attrib.get("target")) for el in cells.values() if el.attrib.get("edge") == "1"}
        self.assertIn(("data_1", "situation"), edges)
        self.assertIn(("constraint", "situation"), edges)
        self.assertIn(("constraint", "your_call"), edges)
        self.assertIn(("situation", "ask"), edges)
        # And it never shows a follow-up, the interruption or a model answer
        bank_case = case.case_by_id(c["id"])
        for q in s["follow_ups"] + s["spare_follow_ups"]:
            self.assertNotIn(q["text"], raw_xml)
            self.assertNotIn(html.escape(q["text"], quote=True), raw_xml)
        self.assertNotIn(bank_case["interruption"], raw_xml)
        rubric = (SKILL_DIR / "references" / "case_rubric.md").read_text(encoding="utf-8")
        self.assertIn("caps `strategy`, `domain` and `system_design` at 2", rubric)
        # And in phase 3 no problem map is written until the cold case is recorded
        self.h.set_phase(3)
        self.h.gen(TUE)
        t = self.h.session(TUE)
        cold_out = json.loads(self.h.run("case", "prep", "--diagram", "--json", now=f"{TUE}T06:31:00").stdout)
        cold_diag = self.h.dir / "home" / "case" / f"{TUE}_Case_problem.drawio"
        self.assertIsNone(cold_out["diagram"])
        self.assertFalse(cold_diag.exists())
        self.assertNotIn(cold_diag.name, Path(cold_out["page"]).read_text(encoding="utf-8"))
        self.assertNotIn(t["case"]["company"], Path(cold_out["page"]).read_text(encoding="utf-8"))
        self.h.record(TUE)
        after_out = json.loads(self.h.run("case", "prep", "--no-open", "--json", now=f"{TUE}T07:00:00").stdout)
        self.assertEqual(Path(after_out["diagram"]), cold_diag)
        self.assertTrue(cold_diag.is_file())
        # And a diagram that fails visual or layout inspection is refined before it is saved
        h = self.claude_home()
        log = h.dir / "diagram_prompts.log"
        h.gen(WED)
        refined_out = json.loads(h.run("case", "prep", "--no-open", "--refresh", "--json", now=f"{WED}T06:32:00",
                                       extra={"FAKE_CLAUDE_DIAGRAM": "unrefined_first",
                                              "FAKE_CLAUDE_PROMPT_LOG": str(log)}).stdout)
        prompts = [p for p in log.read_text(encoding="utf-8").split("\n=====\n") if "# Case diagram rubric" in p]
        self.assertEqual(len(prompts), 2)
        self.assertIn("grid must be '0'", prompts[1])
        self.assertIn("not minimal monochrome/light theme", prompts[1])
        refined_xml = Path(refined_out["diagram"]).read_text(encoding="utf-8")
        self.assertIn('host="fde-coach-claude"', refined_xml)
        self.assertEqual(case_card.inspect_diagram_xml(refined_xml, h.session(WED)), [])

    def test_a_weekend_never_breaks_the_weekday_streak(self):
        # Given the learner recorded Monday to Friday
        self.h.record(MON, TUE, WED, THU, FRI)
        sat = json.loads(self.h.run("case", "daily", now=f"{SAT}T10:00:00").stdout)
        self.assertTrue(sat.get("off_day") or sat.get("redo") is not None, sat)
        # When case status runs on the next Monday
        st = json.loads(self.h.run("case", "status", "--json", now=f"{NEXT_MON}T06:00:00").stdout)
        # Then the current streak is 5 and nothing is broken
        self.assertEqual((st["streak"]["current"], st["streak"]["best"]), (5, 5))
        self.assertFalse(st["streak"]["broken"])
        self.assertTrue(st["practice_day"])
        # And a missed weekday breaks it
        st = json.loads(self.h.run("case", "status", "--json", now=f"{NEXT_TUE}T09:00:00").stdout)
        self.assertEqual(st["streak"]["current"], 0)
        self.assertTrue(st["streak"]["broken"])

    def test_the_schedule_and_the_alerts_follow_case_days(self):
        # Given the launchd agent for Case Drill
        plist = plistlib.loads((self.h.dir / "agents" / "com.fdecoach.case.plist").read_bytes())
        # Then it runs at 06:30 on weekdays and at 10:00 on Saturday and Sunday
        self.assertEqual(plist["StartCalendarInterval"],
                         [{"Weekday": d, "Hour": 6, "Minute": 30} for d in (1, 2, 3, 4, 5)]
                         + [{"Weekday": 6, "Hour": 10, "Minute": 0}, {"Weekday": 0, "Hour": 10, "Minute": 0}])
        self.assertEqual(plist["ProgramArguments"][-2:], ["case", "daily"])
        # And a calendar alert waits on weekdays only
        self.h.run("calendar-sync", now=f"{FRI}T09:00:00")
        store = json.loads((self.h.dir / "home" / "state" / "dryrun_calendar.json").read_text())
        self.assertEqual(sorted(k for k in store if k.startswith("fdecase")), ["fdecase20261113"])
        self.assertTrue(store["fdecase20261113"]["body"]["start"]["dateTime"].startswith(f"{FRI}T21:30"))
        # And changing case.days reinstalls the schedule
        out = self.h.run("config", "--set", 'case.days=["Mon","Wed","Fri"]', now=f"{FRI}T09:05:00").stdout
        self.assertIn("com.fdecoach.case: loaded", out)
        plist = plistlib.loads((self.h.dir / "agents" / "com.fdecoach.case.plist").read_bytes())
        self.assertEqual([i["Weekday"] for i in plist["StartCalendarInterval"]], [1, 3, 5, 6, 0])
        bad = self.h.run("config", "--set", 'case.days=["Moonday"]', now=f"{FRI}T09:06:00", check=False)
        self.assertEqual(bad.returncode, 2)

    def test_friday_is_your_story_from_your_local_config(self):
        # Given two Friday stories in the local config
        h = self.claude_home()
        log = h.dir / "prompts.log"
        stories = ["The zero-downtime cutover for a hospital group, 99.95% uptime, client anonymized",
                   "A pricing engine rewrite where the first plan failed"]
        h.run("config", "--set", "case.stories=" + json.dumps(stories), now=f"{FRI}T06:00:00")
        # When Friday's case is generated
        out = h.gen(FRI, extra={"FAKE_CLAUDE_PROMPT_LOG": str(log)})
        s = h.session(FRI)
        # Then the card tells the first story and the follow-ups probe decisions
        self.assertEqual((out["kind"], out["source"], s["case"]["situation"]), ("story", "story", stories[0]))
        pool = case.bank()["story_follow_ups"]
        self.assertEqual([q["seat"] for q in s["follow_ups"]], ["listener", "skeptic", "people"])
        for q in s["follow_ups"]:
            self.assertIn(q["text"], pool[q["seat"]])
        card = Path(json.loads(h.run("case", "prep", "--no-open", "--json", now=f"{FRI}T06:31:00").stdout)["page"])
        self.assertIn(stories[0], card.read_text(encoding="utf-8"))
        # And the brief is never sent to Claude and stays off YouTube
        self.assertFalse(log.exists() and stories[0] in log.read_text(encoding="utf-8"))
        from fdecoach import case_session
        cfg = load_config(Paths(h.dir / "unused"))
        meta = case_session.build_metadata(s, cfg, None, streak=1)
        self.assertNotIn(stories[0], json.dumps(meta))
        self.assertEqual(meta["snippet"]["title"], "Case Drill · Day 1 · Your story")
        # And neither its scoring nor its Saturday redo nor later cases send the brief to Claude
        h.use_whisper()
        h.record(FRI, extra=dict(h.words(script()), FAKE_CLAUDE_PROMPT_LOG=str(log)))
        h.score(FRI, "--skip-self")
        h.run("case", "daily", now=f"{SAT}T10:00:00", answers="Start now",
              extra=dict(h.words(script()), FAKE_CLAUDE_PROMPT_LOG=str(log)))
        self.assertEqual((h.session(SAT)["redo_of"], h.session(SAT)["redo_kind"]), (FRI, "story"))
        h.gen(NEXT_MON, extra={"FAKE_CLAUDE_PROMPT_LOG": str(log)})
        prompts = log.read_text(encoding="utf-8")
        self.assertEqual(prompts.count("# Coach rubric"), 2)
        self.assertIn("# Case rubric", prompts)
        self.assertNotIn("zero-downtime cutover", prompts)
        # And with no stories configured the default brief is used
        h.run("config", "--set", "case.stories=[]", now=f"{NEXT_FRI}T06:00:00")
        h.gen(NEXT_FRI)
        self.assertEqual(h.session(NEXT_FRI)["case"]["situation"], case.STORY_DEFAULT)

    def test_the_recording_uploads_privately_with_chapters(self):
        # Given Monday's case
        self.h.gen(MON)
        # When the session runs
        proc = self.h.run("case", "session", now=f"{MON}T06:40:00")
        s = self.h.session(MON)
        # Then QuickTime records the camera into the case recordings folder
        self.assertIn("QuickTime: new movie recording", proc.stderr)
        video = Path(s["video_path"])
        self.assertEqual((video.parent, video.name), (self.h.dir / "movies" / "case", f"{MON}_Case_Day1.mov"))
        self.assertTrue(s["recorded"])
        # And the upload is private with chapters for the story, each follow-up and the question back
        self.assertEqual(s["youtube"]["status"], "uploaded")
        self.assertEqual(re.findall(r"\[dry-run\] YouTube upload (\S+):", proc.stderr), [video.name])
        from fdecoach import case_session
        cfg = load_config(Paths(self.h.dir / "unused"))
        marks = case_session.chapters(s, cfg, 1.0)
        self.assertEqual(marks, [(0, "Intro"), (16, "Story"), (391, "Follow-up 1"), (466, "Follow-up 2"),
                                 (541, "Follow-up 3"), (616, "Question back")])
        meta = case_session.build_metadata(s, cfg, marks, streak=1)
        self.assertEqual(meta["status"]["privacyStatus"], "private")
        self.assertIn("6:31 Follow-up 1", meta["snippet"]["description"])
        self.assertTrue(meta["snippet"]["title"].startswith("Case Drill · Day 1 · Financial services · "))

    def test_a_brief_targets_an_interview_before_recording(self):
        # Given Monday's case is not recorded yet
        h = self.claude_home()
        log = h.dir / "prompts.log"
        first = h.gen(MON)
        # When the learner asks for a case about a target role
        brief = "Databricks FDE, lakehouse and agents"
        out = h.gen(MON, "--replace", "--brief", brief, extra={"FAKE_CLAUDE_PROMPT_LOG": str(log)})
        # Then Claude gets the brief and the new case replaces the old one
        self.assertTrue(out["created"])
        self.assertIn(f"# Today's brief from the learner\n\n{brief}", log.read_text(encoding="utf-8"))
        self.assertEqual(h.session(MON)["brief"], brief)
        self.assertNotEqual(out["company"], first["company"])
        # And offline the bank case closest to the brief is used
        offline = h.gen(TUE, "--source", "bank", "--brief", "motor claims photos and fraud triage")
        self.assertEqual(h.session(TUE)["domain"], "insurance", offline)
        # And a recorded day can't be replaced
        h.record(MON)
        refused = h.run("case", "generate", "--replace", "--brief", brief, now=f"{MON}T09:00:00", check=False)
        self.assertEqual(refused.returncode, 2)
        self.assertIn("already recorded", refused.stdout)

    def test_the_case_bank_holds_at_least_40_fictional_cases(self):
        # Given the case bank
        data = case.bank()
        # When it is validated
        self.assertEqual(case.validate_bank(data), [])
        # Then it holds at least 40 cases across ten domains, the eight seeds among them
        cs = data["cases"]
        self.assertGreaterEqual(len(cs), 40)
        self.assertEqual(len(data["domains"]), 10)
        for d in data["domains"]:
            self.assertGreaterEqual(sum(c["domain"] == d for c in cs), 3, d)
        have = {(c["domain"], c["listener"]["role"]) for c in cs}
        self.assertEqual(SEEDS - have, set())
        # And a real company's name is refused
        leaky = dict(data, cases=[dict(cs[0], company="Walmart Fresh")] + cs[1:])
        self.assertTrue(any("real organisation" in p for p in case.validate_bank(leaky)))

    @unittest.skipUnless(IN_CLONE, "needs a clone of the repo (the deployed copy has no skills/ or AGENTS.md)")
    def test_case_drill_is_a_real_skill(self):
        # Given the skills in this repo
        skill = REPO / "skills" / "case" / "SKILL.md"
        self.assertTrue(skill.is_file())
        # When link_skills.sh, CLAUDE_SKILLS and AGENTS.md are compared
        linker = (SKILL_DIR / "link_skills.sh").read_text(encoding="utf-8")
        agents = (REPO / "AGENTS.md").read_text(encoding="utf-8")
        # Then each of them names case
        self.assertIn("case:skills/case", linker)
        self.assertIn("case", CLAUDE_SKILLS)
        self.assertIn("| `case` | `/case [", agents)
        # And /case with no arguments starts a detached session
        row = next(line for line in skill.read_text(encoding="utf-8").splitlines() if line.startswith("| empty"))
        self.assertIn("`fde-coach case session --detach`", row)

    # ------------------------------------------------------------------ slice 2

    def test_the_transcript_is_made_on_the_mac_with_word_timestamps(self):
        # Given a local transcriber
        self.h.use_whisper("whisper-cpp")
        env = self.h.words(script())
        # When a case is recorded
        self.h.record(MON, extra=env)
        # Then a transcript with word timestamps is saved beside the scorecard
        path = self.h.dir / "home" / "case" / f"{MON}_transcript.json"
        cpp = json.loads(path.read_text())
        self.assertEqual(cpp["engine"], "whisper-cpp")
        self.assertEqual(len(cpp["words"]), len(script()))
        self.assertEqual(cpp["words"][0], {"w": "Their", "s": 16.0, "e": 16.3})
        self.assertEqual(self.h.session(MON)["analysis"]["transcript"], "ready")
        # And whisper.cpp and mlx-whisper give the same words
        self.h.use_whisper("mlx-whisper")
        self.h.run("case", "analyze", "--date", MON, "--force", now=f"{MON}T08:00:00", extra=env)
        mlx = json.loads(path.read_text())
        self.assertEqual(mlx["engine"], "mlx-whisper")
        self.assertEqual(mlx["words"], cpp["words"])
        # And a failed transcription is retried by the tick
        self.h.record(TUE, extra=dict(env, FAKE_WHISPER_FAIL="1"))
        a = self.h.session(TUE)["analysis"]
        self.assertEqual((a["transcript"], a["status"], a["attempts"]), ("failed", "retry", 1))
        self.h.run("remind", now=f"{TUE}T07:35:00", extra=env)
        self.assertEqual(self.h.session(TUE)["analysis"]["transcript"], "ready")

    def test_delivery_metrics_are_computed_in_code(self):
        # Given a transcript with known timings
        self.h.use_whisper()
        # When the case is analyzed
        self.h.record(MON, extra=self.h.words(script()))
        s = self.h.session(MON)
        m = s["analysis"]["metrics"]
        offset = float(s.get("chapter_offset") or 0.0)
        # Then words per minute, fillers per minute, time to headline and the longest pause are exact
        self.assertEqual((m["words_per_minute"], m["fillers"], m["fillers_per_minute"]), (145, 5, 1.2))
        self.assertAlmostEqual(m["time_to_headline"], round(20.0 - 15.0 - offset, 1), places=1)
        self.assertEqual((m["longest_pause"], m["longest_pause_in"]), (4.0, "the story"))
        # And each follow-up answer is timed and one still running at the slide change is flagged
        self.assertEqual(m["follow_up_seconds"], [20, 30, 72])
        self.assertEqual(m["follow_up_ran_over"], [False, False, True])
        # And a missed headline can be timed by hand
        self.h.score(MON, "--headline-at", "0:18")
        m = self.h.session(MON)["analysis"]["metrics"]
        self.assertEqual((m["time_to_headline"], m["headline_by_hand"]), (18.0, True))

    def test_without_a_transcriber_self_scoring_still_works(self):
        # Given no transcriber is installed
        h = self.claude_home()
        # When the case is recorded and scored
        h.record(MON)
        a = h.session(MON)["analysis"]
        self.assertEqual((a["transcript"], a["coach"]), ("no-transcriber", "model-only"))
        out = json.loads(h.score(MON, "--self", "3,4,2,3,3,4", "--fix", "Lead with the number.", "--json").stdout)
        # Then the blind scores save and the scorecard shows the model answer without coach scores
        self.assertEqual(out["self"]["storytelling"], 3)
        self.assertIn("not scored yet", out["coach"])
        page = Path(h.run("case", "scorecard", "--date", MON, now=f"{MON}T08:05:00").stdout.strip()).read_text()
        self.assertIn("No transcript", page)
        self.assertIn("The headline beat says one clear thing", page)
        self.assertIn("Lead with the number.", page)
        # And the doctor says how to install a transcriber
        doc = h.run("doctor", now=f"{MON}T08:06:00", check=False).stdout
        line = next(l for l in doc.splitlines() if "Local transcriber" in l)
        self.assertIn("uv tool install mlx-whisper", line)
        self.assertTrue(line.startswith("[--]"), line)

    def test_the_coachs_scores_stay_hidden_until_mine_are_saved(self):
        # Given a recorded case the coach has scored
        h = self.claude_home()
        h.use_whisper()
        h.record(MON, extra=dict(h.words(script()), FAKE_CLAUDE_COACH_SCORES="4,3,3,2,3,4"))
        self.assertEqual(h.session(MON)["analysis"]["coach"], "ready")
        # When the learner asks for the score before scoring themselves
        out = json.loads(h.score(MON, "--json").stdout)
        status = h.run("case", "status", "--json", now=f"{MON}T08:01:00").stdout
        refused = h.run("case", "scorecard", "--date", MON, now=f"{MON}T08:02:00", check=False)
        # Then the coach's scores are hidden
        self.assertIsNone(out["self"])
        self.assertIn("hidden until you score yourself", out["coach"])
        for text in (json.dumps(out), status):
            self.assertNotIn("Name the metric", text)
            self.assertNotIn("Say the recommendation before any background", text)   # the coach's fix
            self.assertNotIn('"system_design": 2', text)
        self.assertEqual(refused.returncode, 2)
        self.assertIn("score yourself first", refused.stdout.lower())
        review = Path(json.loads(h.run("case", "review", now=f"{MON}T08:03:00").stdout)["page"]).read_text()
        self.assertIn("<td class='num'>-</td><td>not yet</td>", review)
        # And once the six blind scores are saved the coach's appear with the gap
        out = json.loads(h.score(MON, "--self", "3,4,2,3,3,4", "--json").stdout)
        self.assertEqual(out["coach"], {"storytelling": 4, "strategy": 3, "domain": 3, "system_design": 2,
                                        "product": 3, "leadership": 4})
        self.assertEqual(out["gap"]["storytelling"], -1)
        self.assertEqual(out["gap"]["system_design"], 1)
        # And blind scores can't change afterwards
        again = h.score(MON, "--self", "5,5,5,5,5,5", check=False)
        self.assertEqual(again.returncode, 2)
        self.assertIn("already saved", again.stdout)
        self.assertEqual(h.session(MON)["self"]["scores"]["storytelling"], 3)
        h.record(TUE, extra=h.words(script()))
        skipped = json.loads(h.score(TUE, "--skip-self", "--json").stdout)
        self.assertEqual(skipped["self"], "skipped")
        self.assertIsInstance(skipped["coach"], dict)
        # And a new recording is scored blind again
        h.run("case", "session", "--force", now=f"{MON}T09:00:00", extra=dict(h.words(script()),
                                                                                FAKE_CLAUDE_COACH_SCORES="5,5,5,5,5,5"))
        again = json.loads(h.score(MON, "--json").stdout)
        self.assertIsNone(again["self"])
        out = json.loads(h.score(MON, "--self", "4,4,4,4,4,4", "--json").stdout)
        self.assertEqual((out["self"]["storytelling"], out["coach"]["storytelling"]), (4, 5))

    def test_the_coach_scores_with_evidence_from_the_transcript(self):
        # Given the coach invents a quote on its first attempt
        h = self.claude_home()
        h.use_whisper()
        log = h.dir / "prompts.log"
        # When the case is analyzed
        h.record(MON, extra=dict(h.words(script()), FAKE_CLAUDE_COACH="bad_quote", FAKE_CLAUDE_PROMPT_LOG=str(log)))
        # Then the invented quote is refused and the retry quotes the transcript with timestamps
        prompts = [p for p in log.read_text().split("\n=====\n") if "# Coach rubric" in p]
        self.assertEqual(len(prompts), 2)
        self.assertIn("quote must be 3-40 words copied exactly from the transcript", prompts[1])
        coach = json.loads((h.dir / "home" / "case" / f"{MON}_coach.json").read_text())
        text = " ".join(w for _, _, w in script())
        for k in case.DIM_KEYS:
            item = coach["scores"][k]
            self.assertIn(item["quote"], text)
            self.assertRegex(item["at"], r"^\d+:\d\d$")
            self.assertTrue(item["feedback"])
        self.assertNotIn("quantum", json.dumps(coach))
        # And the scorecard has the one fix, a seven-beat model answer and answers to the follow-ups
        self.assertTrue(coach["fix"])
        self.assertEqual(list(coach["model_answer"]), [k for k, _, _, _ in case.BEATS])
        self.assertEqual(len(coach["follow_up_answers"]), 3)
        self.assertTrue(all(len(a.split()) <= 45 for a in coach["follow_up_answers"]))
        # And a reply that breaks the schema is retried, never stuck
        h.record(TUE, extra=dict(h.words(script()), FAKE_CLAUDE_COACH="malformed"))
        a = h.session(TUE)["analysis"]
        self.assertEqual((a["status"], a["coach"], a["attempts"]), ("retry", "partial", 1))

    def test_the_scorecard_puts_my_scores_beside_the_coachs(self):
        # Given five scored cases
        h = self.claude_home()
        h.use_whisper()
        env = h.words(script())
        for day in (MON, TUE, WED, THU, FRI):
            h.record(day, extra=dict(env, FAKE_CLAUDE_COACH_SCORES="4,3,3,2,3,4"))
            h.score(day, "--self", "3,4,2,3,3,4")
        # When the scorecard opens
        proc = h.run("case", "scorecard", "--date", FRI, "--open", now=f"{FRI}T08:10:00")
        page = Path(proc.stdout.strip()).read_text()
        self.assertIn("[dry-run] open", proc.stderr)
        # Then it shows my scores beside the coach's with the evidence
        self.assertIn('<td><b>System design</b></td><td class="num">3</td><td class="num">2</td><td class="num">+1</td>', page)
        self.assertIn("Name the metric and the number", page)
        # And today's metrics beside the last four sessions
        for d in (MON, TUE, WED, THU):
            self.assertIn(f"<th>{d[5:]}</th>", page)
        self.assertIn("<td>Words per minute</td><td class=\"num\">145</td>", page)
        # And the model answer's headline with Say it back
        self.assertIn('<p class="breath">The headline beat says one clear thing', page)
        self.assertIn("Say it back", page)

    def test_nothing_is_scored_before_the_day_is_recorded(self):
        # Given today's case is not recorded
        self.h.gen(MON)
        s = self.h.session(MON)
        # When the learner asks to score it or open the scorecard
        score = self.h.score(MON, "--self", "3,3,3,3,3,3", check=False)
        card = self.h.run("case", "scorecard", "--open", now=f"{MON}T06:35:00", check=False)
        # Then both refuse and the follow-ups stay hidden
        for proc in (score, card):
            self.assertEqual(proc.returncode, 2)
            self.assertIn("until you record", proc.stdout)
            for q in s["follow_ups"]:
                self.assertNotIn(q["text"], proc.stdout + proc.stderr)
        self.assertNotIn("self", self.h.session(MON))

    def test_tomorrows_intro_carries_the_one_fix(self):
        # Given Monday's scorecard has a fix
        h = self.claude_home()
        h.use_whisper()
        h.record(MON, extra=h.words(script()))
        h.score(MON, "--self", "3,3,3,3,3,3", "--fix", "Open with the number, not the history.")
        # When Tuesday's deck is built
        tue = h.gen(TUE)
        # Then its intro shows the learner's fix, or the coach's when they gave none
        self.assertIn("Open with the number, not the history.", slide_xml(tue["deck"])[0])
        h.record(TUE, extra=h.words(script()))
        h.score(TUE, "--skip-self")
        wed = h.gen(WED)
        self.assertIn("Say the recommendation before any background, inside 20 seconds.", slide_xml(wed["deck"])[0])

    # ------------------------------------------------------------------ slice 3

    def test_saturday_redoes_the_weeks_weakest_case_with_new_follow_ups(self):
        # Given a scored week with Wednesday the weakest
        h = self.claude_home()
        h.use_whisper()
        h.scored_week({MON: "4,4,4,4,4,4", TUE: "3,4,4,3,4,4", WED: "2,2,3,2,2,3", THU: "3,3,3,3,3,3",
                       FRI: "4,4,4,4,4,4"})
        wed = h.session(WED)
        # When the Saturday run fires and the learner starts the redo
        out = json.loads(h.run("case", "daily", now=f"{SAT}T10:00:00", answers="Start now",
                               extra=dict(h.words(script()), FAKE_CLAUDE_COACH_SCORES="3,3,4,3,3,4")).stdout)
        sat = h.session(SAT)
        # Then Wednesday's case comes back with three follow-ups never asked before
        self.assertEqual((out["redo"], sat["kind"], sat["redo_of"]), (WED, "redo", WED))
        self.assertEqual(sat["case"]["company"], wed["case"]["company"])
        self.assertEqual([q["seat"] for q in sat["follow_ups"]], ["listener", "skeptic", "people"])
        asked = {q["text"] for q in wed["follow_ups"]}
        self.assertFalse(asked & {q["text"] for q in sat["follow_ups"]})
        self.assertTrue(sat["recorded"])
        # And its scorecard shows the change per dimension
        h.score(SAT, "--self", "3,3,3,3,3,3")
        page = Path(h.run("case", "scorecard", "--date", SAT, now=f"{SAT}T11:00:00").stdout.strip()).read_text()
        self.assertIn(f"change per dimension since {WED}", page)
        self.assertIn('<td>Storytelling</td><td class="num">2</td><td class="num">3</td><td class="num up">+1</td>', page)
        self.assertIn('<td>Domain</td><td class="num">3</td><td class="num">4</td><td class="num up">+1</td>', page)
        # And the weekday streak is untouched
        st = json.loads(h.run("case", "status", "--json", now=f"{NEXT_MON}T06:00:00").stdout)
        self.assertEqual((st["streak"]["current"], st["streak"]["total"]), (5, 6))
        bad = h.run("case", "redo", now=f"{NEXT_TUE}T10:00:00", check=False)
        self.assertEqual(bad.returncode, 2)

    def test_sundays_review_shows_the_trend_and_sets_next_weeks_focus(self):
        # Given a scored week where system design is the weak spot
        h = self.claude_home()
        h.use_whisper()
        h.scored_week({MON: "4,3,3,2,3,4", TUE: "3,4,3,2,3,4", WED: "4,4,4,3,3,4", THU: "3,3,3,2,4,4"},
                      self_scores="3,4,2,3,3,4")
        # When the Sunday run fires
        proc = h.run("case", "daily", now=f"{SUN}T10:00:00")
        out = json.loads(proc.stdout)
        page = Path(out["review"]).read_text()
        # Then the review page shows the trend per dimension, the gap and the week's best story
        self.assertIn(f"review_{SUN}.html", proc.stderr)
        self.assertGreaterEqual(page.count("<svg"), 6)
        for _, label in case.DIMENSIONS:
            self.assertIn(f"<b>{label}</b>", page)
        self.assertIn("<td>System design</td><td class='num'>+0.8</td>", page)   # self 3 minus coach 2, 2, 3, 2
        self.assertIn(f"fde-coach case promote {WED}", page)
        # And next week's focus targets the weak spot and shows on Monday's intro
        from fdecoach import case_review
        self.assertEqual(out["focus"], case_review.FOCUS["system_design"])
        self.assertEqual(h.state()["focus"]["week_of"], NEXT_MON)
        mon = h.gen(NEXT_MON)
        self.assertIn(x(case_review.FOCUS["system_design"]), slide_xml(mon["deck"])[0])
        # And the learner can set the focus by hand
        h.run("case", "review", "--focus", "Value math out loud, every time.", now=f"{SUN}T11:00:00")
        self.assertEqual(h.state()["focus"]["text"], "Value math out loud, every time.")
        h.run("case", "review", "--week", "2026-11-02", "--focus", "Something else", now=f"{SUN}T11:05:00")
        self.assertEqual(h.state()["focus"]["text"], "Value math out loud, every time.")

    def test_a_phase_moves_up_only_when_its_gate_is_met(self):
        # Given five transcribed phase 1 sessions that meet the gate
        h = self.claude_home()
        h.use_whisper()
        h.scored_week({MON: "3,3,3,3,3,3", TUE: "3,3,3,3,3,3", WED: "3,3,3,3,3,3", THU: "3,3,3,3,3,3",
                       FRI: "3,3,3,3,3,3"})
        # When the phase is checked in its first week
        g = json.loads(h.run("case", "phase", "--json", now=f"{SAT}T09:00:00").stdout)
        # Then the gate is met but the phase waits for four weeks
        self.assertTrue(g["met"], g)
        self.assertFalse(g["can_move"])
        self.assertIn("4 weeks in the phase (0 so far)", g["missing"])
        # And after four weeks the Sunday review moves it to phase 2
        h.set_phase(1)
        data = h.state()
        data["phase"]["since"] = "2026-10-12"
        (h.dir / "home" / "state" / "case.json").write_text(json.dumps(data))
        out = json.loads(h.run("case", "review", now=f"{SUN}T10:00:00").stdout)
        self.assertEqual(out["moved_to"], 2)
        self.assertEqual((h.state()["phase"]["current"], h.state()["phase"]["since"]), (2, NEXT_MON))
        self.assertTrue(h.gen(NEXT_MON)["phase"] == 2 and h.session(NEXT_MON)["interrupt_at"])
        # And an unmet gate lists what is missing, and --set overrides it
        text = h.run("case", "phase", now=f"{NEXT_MON}T09:00:00").stdout
        self.assertIn("Phase 2 Pressure", text)
        self.assertIn("averages at least 3.5 over two weeks", text)
        self.assertIn("Still missing", text)
        h.run("case", "phase", "--set", "3", now=f"{NEXT_MON}T09:01:00")
        self.assertEqual(h.state()["phase"]["current"], 3)

    def test_a_story_worth_keeping_is_promoted(self):
        # Given a scored case
        h = self.claude_home()
        h.use_whisper()
        h.scored_week({MON: "4,4,3,3,4,4"})
        # When the learner promotes it
        out = json.loads(h.run("case", "promote", MON, now=f"{MON}T09:00:00").stdout)
        h.run("case", "promote", MON, now=f"{MON}T09:01:00")
        # Then the local story library keeps its scores and model answer, once
        lib = json.loads((h.dir / "home" / "case" / "library.json").read_text())
        self.assertEqual(out["library"], str(h.dir / "home" / "case" / "library.json"))
        self.assertEqual(len(lib["stories"]), 1)
        story = lib["stories"][0]
        self.assertEqual((story["date"], story["scores"]["storytelling"]), (MON, 4))
        self.assertIn("headline", story["model_answer"])
        # And an unrecorded day can't be promoted
        self.assertEqual(h.run("case", "promote", TUE, now=f"{TUE}T09:00:00", check=False).returncode, 2)

    # ------------------------------------------------------------------ slice 4

    def test_export_feeds_the_job_hunt_tracker(self):
        # Given a week of scored cases, a Friday story and a Saturday redo
        h = self.claude_home()
        h.use_whisper()
        h.scored_week({MON: "2,2,2,2,2,2", TUE: "4,4,4,4,4,4", FRI: "3,3,3,3,3,3"}, self_scores="2,3,2,2,3,2")
        h.run("case", "daily", now=f"{SAT}T10:00:00", answers="Start now", extra=h.words(script()))
        h.score(SAT, "--self", "3,3,3,3,3,3")
        # When the learner exports since Monday
        out = h.run("case", "export", "--since", MON, now=f"{SUN}T09:00:00").stdout
        rows = list(csv.DictReader(io.StringIO(out)))
        # Then the CSV has exactly the Questions tab's columns
        self.assertEqual(out.splitlines()[0], "Question,Category,My rating (1-5),Next drill,Better answer (headline first),"
                                              "Company,Asked on,Times asked,Last drilled")
        from fdecoach.case_export import CATEGORIES
        self.assertTrue(rows)
        self.assertTrue(all(r["Category"] in CATEGORIES for r in rows))
        self.assertTrue(all(r["Better answer (headline first)"] for r in rows))
        # And the redone case counts as asked twice with its next drill date
        mon = h.session(MON)["case"]
        row = next(r for r in rows if r["Question"].startswith(mon["ask"]))
        self.assertEqual((row["Asked on"], row["Last drilled"], row["Times asked"]), (MON, SAT, "2"))
        self.assertEqual((row["My rating (1-5)"], row["Next drill"]), ("3", "2026-11-21"))
        self.assertIn(mon["company"], row["Question"])
        # And --stories prints the Friday story for the Stories tab
        out = h.run("case", "export", "--since", MON, "--stories", now=f"{SUN}T09:01:00").stdout
        stories = list(csv.DictReader(io.StringIO(out)))
        self.assertEqual(out.splitlines()[0], "Story,Clarity: ambiguity you framed,Alignment: who backed which path,"
                                              "Reality: what you tested,\"Execution: what shipped, with the number\",Best for")
        self.assertEqual([s["Story"] for s in stories], [case.STORY_DEFAULT])
        self.assertTrue(stories[0]["Clarity: ambiguity you framed"] and stories[0]["Best for"])

    def test_private_names_are_flagged_and_never_reach_claude(self):
        # Given a private name in the local config
        h = self.claude_home()
        h.use_whisper()
        h.run("config", "--set", 'case.private_names=["Globex"]', "--set", "learner_context=Data engineer at Globex",
              now=f"{MON}T05:00:00")
        log = h.dir / "prompts.log"
        h.gen(MON, "--brief", "like my Globex billing project", extra={"FAKE_CLAUDE_PROMPT_LOG": str(log)})
        writer = log.read_text()
        self.assertIn("like my [name] billing project", writer)
        self.assertNotIn("Globex", writer)
        # When a transcript names it and a company the brief did not contain
        words = script()
        for i, w in enumerate(("At", "Globex", "and", "Initech", "Bank", "we", "learned", "this.")):
            words[20 + i][2] = w
        h.record(MON, extra=dict(h.words(words), FAKE_CLAUDE_PROMPT_LOG=str(log)))
        h.score(MON, "--self", "3,3,3,3,3,3")
        # Then the scorecard flags both and reminds the learner to anonymize
        page = Path(h.run("case", "scorecard", "--date", MON, now=f"{MON}T08:05:00").stdout.strip()).read_text()
        self.assertIn("Private name in the transcript: \u201cGlobex\u201d", page)
        self.assertIn("\u201cInitech Bank\u201d is not in the brief", page)
        out = json.loads(h.score(MON, "--json").stdout)
        self.assertEqual(len(out["name_check"]), 2)
        # And the coach's prompt has the private name redacted
        coach = [p for p in log.read_text().split("\n=====\n") if "# Coach rubric" in p]
        self.assertTrue(coach)
        self.assertNotIn("Globex", "".join(coach))
        self.assertIn("At [name] and Initech Bank", coach[0])

    def test_human_scores_calibrate_the_coach(self):
        # Given four videos a human scored lower than the coach
        h = self.claude_home()
        h.use_whisper()
        h.scored_week({MON: "4,4,4,4,4,4", TUE: "4,4,4,4,4,4", WED: "4,4,4,4,4,4", THU: "4,4,4,4,4,4"},
                      self_scores="4,3,4,3,4,3")
        for day in (MON, TUE, WED, THU):
            h.run("case", "human-score", day, "--scores", "3,3,3,3,3,2", "--by", "Mentor A", "--hire", "no",
                  now=f"{day}T20:00:00")
        bad = h.run("case", "human-score", FRI, "--scores", "3,3,3,3,3,3", "--by", "Mentor A", now=f"{FRI}T20:00:00",
                    check=False)
        self.assertEqual(bad.returncode, 2)
        # When the Sunday review runs
        out = json.loads(h.run("case", "review", now=f"{SUN}T10:00:00").stdout)
        page = Path(out["page"]).read_text()
        # Then it shows how often the learner, the coach and humans agree
        self.assertIn("<td>the coach and humans</td><td class='num'>24</td><td class='num'>0%</td><td class='num'>83%</td>", page)
        self.assertIn("<td>you and humans</td><td class='num'>24</td>", page)
        # And it warns that the coach drifts generous
        self.assertTrue(out["calibration_warning"])
        self.assertAlmostEqual(out["coach_drift"], 1.17, places=2)
        self.assertIn("The coach averages +1.17 above humans", page)
        # And the next coach prompt gets those videos as calibration anchors
        log = h.dir / "prompts.log"
        h.record(NEXT_MON, extra=dict(h.words(script()), FAKE_CLAUDE_PROMPT_LOG=str(log)))
        prompt = next(p for p in log.read_text().split("\n=====\n") if "# Coach rubric" in p)
        self.assertIn("# Calibration anchors", prompt)
        self.assertIn(f"{MON}, ", prompt)
        self.assertIn("humans storytelling 3", prompt)

    def test_every_scenario_has_one_test_and_back(self):
        wanted = {scenario_test_name(s) for s in scenarios()} | {"test_every_scenario_has_one_test_and_back"}
        have = {n for n in dir(self) if n.startswith("test_")}
        self.assertEqual(wanted - have, set(), "scenarios without a test")
        self.assertEqual(have - wanted, set(), "tests without a scenario")


if __name__ == "__main__":
    unittest.main()
