"""Case Drill: the Practice spec for the shared engine (practice.py), on camera, on weekdays
(case.days), plus the case card, the YouTube description and the public API.

Monday to Thursday a new case, Friday your own story, Saturday (case.redo_day) the week's
weakest case again with new follow-ups, Sunday (case.review_day) the review page, no camera.
Weekends never break the weekday streak (the engine's days filter).
"""
from __future__ import annotations

import datetime as dt
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from . import case, case_card, case_score, macos, practice, youtube
from .case_deck import build_deck, chapters, default_durations, render_slide_pngs, slide_durations
from .state import History, today

log = logging.getLogger("fdecoach")

GCAL_PREFIX = "fdecase"  # event ids: a-v and 0-9 only


def _describe(s: Dict[str, Any]) -> Dict[str, Any]:
    """What status and history show. The follow-ups and the opener stay hidden until the day is
    recorded, and a phase 3 cold case hides its brief too."""
    c = s.get("case") or {}
    hidden = s.get("cold") and not s.get("recorded")
    out = {"kind": s.get("kind"), "phase": s.get("phase"), "domain": s.get("domain_label"),
           "company": "cold case (on its slide)" if hidden else c.get("company"),
           "listener": (c.get("listener") or {}).get("role"), "story_seconds": s.get("story_seconds")}
    op = s.get("opener") or {}
    if op.get("classic"):
        out["opener"] = ({"classic": op["classic"], "question": op.get("question"), "asked_as": op.get("text")}
                         if s.get("recorded") else "hidden until its slide")
    if s.get("story_classic"):
        from .case_classics import classic
        out["story_question"] = classic(int(s["story_classic"]))["question"]
    if s.get("recorded"):
        out["follow_ups"] = [q.get("text") for q in s.get("follow_ups") or []]
        a = s.get("analysis") or {}
        out["analysis"] = {"status": a.get("status", "pending"), "transcript": a.get("transcript", "pending"),
                           "coach": a.get("coach", "pending")}
        out["self_scored"] = case_score.self_done(s)
    return out


def _on_ready(ctx, session: Dict[str, Any]) -> None:
    """The scheduled run opens the case card with the deck (and the draw.io map when configured)."""
    cc = ctx.cfg.get("case", {})
    page = case_card.write(ctx.paths, session, cfg=ctx.cfg)
    if cc.get("open_card_when_ready", True):
        macos.open_path(page)
    if cc.get("open_diagram_when_ready", False):
        diag = case_card.write_diagram(ctx.paths, session, cfg=ctx.cfg)
        if diag:
            macos.open_path(diag)


def _off_day(ctx, date: dt.date) -> Dict[str, Any]:
    """Saturday offers the redo of the week's weakest case; Sunday writes the review page."""
    from .case_review import weekend_run
    return weekend_run(ctx, date)


def build_metadata(session: Dict[str, Any], cfg: Dict[str, Any], marks: Optional[List[Tuple[int, str]]],
                   streak: int) -> Dict[str, Any]:
    yt = cfg.get("youtube", {})
    c = session.get("case") or {}
    story = case.is_story(session)
    what = "Your story" if story else f"{session.get('domain_label', '')} · {c.get('company', '')}"
    title = f"Case Drill · Day {session.get('day_number', '?')} · {what}"
    lines = ["Daily case drill: one analytics or applied-AI case, told with the story spine, then three follow-ups.",
             f"Streak {streak} weekday{'s' if streak != 1 else ''} · Phase {session.get('phase')} "
             f"{session.get('phase_name', '')}", ""]
    if marks:
        lines += [f"{m // 60}:{m % 60:02d} {label}" for m, label in marks]
        lines.append("")
    op = session.get("opener") or {}
    if op.get("classic"):
        lines += [f"Opener (interview classic {op['classic']}): {op.get('text', '')}", ""]
    if story:
        lines += ["Friday: one real project, anonymized, told for an interviewer. The brief stays off YouTube."]
        if session.get("story_classic"):
            from .case_classics import classic
            lines.append(f"Told as the answer to: {classic(int(session['story_classic']))['question']}")
    else:
        lst = c.get("listener") or {}
        lines += [f"Case: {c.get('company', '')}, a fictional company. {c.get('company_profile', '')}",
                  f"To: {lst.get('role', '')}", f"Ask: {c.get('ask', '')}", f"Constraint: {c.get('constraint', '')}"]
        if session.get("interruption"):
            lines.append(f"Interruption: {session['interruption']}")
    lines += ["", "Follow-ups"] + [f"{i}. {q.get('text', '')}" for i, q in enumerate(session.get("follow_ups") or [], 1)]
    lines += ["", "Fictional companies only; no client or employer data."]
    return {
        "snippet": {
            "title": youtube._clean(title, 100),
            "description": youtube._clean("\n".join(lines), 4900),
            "tags": ["case drill", "case interview", "system design", "applied ai", "forward deployed engineer"],
            "categoryId": str(yt.get("category_id", "27")),
        },
        "status": {"privacyStatus": yt.get("privacy_status", "private"), "selfDeclaredMadeForKids": False},
    }


