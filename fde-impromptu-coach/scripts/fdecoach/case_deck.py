"""Case Drill deck (the same blue/Calibri look as the other practices). QuickTime records the
camera while it plays.

Slides: intro (the fix carried from the last scorecard, this week's focus) · the opener (Monday to
Thursday: one interview classic, seen only on its slide, asked by the receiver of the phase) · cold
brief (phase 3 only: the case appears here, two minutes to prepare) · the story (phase 1 shows the
seven beats, phase 2 the four cue words, phase 3 nothing) with, from phase 2, an interruption slide
at a random point 90-150 s in · reset · three follow-ups, each seen only on its own slide · the
question back ("Do you have any questions for us?" on Fridays) · closing.

`slide_plan` is the single timeline: the recorder's length, the YouTube chapters and the
speaking windows the delivery metrics measure all come from it.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches

from .case import (
    BEATS, CUE_WORDS, DEFAULT_CARRY_FIX, HEADLINE_BY_SECONDS, HEADLINE_ELITE_SECONDS,
    PHASES, SEATS, asked_by, is_story, listener_role, story_beats,
)
from .deck import (BAR_H, BAR_Y, BLUE, BLUE_SOFT, BLUE_TINT, CONTENT_W, GRAY, GRAY_LIGHT, MARGIN, NAVY, SLIDE_H,
                   SLIDE_W, _background, _ensure_use_timings, _notes, _rect, _register_notes_master, _spoiler_guard,
                   _text, _timer, fit_font_size, make_show_copy, set_auto_animations, set_transition)

HEADER = "CASE DRILL"
SEAT_LABELS = dict(SEATS)
HEADLINE_BY = HEADLINE_BY_SECONDS   # seconds into the story: the headline window closes at 0:30


def _c(cfg: Dict[str, Any]) -> Dict[str, Any]:
    return cfg.get("case", {})


def slide_plan(session: Dict[str, Any], cfg: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Every timed slide in order (the closing slide has no timer). The opener slide comes from the
    session, never from today's settings, so a session recorded before openers keeps its timeline."""
    c = _c(cfg)
    plan: List[Dict[str, Any]] = [{"kind": "intro", "seconds": int(c.get("intro_seconds", 15))}]
    opener = session.get("opener") or {}
    if opener.get("classic"):
        plan.append({"kind": "opener", "seconds": int(opener.get("seconds") or 90)})
    if session.get("cold"):
        plan.append({"kind": "cold", "seconds": int(c.get("cold_brief_seconds", 120))})
    story = int(session["story_seconds"])
    at = session.get("interrupt_at")
    if at:
        plan += [{"kind": "story", "seconds": int(at), "part": 1},
                 {"kind": "interruption", "seconds": int(c.get("interruption_seconds", 30))},
                 {"kind": "story", "seconds": story - int(at), "part": 2}]
    else:
        plan.append({"kind": "story", "seconds": story, "part": 0})
    plan.append({"kind": "reset", "seconds": int(c.get("reset_seconds", 15))})
    for i in range(1, len(session.get("follow_ups") or []) + 1):
        plan.append({"kind": "follow_up", "seconds": int(c.get("follow_up_seconds", 75)), "index": i})
    plan.append({"kind": "question_back", "seconds": int(c.get("question_back_seconds", 30))})
    return plan


def slide_durations(session: Dict[str, Any], cfg: Dict[str, Any]) -> List[int]:
    return [int(p["seconds"]) for p in slide_plan(session, cfg)]


def default_durations(cfg: Dict[str, Any]) -> List[int]:
    """A typical phase 1 session, for prompts that run before a deck exists."""
    return slide_durations({"story_seconds": PHASES[1]["story"], "follow_ups": [{}, {}, {}]}, cfg)


def windows(session: Dict[str, Any], cfg: Dict[str, Any], offset: float = 0.0) -> Dict[str, Any]:
    """Recording-time windows (seconds from the start of the video) for each part the learner speaks."""
    t = float(offset)
    out: Dict[str, Any] = {"opener": None, "story": [], "interruption": None, "follow_ups": [], "question_back": None}
    for p in slide_plan(session, cfg):
        span = (t, t + p["seconds"])
        if p["kind"] == "opener":
            out["opener"] = span
        elif p["kind"] == "story":
            out["story"].append(span)
        elif p["kind"] == "interruption":
            out["interruption"] = span
        elif p["kind"] == "follow_up":
            out["follow_ups"].append(span)
        elif p["kind"] == "question_back":
            out["question_back"] = span
        t += p["seconds"]
    out["end"] = t
    return out


