"""Case Drill export for the job-hunt tracker: CSV on stdout, in exactly the tracker's columns.

`questions` (the Questions tab): every case prompt, follow-up and interruption asked since a date,
merged when the same question came back (a Saturday redo), with the learner's rating, when to drill
it next and the coach's better answer, headline first. `stories` (the Stories tab): the Friday
stories, retold through CARE by the coach's model answer.
"""
from __future__ import annotations

import csv
import datetime as dt
import io
from typing import Any, Dict, List, Optional

from .case import is_story
from .case_score import coach_path, scores_of, self_done
from .state import _read_json

QUESTION_COLUMNS = ("Question", "Category", "My rating (1-5)", "Next drill", "Better answer (headline first)",
                    "Company", "Asked on", "Times asked", "Last drilled")
STORY_COLUMNS = ("Story", "Clarity: ambiguity you framed", "Alignment: who backed which path",
                 "Reality: what you tested", "Execution: what shipped, with the number", "Best for")
CATEGORIES = ("Technical depth", "System design", "Customer & ambiguity", "Leadership & influence", "AI & agents",
              "Motivation & fit")
SEAT_CATEGORY = {"listener": "Customer & ambiguity", "skeptic": "Technical depth", "people": "Leadership & influence"}
AI_TECHNIQUES = {"rag", "agents", "nlp", "document_ai"}
NEXT_DRILL_DAYS = {1: 2, 2: 3, 3: 7, 4: 14, 5: 30}   # a weaker answer comes back sooner


def _hist(ctx):
    from .case_session import case_history
    return case_history(ctx)


def _rating(s: Dict[str, Any], key: Optional[str] = None) -> Optional[int]:
    mine = (s.get("self") or {}).get("scores") or (scores_of(s) if self_done(s) else {})
    if not mine:
        return None
    return int(mine[key]) if key else int(round(sum(mine.values()) / len(mine)))


def classic_rating(s: Dict[str, Any]) -> Optional[int]:
    from .case_classics import rating
    return rating(s)


def _sessions(ctx, since: dt.date) -> List[Dict[str, Any]]:
    hist = _hist(ctx)
    return [hist.sessions[k] for k in sorted(hist.sessions)
            if k >= since.isoformat() and hist.sessions[k].get("recorded")]


def question_rows(ctx, since: dt.date) -> List[Dict[str, Any]]:
    merged: Dict[str, Dict[str, Any]] = {}

    def add(question: str, category: str, rating: Optional[int], answer: str, company: str, date: str) -> None:
        row = merged.get(question)
        if row is None:
            merged[question] = {"Question": question, "Category": category, "My rating (1-5)": rating or "",
                                "Better answer (headline first)": answer, "Company": company, "Asked on": date,
                                "Times asked": 1, "Last drilled": date}
            return
        row["Times asked"] += 1
        row["Last drilled"] = date
        if rating:
            row["My rating (1-5)"] = rating
        if answer:
            row["Better answer (headline first)"] = answer

    for s in _sessions(ctx, since):
        coach = _read_json(coach_path(ctx.paths, dt.date.fromisoformat(s["date"])), {})
        ma = coach.get("model_answer") or {}
        c = s.get("case") or {}
        story = is_story(s)
        company = str(s.get("brief") or s.get("target_role") or "Case Drill")
        if story:
            brief = str(c.get("situation", "")).rstrip(".")
            add(f"Tell me about {brief[:1].lower() + brief[1:]}", "Leadership & influence", _rating(s),
                " ".join(x for x in (ma.get("headline"), ma.get("execution")) if x), company, s["date"])
        else:
            ai = bool(set(c.get("techniques") or []) & AI_TECHNIQUES)
            add(f"{c.get('ask', '')} ({c.get('company', '')}, to the {(c.get('listener') or {}).get('role', '')})",
                "AI & agents" if ai else "System design", _rating(s),
                " ".join(x for x in (ma.get("headline"), ma.get("open_loop")) if x), company, s["date"])
        op = s.get("opener") or {}
        if op.get("classic"):
            # One row per interview classic, merged across wordings: Times asked counts every wording.
            om = (coach.get("opener") or {}).get("model_answer") or {}
            add(str(op.get("question") or op.get("text") or ""), "Motivation & fit", classic_rating(s),
                " ".join(x for x in (om.get("headline"), om.get("proof"), om.get("bridge")) if x), company, s["date"])
        answers = coach.get("follow_up_answers") or []
        lead = _rating(s, "leadership")
        if s.get("interruption") and s.get("interrupt_at"):
            add(s["interruption"], "Customer & ambiguity", lead, coach.get("interruption_answer", ""), company, s["date"])
        for i, q in enumerate(s.get("follow_ups") or []):
            add(q["text"], SEAT_CATEGORY.get(q.get("seat"), "Customer & ambiguity"), lead,
                answers[i] if i < len(answers) else "", company, s["date"])
    rows = list(merged.values())
    for row in rows:
        r = row["My rating (1-5)"]
        last = dt.date.fromisoformat(row["Last drilled"])
        row["Next drill"] = (last + dt.timedelta(days=NEXT_DRILL_DAYS[int(r)])).isoformat() if r else ""
    return rows


def story_rows(ctx, since: dt.date) -> List[Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    for s in _sessions(ctx, since):
        if not is_story(s):
            continue
        coach = _read_json(coach_path(ctx.paths, dt.date.fromisoformat(s["date"])), {})
        ma = coach.get("model_answer") or {}
        brief = str((s.get("case") or {}).get("situation", ""))
        best_for = str(coach.get("best_for", ""))
        if coach.get("probes"):
            from .case_classics import COVERAGE_CLASSICS, label
            classics = [label(p) for p in coach["probes"] if p in COVERAGE_CLASSICS]
            if classics:
                best_for = f"{best_for}; answers: {', '.join(classics)}" if best_for else f"answers: {', '.join(classics)}"
        out[brief] = {"Story": brief, "Clarity: ambiguity you framed": ma.get("clarity", ""),
                      "Alignment: who backed which path": ma.get("alignment", ""),
                      "Reality: what you tested": ma.get("reality", ""),
                      "Execution: what shipped, with the number": ma.get("execution", ""),
                      "Best for": best_for}
    return list(out.values())


def to_csv(rows: List[Dict[str, Any]], columns) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(columns), lineterminator="\n", extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return buf.getvalue()


def export(ctx, since: dt.date, stories: bool = False) -> str:
    if stories:
        return to_csv(story_rows(ctx, since), STORY_COLUMNS)
    return to_csv(question_rows(ctx, since), QUESTION_COLUMNS)