SPEC = practice.Practice(
    key="case", title="Case Drill", cli="case", state_attr="case_state", file_stem="Case",
    gcal_prefix=GCAL_PREFIX, gcal_runtime_key="gcal_case_events", reminder_tag="[case]",
    event_summary="Case Drill not recorded yet: one case story, three follow-ups",
    ready_body="Today's case is ready: prepare off camera, then tell it on camera.",
    prompt_body="Prepare first: the case card just opened (about 10 minutes). Then about 10 minutes on camera: "
                "the story with the spine, three follow-ups you haven't seen, one question back.",
    generate=case.generate_content, session_fields=case.session_fields, build_deck=build_deck,
    render_pngs=render_slide_pngs, durations=default_durations, chapters=chapters, metadata=build_metadata,
    describe=_describe, media="video", cadence="daily", timeline=slide_durations, on_ready=_on_ready,
    off_day=_off_day, content_id="case_id", feedback=case_score.start, tick=case_score.tick,
)


# --------------------------------------------------------------------------- public API

def case_history(ctx) -> History:
    return practice.history(ctx.paths, SPEC, ctx.cfg)


def ensure_today(ctx, replace: bool = False, brief: str = "", source: Optional[str] = None,
                 classic: Optional[int] = None) -> Tuple[Dict[str, Any], bool]:
    options: Dict[str, Any] = {"brief": brief, "source": source}
    if classic:
        options["classic"] = int(classic)
    session, created = practice.ensure_today(ctx, SPEC, replace=replace, **options)
    if replace and created:
        stale = case_card.diagram_path(ctx.paths, session)
        if stale.exists():
            stale.unlink()
    return session, created


def set_classic(ctx, classic_id: int) -> Tuple[Dict[str, Any], bool]:
    """Ask a chosen interview classic today and keep the case: swap the opener (1, 2, 3, 4, 5, 8, 9), or
    reframe Friday's story (6, 7), then rebuild the deck. With no case yet, today's case is built with it."""
    from . import case_classics as cc
    from .state import file_lock
    date = practice.period(SPEC)
    with file_lock(ctx.paths, "generate", blocking=True):
        hist = case_history(ctx)
        session = hist.get(date)
        if session is not None:
            if session.get("recorded"):
                raise RuntimeError("Today's case is already recorded; its opener can't change.")
            n = case.check_classic(classic_id, str(session.get("kind") or "new"))
            if n in cc.STORY_CLASSICS:
                session["story_classic"] = n
                session.setdefault("case", {})["ask"] = case.story_ask(n)
            else:
                session["opener"] = cc.make_opener(hist, ctx.cfg, date, int(session.get("phase") or 1), n,
                                                   cc.target_for(ctx.cfg, str(session.get("brief") or ""),
                                                                 str(session.get("target_role") or "")))
            pptx, ppsx = SPEC.build_deck(session, practice.streaks(hist, date), ctx.cfg, ctx.paths.decks)
            with file_lock(ctx.paths, "history", blocking=True):
                practice._put(hist, session, pptx, ppsx)
            return session, False
    return ensure_today(ctx, classic=classic_id)


def daily(ctx, from_prompt: bool = False) -> Dict[str, Any]:
    return practice.daily(ctx, SPEC, from_prompt=from_prompt)


def run_session(ctx, force: bool = False, max_tries: int = 2) -> Dict[str, Any]:
    return practice.run_session(ctx, SPEC, force=force, max_tries=max_tries)


def upload_pending(ctx, interactive: bool = False) -> List[str]:
    return practice.upload_pending(ctx, SPEC, interactive=interactive)


def status(ctx) -> Dict[str, Any]:
    st = practice.status(ctx, SPEC)
    hist = case_history(ctx)
    date = today()
    st["phase"] = {"current": case.current_phase(hist), "name": case.PHASES[case.current_phase(hist)]["name"]}
    st["program_week"] = case.program_week(hist, date)
    st["carry_fix"] = case.last_fix(hist, date + dt.timedelta(days=1))
    st["focus"] = case.week_focus(hist, date)
    st["kind_today"] = case.kind_for(ctx.cfg, date)
    return st


def history_rows(ctx, limit: int = 14) -> List[Dict[str, Any]]:
    rows = practice.history_rows(ctx, SPEC, limit=limit)
    for r in rows:
        r.pop("paragraph", None)   # a case has no reading text
    return rows


def prep(ctx, open_page: bool = True, open_diagram: bool = False, refresh_diagram: bool = False) -> Dict[str, Any]:
    """Build (or reuse) today's case and write its card and companion draw.io problem-space map."""
    session, created = ensure_today(ctx)
    force = created or refresh_diagram
    page = case_card.write(ctx.paths, session, cfg=ctx.cfg, force_diagram=force)
    diag = case_card.write_diagram(ctx.paths, session, cfg=ctx.cfg)
    hidden = case_card._cold_hidden(session)
    if open_page:
        macos.open_path(page)
    if open_diagram and diag:
        macos.open_path(diag)
    out = {"day": session["day_number"], "date": session["date"], "created": created, "kind": session.get("kind"),
           "phase": session.get("phase"), "domain": session.get("domain_label"),
           "company": "cold case (on its slide)" if hidden else (session.get("case") or {}).get("company"),
           "page": str(page), "diagram": str(diag) if diag else None, "recorded": bool(session.get("recorded"))}
    if (session.get("opener") or {}).get("classic"):
        out["opener"] = "an interview classic before the story, hidden until its slide"
    if session.get("story_classic"):
        from .case_classics import classic
        out["story_question"] = classic(int(session["story_classic"]))["question"]
    return out


def card_page(ctx, session: Dict[str, Any]) -> Path:
    return case_card.card_path(ctx.paths, session)


def diagram_page(ctx, session: Dict[str, Any]) -> Path:
    return case_card.diagram_path(ctx.paths, session)