def chapters(session: Dict[str, Any], cfg: Dict[str, Any], offset: float = 0.0) -> List[Tuple[int, str]]:
    """YouTube chapters: Intro, Opener (when there is one), Story, Follow-up 1-3, Question back (the cold
    brief rides in the intro or the opener, the interruption in the story)."""
    w = windows(session, cfg, offset)
    marks = [(0, "Intro")]
    if w["opener"]:
        marks.append((int(w["opener"][0]), "Opener"))
    marks.append((int(w["story"][0][0]), "Story"))
    marks += [(int(s), f"Follow-up {i}") for i, (s, _) in enumerate(w["follow_ups"], 1)]
    marks.append((int(w["question_back"][0]), "Question back"))
    return marks


# --------------------------------------------------------------------------- slides

def _mmss(seconds: int) -> str:
    return f"{seconds // 60}:{seconds % 60:02d}"


def _label(s, text: str) -> None:
    _text(s, MARGIN, 0.7, CONTENT_W, 0.35, [(text.upper(), {"size": 14, "bold": True, "color": BLUE, "spacing": 150})])


def _timed(s, seconds: int, label: str, cue: Optional[Tuple[int, str]] = None) -> None:
    effects = _timer(s, seconds, label=label, ticks=False, cue=cue)
    set_transition(s, seconds * 1000)
    set_auto_animations(s, effects)


def _listener(session: Dict[str, Any]) -> Tuple[str, str]:
    lst = (session.get("case") or {}).get("listener") or {}
    return str(lst.get("role") or "the listener"), str(lst.get("cares") or "")


def _intro_slide(prs, session: Dict[str, Any], stats: Dict[str, Any], seconds: int) -> None:
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _background(s)
    _label(s, f"{HEADER}  ·  Phase {session['phase']}  ·  {session.get('phase_name', '')}")
    _text(s, MARGIN, 1.3, 8.0, 1.1, [(f"Day {session['day_number']}", {"size": 60, "color": NAVY})],
          anchor=MSO_ANCHOR.BOTTOM)
    date = dt.date.fromisoformat(session["date"])
    redo = f"  ·  redo of {dt.date.fromisoformat(session['redo_of']).strftime('%A')}" if session.get("redo_of") else ""
    _text(s, MARGIN, 2.5, 8.3, 0.5, [(f"{date.strftime('%A %d %B %Y')}  ·  {session.get('domain_label', '')}{redo}",
                                      {"size": 22, "color": GRAY})])
    role, cares = _listener(session)
    company = (session.get("case") or {}).get("company", "")
    who = f"Your story  ·  to the {role}" if is_story(session) else f"{company}  ·  to the {role}"
    if session.get("cold"):
        who = f"Cold case  ·  to the {role}"
    _text(s, MARGIN, 3.15, 8.3, 0.5, [(who, {"size": 22, "bold": True, "color": NAVY})], name="Listener")
    fix = session.get("carry_fix") or DEFAULT_CARRY_FIX
    runs = [("Carry today:  ", {"size": 18, "bold": True, "color": BLUE}), (fix, {"size": 18, "color": NAVY})]
    if session.get("focus"):
        runs += [("This week's focus:  ", {"size": 16, "bold": True, "color": BLUE, "newline": True, "space_before": 8}),
                 (session["focus"], {"size": 16, "color": NAVY})]
    _text(s, MARGIN, 3.95, 8.3, 1.9, runs, line_spacing=1.1, name="Fix")
    px, pw = 9.4, SLIDE_W - MARGIN - 9.4
    _rect(s, px, 1.35, pw, 2.2, BLUE_TINT)
    _text(s, px, 1.6, pw, 0.9, [(str(int(stats.get("current", 0))), {"size": 54, "bold": True, "color": BLUE})],
          align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    _text(s, px, 2.5, pw, 0.35, [("weekday streak", {"size": 14, "color": NAVY})], align=PP_ALIGN.CENTER)
    arc = ("opener · story · follow-ups · question" if (session.get("opener") or {}).get("classic")
           else "story · 3 follow-ups · 1 question")
    _text(s, px, 3.0, pw, 0.35, [(arc, {"size": 12, "color": GRAY_LIGHT})], align=PP_ALIGN.CENTER)
    _timed(s, seconds, f"Starting in {seconds} seconds. Stand tall, eyes on the lens.")
    _notes(s, "The camera is recording. The case card is in reach, not in hand.")


OPENER_SHAPE = (("Headline", "answer in one sentence"), ("Proof", "one result with a number"),
                ("Bridge", "why this role, then stop"))


def _opener_slide(prs, session: Dict[str, Any], seconds: int) -> None:
    """One interview classic, asked by the receiver of the phase, before the case. Phase 1 shows the
    headline, proof and bridge shape, phase 2 the three cue words, phase 3 nothing."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _background(s)
    op = session["opener"]
    rec = op.get("receiver") or {}
    role = str(rec.get("role") or "interviewer")
    _label(s, f"Opener  ·  an interview classic  ·  {_mmss(seconds)}")
    _text(s, MARGIN, 1.25, CONTENT_W, 0.5, [(f"TO THE {role.upper()}", {"size": 18, "bold": True, "color": BLUE}),
                                            (f"  ·  cares about {rec['cares']}" if rec.get("cares") else "",
                                             {"size": 18, "color": GRAY})], name="Receiver")
    top = 1.8
    if op.get("target"):
        _text(s, MARGIN, top, CONTENT_W, 0.4, [("The role:  ", {"size": 16, "bold": True, "color": BLUE}),
                                               (str(op["target"]), {"size": 16, "color": NAVY})], name="Role")
        top = 2.25
    text = str(op.get("text") or op.get("question") or "")
    size = fit_font_size(text, CONTENT_W, 1.9, sizes=(48, 44, 40, 36, 32, 28))
    _text(s, MARGIN, top, CONTENT_W, 1.9, [(text, {"size": size, "bold": True, "color": NAVY})],
          anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.05, name="Opener")
    screen = PHASES[int(session.get("phase", 1))]["screen"]
    if screen == "beats":
        gap = 0.2
        w = (CONTENT_W - 2 * gap) / 3
        for i, (name, hint) in enumerate(OPENER_SHAPE):
            x = MARGIN + i * (w + gap)
            _rect(s, x, 4.45, w, 1.15, BLUE_TINT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, name=f"Shape {i + 1}")
            _text(s, x, 4.6, w, 0.45, [(name, {"size": 20, "bold": True, "color": NAVY})], align=PP_ALIGN.CENTER)
            _text(s, x, 5.08, w, 0.4, [(hint, {"size": 15, "color": GRAY})], align=PP_ALIGN.CENTER)
    elif screen == "cues":
        _text(s, MARGIN, 4.5, CONTENT_W, 1.0, [("  /  ".join(name for name, _ in OPENER_SHAPE),
                                                {"size": 36, "bold": True, "color": NAVY})],
              align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="Cue words")
    _timed(s, seconds, "Opener", cue=(max(5, seconds - 15), "Bridge, then stop"))
    _notes(s, "Answer in your first sentence. One result with a number. Bridge to this role, then stop.")


def _cold_slide(prs, session: Dict[str, Any], seconds: int) -> None:
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _background(s)
    c = session.get("case") or {}
    role, cares = _listener(session)
    _label(s, f"Cold brief  ·  {_mmss(seconds)} to prepare")
    _text(s, MARGIN, 1.25, CONTENT_W, 0.5, [(c.get("company", ""), {"size": 26, "bold": True, "color": NAVY}),
                                            (f"   {c.get('company_profile', '')}", {"size": 16, "color": GRAY})])
    body = [("Situation  ", {"size": 17, "bold": True, "color": BLUE}), (c.get("situation", ""), {"size": 17, "color": NAVY}),
            ("Data  ", {"size": 17, "bold": True, "color": BLUE, "newline": True, "space_before": 8}),
            (c.get("data_reality", ""), {"size": 17, "color": NAVY}),
            ("Constraint  ", {"size": 17, "bold": True, "color": BLUE, "newline": True, "space_before": 8}),
            (c.get("constraint", ""), {"size": 17, "color": NAVY}),
            ("Listener  ", {"size": 17, "bold": True, "color": BLUE, "newline": True, "space_before": 8}),
            (f"{role}. Goal: {cares}", {"size": 17, "color": NAVY}),
            ("Ask  ", {"size": 17, "bold": True, "color": BLUE, "newline": True, "space_before": 8}),
            (c.get("ask", ""), {"size": 17, "bold": True, "color": NAVY})]
    _text(s, MARGIN, 1.95, CONTENT_W, 3.9, body, line_spacing=1.08, name="Brief")
    _timed(s, seconds, "Prepare in silence: think in the spine")
    _notes(s, "Phase 3 cold case: two minutes, then the story starts on its own.")


def _spine_strip(s, y: float, story_seconds: int = 300, case_obj: Optional[Dict[str, Any]] = None) -> None:
    """The seven beats as a row of boxes scaled to `story_seconds`; the four CARE beats sit on a tinted band."""
    beats = story_beats(story_seconds, case_obj)
    n = len(beats)
    gap = 0.12
    w = (CONTENT_W - gap * (n - 1)) / n
    _rect(s, MARGIN + 2 * (w + gap) - 0.06, y - 0.42, 4 * w + 3 * gap + 0.12, 1.62, BLUE_TINT)
    _text(s, MARGIN + 2 * (w + gap), y - 0.38, 4 * w + 3 * gap, 0.3,
          [("CARE", {"size": 12, "bold": True, "color": BLUE, "spacing": 200})], align=PP_ALIGN.CENTER)
    for i, (_, name, secs, _) in enumerate(beats):
        x = MARGIN + i * (w + gap)
        _rect(s, x, y, w, 1.05, BLUE_SOFT if 2 <= i <= 5 else BLUE_TINT, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
              name=f"Beat {i + 1}")
        _text(s, x, y + 0.12, w, 0.45, [(f"{i + 1} · {name}", {"size": 17, "bold": True, "color": NAVY})],
              align=PP_ALIGN.CENTER)
        _text(s, x, y + 0.6, w, 0.35, [(f"{secs} s", {"size": 14, "color": GRAY})], align=PP_ALIGN.CENTER)


def _headline_mark(s, seconds: int) -> None:
    if seconds <= HEADLINE_BY:
        return
    x = MARGIN + CONTENT_W * HEADLINE_BY / seconds
    _rect(s, x - 0.012, BAR_Y - 0.08, 0.024, BAR_H + 0.16, NAVY, name="Headline mark")
    _text(s, x - 0.9, BAR_Y + 0.2, 1.8, 0.3, [("headline by 0:30", {"size": 11, "color": GRAY})],
          align=PP_ALIGN.CENTER)


def _story_slide(prs, session: Dict[str, Any], cfg: Dict[str, Any], seconds: int, part: int) -> None:
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _background(s)
    ph = PHASES[int(session["phase"])]
    total = int(session["story_seconds"])
    role, cares = _listener(session)
    if part == 2:
        _label(s, f"The story, continued  ·  {_mmss(seconds)} left")
    else:
        variant = {"csuite": "  ·  C-suite", "deep": "  ·  Deep dive with a technical panel"}.get(session.get("variant", ""), "")
        _label(s, f"The story  ·  {_mmss(total)}{variant}")
    _text(s, MARGIN, 1.25, CONTENT_W, 0.5, [(f"TO THE {role.upper()}", {"size": 18, "bold": True, "color": BLUE}),
                                            (f"  ·  goal: {cares}" if cares else "", {"size": 18, "color": GRAY})],
          name="Listener")
    ask = (session.get("case") or {}).get("ask", "")
    if ask and ph["screen"] != "none":
        size = fit_font_size(ask, CONTENT_W, 0.9, sizes=(28, 26, 24, 22))
        _text(s, MARGIN, 1.85, CONTENT_W, 0.9, [(ask, {"size": size, "color": NAVY})], name="Ask")
    if ph["screen"] == "beats":
        _spine_strip(s, 3.45, story_seconds=total, case_obj=session.get("case"))
    elif ph["screen"] == "cues":
        _text(s, MARGIN, 3.0, CONTENT_W, 1.6, [("  /  ".join(CUE_WORDS), {"size": 44, "bold": True, "color": NAVY})],
              align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="Cue words")
    cue_s = int(_c(cfg).get("wrap_up_cue_seconds", 30))
    cue = (max(5, seconds - cue_s), "Wrap up") if part in (0, 2) else None
    if part in (0, 1):
        _headline_mark(s, seconds)
    _timed(s, seconds, "The story" if part != 2 else "The story, continued", cue=cue)
    _notes(s, f"Hook, headline by 0:{HEADLINE_BY:02d} (0:{HEADLINE_ELITE_SECONDS:02d} for top-1%), then Clarity, "
              "Alignment, Reality, Execution, and end on a real choice.")


def _interruption_slide(prs, session: Dict[str, Any], seconds: int) -> None:
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _background(s)
    role, _ = _listener(session)
    _label(s, f"Interruption  ·  the {role}")
    line = f"\u201c{session.get('interruption', '')}\u201d"
    size = fit_font_size(line, CONTENT_W, 2.4, sizes=(48, 44, 40, 36, 32))
    _text(s, MARGIN, 1.6, CONTENT_W, 2.4, [(line, {"size": size, "bold": True, "color": NAVY})],
          anchor=MSO_ANCHOR.MIDDLE, name="Interruption")
    _text(s, MARGIN, 4.4, CONTENT_W, 0.5, [("Answer in 30 seconds, then pick the story up where you left it.",
                                            {"size": 20, "color": BLUE})])
    _timed(s, seconds, "Interruption")
    _notes(s, "First sentence answers. Then back to the story.")


def _reset_slide(prs, seconds: int) -> None:
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _background(s)
    _label(s, "Reset")
    _text(s, MARGIN, 1.6, CONTENT_W, 1.0, [("Breathe out. Three follow-ups next.", {"size": 34, "color": NAVY})])
    _text(s, MARGIN, 2.8, CONTENT_W, 1.0, [("First sentence answers the question. Concede what is true, hold what "
                                            "matters, end on a next step.", {"size": 20, "color": GRAY})],
          line_spacing=1.1)
    _timed(s, seconds, "Reset")
    _notes(s, "Keep recording.")


def _follow_up_slide(prs, session: Dict[str, Any], i: int, seconds: int) -> None:
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _background(s)
    q = session["follow_ups"][i - 1]
    seat = str(q.get("seat", ""))
    tone = {"friendly": "Friendly", "skeptical": "Skeptical", "panel": "Panel"}[PHASES[int(session["phase"])]["tone"]]
    _label(s, f"Follow-up {i} of {len(session['follow_ups'])}  ·  {SEAT_LABELS.get(seat, '')}  ·  {tone}")
    _text(s, MARGIN, 1.3, CONTENT_W, 0.5, [(f"The {asked_by(session, seat)} asks", {"size": 18, "bold": True,
                                                                                    "color": BLUE})], name="Asked by")
    size = fit_font_size(q["text"], CONTENT_W, 3.0, sizes=(40, 38, 36, 34, 32, 30, 28))
    _text(s, MARGIN, 1.9, CONTENT_W, 3.0, [(q["text"], {"size": size, "color": NAVY})], anchor=MSO_ANCHOR.MIDDLE,
          line_spacing=1.05, name="Follow-up")
    _timed(s, seconds, f"Follow-up {i}", cue=(max(5, seconds - 15), "Next step, then stop"))
    _notes(s, "Answer in the first sentence, then the reason, then a next step. Under 60 seconds.")


def _question_back_slide(prs, session: Dict[str, Any], seconds: int) -> None:
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _background(s)
    if session.get("question_back"):
        # Friday: the interviewer closes with interview classic 10.
        _label(s, f"Questions for us  ·  {_mmss(seconds)}")
        _text(s, MARGIN, 1.3, CONTENT_W, 0.5, [(f"The {listener_role(session)} asks", {"size": 18, "bold": True,
                                                                                       "color": BLUE})])
        _text(s, MARGIN, 1.9, CONTENT_W, 1.8, [(str(session["question_back"]), {"size": 44, "bold": True, "color": NAVY})],
              anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.05, name="Question back")
        if PHASES[int(session.get("phase", 1))]["screen"] != "none":
            _text(s, MARGIN, 4.1, CONTENT_W, 0.9, [(
                "Ask one real question: about their problem, how they decide, or what would make them hesitate "
                "about you.", {"size": 20, "color": GRAY})], line_spacing=1.1)
        _timed(s, seconds, "Questions for us")
        _notes(s, "One real question. Not 'no, you covered everything'.")
        return
    _label(s, f"Your question back  ·  {_mmss(seconds)}")
    line = f"Ask the {listener_role(session)} one question that moves the decision forward."
    _text(s, MARGIN, 1.7, CONTENT_W, 2.2, [(line, {"size": 40, "color": NAVY})], anchor=MSO_ANCHOR.MIDDLE,
          line_spacing=1.05, name="Question back")
    _timed(s, seconds, "Question back")
    _notes(s, "A real question: a decision, a date, an owner. Not 'any questions?'.")


def _closing_slide(prs, session: Dict[str, Any]) -> None:
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _background(s)
    _label(s, "Session complete")
    _text(s, MARGIN, 1.2, CONTENT_W, 0.9, [("That\u2019s today\u2019s case.", {"size": 44, "color": NAVY})])
    scores = ("six scores, one for the opener, one fix" if (session.get("opener") or {}).get("classic")
              else "six scores, one fix")
    _text(s, MARGIN, 2.15, CONTENT_W, 0.6, [(
        f"Recording stops on its own. Next: score yourself blind ({scores}), then open the scorecard.",
        {"size": 18, "color": GRAY})])
    runs = []
    opener = session.get("opener") or {}
    if opener.get("classic"):
        runs += [("Opener.  ", {"size": 16, "bold": True, "color": BLUE}),
                 (str(opener.get("text") or ""), {"size": 16, "color": NAVY})]
    for i, q in enumerate(session.get("follow_ups") or [], 1):
        runs.append((f"{i}.  ", {"size": 16, "bold": True, "color": BLUE, "newline": True,
                                 "space_before": 8 if i > 1 or runs else 0}))
        runs.append((q["text"], {"size": 16, "color": NAVY}))
    _text(s, MARGIN, 3.0, CONTENT_W, 3.5, runs, line_spacing=1.05, name="Follow-ups")
    set_transition(s, None)


def build_deck(session: Dict[str, Any], stats: Dict[str, Any], cfg: Dict[str, Any], out_dir: Path) -> Tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    prs = Presentation()
    prs.slide_width = Emu(int(Inches(SLIDE_W)))
    prs.slide_height = Emu(int(Inches(SLIDE_H)))
    for p in slide_plan(session, cfg):
        k, secs = p["kind"], int(p["seconds"])
        if k == "intro":
            _intro_slide(prs, session, stats, secs)
        elif k == "opener":
            _opener_slide(prs, session, secs)
        elif k == "cold":
            _cold_slide(prs, session, secs)
        elif k == "story":
            _story_slide(prs, session, cfg, secs, int(p["part"]))
        elif k == "interruption":
            _interruption_slide(prs, session, secs)
        elif k == "reset":
            _reset_slide(prs, secs)
        elif k == "follow_up":
            _follow_up_slide(prs, session, int(p["index"]), secs)
        elif k == "question_back":
            _question_back_slide(prs, session, secs)
    _closing_slide(prs, session)
    _register_notes_master(prs)
    _ensure_use_timings(prs)
    _spoiler_guard(prs)
    cp = prs.core_properties
    cp.title = f"Case Drill \u2014 Day {session['day_number']} ({session['date']})"
    cp.author = "FDE Impromptu Coach"
    stem = f"{session['date']}_Case"
    pptx_path = out_dir / f"{stem}.pptx"
    tmp = out_dir / f".{stem}.tmp.pptx"
    prs.save(str(tmp))
    tmp.replace(pptx_path)
    ppsx_path = out_dir / f"{stem}.ppsx"
    make_show_copy(pptx_path, ppsx_path)
    return pptx_path, ppsx_path


def render_slide_pngs(session: Dict[str, Any], cfg: Dict[str, Any], out_dir: Path) -> List[Path]:
    """Unused: a video practice uploads its camera recording, not slides."""
    return []
