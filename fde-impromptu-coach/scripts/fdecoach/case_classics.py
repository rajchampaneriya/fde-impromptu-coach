"""Case Drill's interview classics: the ten questions every interview loop asks, as probe cards
(assets/opener_bank.json), practised inside Case Drill instead of as a practice of their own.

* Monday to Thursday (case.opener.days) one classic opens the case on its own slide, hidden until it
  appears. The first opener of a week is always "Tell us a bit about yourself"; the others come back by
  the export's spacing table (a weak answer sooner), never the same classic two openers running, and
  each repetition uses a new wording so the learner hears what is tested, not one sentence.
* The receiver gets more senior with the phase (a recruiter, a hiring manager, a VP with a Chief
  Architect) and the clock tightens (90, 75, 60 seconds by default).
* Friday's story is framed as classic 6 or 7, whichever the local story library covers less, and its
  question back is classic 10, "Do you have any questions for us?".
* The coverage table (which promoted story answers which classic), the summary of the learner's own
  growth data the coach checks a weakness or pressure answer against, and self read-back (how much of an
  opener repeats the last answer to the same classic) live here, so the scorecard, the growth report and
  the Sunday review read one source.

Friday briefs never leave local config: coverage shows only the coach-written `best_for` label, the date
and the score of a promoted story.
"""
from __future__ import annotations

import datetime as dt
import json
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .config import ASSETS_DIR, unslop_problems
from .state import History, _read_json, parse_days

BANK_FILE = ASSETS_DIR / "opener_bank.json"

OPENER_CLASSICS = (1, 2, 3, 4, 5, 8, 9)       # asked on the opener slide
ROTATING = (2, 3, 4, 5, 8, 9)                 # the first opener of a week is always 1
STORY_CLASSICS = (6, 7)                       # the Friday story answers one of these
CLOSE_CLASSIC = 10                            # the Friday question back
COVERAGE_CLASSICS = (1, 2, 5, 6, 7, 9)        # a story can be the proof for these
SELF_CLASSICS = (2, 9)                        # checked against the learner's growth data
POSITIONING_CLASSICS = (1, 4, 5, 8)           # checked against case.positioning
TARGET_CLASSICS = (3, 4, 5, 8)                # name the target role on the slide when one is known
ASSET_KEYS = ("positioning_line", "evidence_index", "self_evidence", "target_reason")
SLOTS = {1: "opener", 2: "opener", 3: "opener", 4: "opener", 5: "opener", 6: "story", 7: "story",
         8: "opener", 9: "opener", 10: "question_back"}
DEFAULT_SECONDS = (90, 75, 60)                # phases 1, 2, 3
DEFAULT_DAYS = ("Mon", "Tue", "Wed", "Thu")
QUESTION_BACK_INTERVIEW = "Do you have any questions for us?"
QUESTION_BACK_KINDS = {"their_problem": "Their problem", "how_they_decide": "How they decide",
                       "open_objection": "The open objection", "none": "No real question"}
OPENER_MOVES = {
    "opener_answer_first": {"label": "Answer first", "criterion": "The first sentence answers the question asked"},
    "opener_proof": {"label": "Proof with a number", "criterion": "One specific result with a number backs the claim"},
    "opener_receiver": {"label": "Fits the receiver", "criterion": "Framed for what this receiver cares about"},
    "opener_bridge": {"label": "Bridge", "criterion": "Ends on why this role, with a hook toward a strong story"},
}
SELF_MOVE = "calibrated_self"
SELF_MOVE_INFO = {"label": "Calibrated self",
                  "criterion": "The strength or weakness named matches the data, or comes with a practice and a measured trend"}
FIRST_CLAIM_TARGET = 10.0                     # seconds, in 4 of the last 5 openers
READBACK_FLAG = 40.0                          # percent of four-word phrases repeated from the last answer
STRONG_STORY = 4.0                            # a promoted story that covers a classic well

_BANK: Optional[Dict[str, Any]] = None


# --------------------------------------------------------------------------- the bank

def bank() -> Dict[str, Any]:
    global _BANK
    if _BANK is None:
        _BANK = json.loads(BANK_FILE.read_text(encoding="utf-8"))
    return _BANK


def classic(n: int) -> Dict[str, Any]:
    for card in bank()["classics"]:
        if card.get("id") == int(n):
            return card
    raise KeyError(f"no classic {n!r} in assets/opener_bank.json")


def label(n: int) -> str:
    return str(classic(n).get("label") or classic(n).get("question"))


def opener_move_keys(classic_id: int) -> Tuple[str, ...]:
    keys = tuple(OPENER_MOVES)
    return keys + ((SELF_MOVE,) if int(classic_id) in SELF_CLASSICS else ())


def move_info(key: str) -> Dict[str, str]:
    return SELF_MOVE_INFO if key == SELF_MOVE else OPENER_MOVES.get(key) or {"label": key, "criterion": ""}


def validate_opener_bank(data: Optional[Dict[str, Any]] = None) -> List[str]:
    """What is wrong with the probe cards: ids 1 to 10 in order, the slot each classic plays, 3 to 5
    distinct wordings, a shape, a trap, known assets, a receiver per phase, and Unslop-clean text."""
    data = bank() if data is None else data
    problems: List[str] = []
    cards = [c for c in data.get("classics") or [] if isinstance(c, dict)]
    if [c.get("id") for c in cards] != list(range(1, 11)):
        problems.append("classics must be ids 1 to 10, in order")
    receivers = data.get("receivers") or {}
    for phase in ("1", "2", "3"):
        r = receivers.get(phase) or {}
        if not (str(r.get("role") or "").strip() and str(r.get("cares") or "").strip()):
            problems.append(f"receivers.{phase}: role and cares are required")
    for c in cards:
        tag = f"classic {c.get('id')}"
        for field in ("key", "label", "question", "tests", "shape", "trap"):
            if not str(c.get(field) or "").strip():
                problems.append(f"{tag}: {field} is missing")
        if c.get("slot") != SLOTS.get(c.get("id")):
            problems.append(f"{tag}: slot must be {SLOTS.get(c.get('id'))}")
        wordings = [str(w) for w in c.get("wordings") or []]
        if not 3 <= len(wordings) <= 5:
            problems.append(f"{tag}: 3 to 5 wordings (has {len(wordings)})")
        if len({w.strip().lower() for w in wordings}) != len(wordings):
            problems.append(f"{tag}: a wording is repeated")
        assets = c.get("assets") or []
        if not assets:
            problems.append(f"{tag}: assets are missing")
        for asset in assets:
            if asset not in ASSET_KEYS:
                problems.append(f"{tag}: unknown asset {asset}")
        for text in [str(c.get(f) or "") for f in ("question", "tests", "shape", "trap")] + wordings:
            if "<" in text or ">" in text:
                problems.append(f"{tag}: angle bracket in {text[:40]!r}")
            for issue in unslop_problems(text):
                problems.append(f"{tag}: {issue} in {text[:40]!r}")
        for wording in wordings:
            if len(wording) > 140:
                problems.append(f"{tag}: wording over 140 characters: {wording[:40]!r}")
    return problems


# --------------------------------------------------------------------------- settings

def settings(cfg: Dict[str, Any]) -> Dict[str, Any]:
    o = (cfg.get("case") or {}).get("opener") or {}
    seconds = list(DEFAULT_SECONDS)
    for i, value in enumerate(list(o.get("seconds") or [])[:3]):
        try:
            seconds[i] = max(30, min(180, int(value)))
        except (TypeError, ValueError):
            pass
    return {"enabled": bool(o.get("enabled", True)), "days": o.get("days") or list(DEFAULT_DAYS),
            "seconds": seconds}


def opener_seconds(cfg: Dict[str, Any], phase: int) -> int:
    return int(settings(cfg)["seconds"][max(1, min(3, int(phase))) - 1])


def receiver(phase: int) -> Dict[str, str]:
    r = (bank().get("receivers") or {}).get(str(max(1, min(3, int(phase))))) or {}
    return {"role": str(r.get("role") or "Interviewer"), "cares": str(r.get("cares") or "")}


def is_opener_day(cfg: Dict[str, Any], date: dt.date, kind: str) -> bool:
    """Monday to Thursday by default: a new case (never Friday's story or the redo) on case.opener.days."""
    st = settings(cfg)
    if not st["enabled"] or kind != "new":
        return False
    try:
        days = parse_days(st["days"])
    except ValueError:
        days = parse_days(list(DEFAULT_DAYS))
    return days is None or date.weekday() in days


def target_for(cfg: Dict[str, Any], brief: str = "", role: str = "") -> str:
    """The role an answer is aimed at: today's brief, the month-3 target role, else the first of case.target_roles."""
    for value in (brief, role) + tuple((cfg.get("case") or {}).get("target_roles") or []):
        text = re.sub(r"\s+", " ", str(value or "")).strip().replace("<", "").replace(">", "")
        if text:
            return text[:120]
    return ""


# --------------------------------------------------------------------------- ratings and rotation

def _self_done(s: Dict[str, Any]) -> bool:
    mine = s.get("self") or {}
    return bool(mine.get("scores") or mine.get("skipped"))


def rating(s: Dict[str, Any]) -> Optional[int]:
    """How an opener went: the learner's blind opener score, else the coach's once the learner has
    scored blind (or skipped). Never the coach's before that."""
    mine = (s.get("opener_self") or {}).get("score")
    if isinstance(mine, int) and 1 <= mine <= 5:
        return mine
    if _self_done(s):
        coach = ((s.get("coach") or {}).get("opener") or {}).get("score")
        if isinstance(coach, int) and 1 <= coach <= 5:
            return coach
    return None


def _monday(date: dt.date) -> dt.date:
    return date - dt.timedelta(days=date.weekday())


def asked(hist: History, before: dt.date, recorded_only: bool = True) -> List[Tuple[dt.date, Dict[str, Any]]]:
    """(date, session) for every session before `before` that asked a classic on its opener slide."""
    out = []
    for key in sorted(hist.sessions):
        if key >= before.isoformat():
            continue
        s = hist.sessions[key]
        if not isinstance((s.get("opener") or {}).get("classic"), int):
            continue
        if recorded_only and not s.get("recorded"):
            continue
        out.append((dt.date.fromisoformat(key), s))
    return out


def next_drill(date: dt.date, s: Dict[str, Any]) -> dt.date:
    from .case_export import NEXT_DRILL_DAYS
    return date + dt.timedelta(days=NEXT_DRILL_DAYS[rating(s) or 3])


def pick_classic(hist: History, date: dt.date) -> int:
    """The first opener of a week is classic 1. Otherwise the most overdue of 2, 3, 4, 5, 8 and 9 by the
    export's spacing table (never asked comes first), never the classic of the last opener."""
    done = asked(hist, date)
    if not [s for d, s in done if d >= _monday(date) and s.get("kind") != "redo"]:
        return 1
    last = done[-1][1]["opener"]["classic"] if done else None

    def due(c: int) -> Tuple[dt.date, int, int]:
        rows = [(d, s) for d, s in done if s["opener"]["classic"] == c]
        if not rows:
            return dt.date.min, 0, ROTATING.index(c)
        d, s = rows[-1]
        return next_drill(d, s), len(rows), ROTATING.index(c)

    pool = [c for c in ROTATING if c != last] or list(ROTATING)
    return min(pool, key=due)


def wording_for(hist: History, classic_id: int, date: dt.date) -> Tuple[int, str]:
    """Each time a classic comes back it uses the next wording."""
    card = classic(classic_id)
    times = sum(1 for _, s in asked(hist, date) if s["opener"]["classic"] == int(classic_id))
    i = times % len(card["wordings"])
    return i, card["wordings"][i]


def make_opener(hist: History, cfg: Dict[str, Any], date: dt.date, phase: int, classic_id: Optional[int] = None,
                target: str = "") -> Dict[str, Any]:
    c = int(classic_id) if classic_id else pick_classic(hist, date)
    if c not in OPENER_CLASSICS:
        raise ValueError(f"classic {c} is not an opener")
    card = classic(c)
    i, text = wording_for(hist, c, date)
    return {"classic": c, "key": card["key"], "question": card["question"], "text": text, "wording": i,
            "receiver": receiver(phase), "seconds": opener_seconds(cfg, phase),
            "target": target if c in TARGET_CLASSICS else ""}


def redo_opener(hist: History, original: Dict[str, Any], date: dt.date, phase: int,
                cfg: Dict[str, Any]) -> Dict[str, Any]:
    """The Saturday redo asks the same classic again, in a wording not used that week."""
    c = int(original["classic"])
    card = classic(c)
    n = len(card["wordings"])
    monday = _monday(date).isoformat()
    used = set()
    for key, s in hist.sessions.items():
        op = s.get("opener") or {}
        if monday <= key < date.isoformat() and op.get("classic") == c:
            used.add(op.get("text"))
            if isinstance(op.get("wording"), int):
                used.add(card["wordings"][op["wording"] % n])
    start = int(original.get("wording") or 0)
    order = [(start + step) % n for step in range(1, n + 1)]
    i = next((k for k in order if card["wordings"][k] not in used), order[0])
    return {"classic": c, "key": card["key"], "question": card["question"], "text": card["wordings"][i],
            "wording": i, "receiver": receiver(phase), "seconds": opener_seconds(cfg, phase),
            "target": str(original.get("target") or "")}


# --------------------------------------------------------------------------- the evidence index

def library_path(paths) -> Any:
    return paths.case / "library.json"


def _average(scores: Any) -> Optional[float]:
    if not isinstance(scores, dict):
        return None
    values = [v for v in scores.values() if isinstance(v, (int, float)) and not isinstance(v, bool)]
    return sum(values) / len(values) if values else None


def _probes(entry: Dict[str, Any]) -> List[int]:
    return sorted({int(p) for p in entry.get("probes") or [] if isinstance(p, int) and p in COVERAGE_CLASSICS})


def coverage(paths) -> List[Dict[str, Any]]:
    """For each classic a story can prove (1, 2, 5, 6, 7 and 9): the strongest promoted story that answers
    it (its date, the coach's best_for label and its average), or None. Briefs are never included."""
    lib = _read_json(library_path(paths), {"stories": []})
    entries = [e for e in (lib.get("stories") if isinstance(lib, dict) else None) or [] if isinstance(e, dict)]
    rows = []
    for c in COVERAGE_CLASSICS:
        matches = [(e, _average(e.get("scores"))) for e in entries if c in _probes(e)]
        best = max(matches, key=lambda m: (m[1] if m[1] is not None else -1.0, str(m[0].get("date") or "")),
                   default=None)
        story = None
        if best:
            entry, avg = best
            story = {"date": entry.get("date"), "best_for": str(entry.get("best_for") or ""),
                     "average": round(avg, 2) if avg is not None else None}
        rows.append({"classic": c, "label": label(c), "question": classic(c)["question"], "story": story,
                     "stories": len(matches),
                     "strong": sum(1 for _, avg in matches if avg is not None and avg >= STRONG_STORY)})
    return rows


def story_classic_for(paths, hist: History, date: dt.date) -> int:
    """Friday's framing: classic 6 or 7, whichever has fewer strong stories (then fewer stories); a tie
    alternates with the number of Fridays told."""
    rows = {r["classic"]: r for r in coverage(paths)}
    six, seven = (rows[6]["strong"], rows[6]["stories"]), (rows[7]["strong"], rows[7]["stories"])
    if six != seven:
        return 6 if six < seven else 7
    told = sum(1 for k, s in hist.sessions.items() if k < date.isoformat() and s.get("kind") == "story")
    return 6 if told % 2 == 0 else 7


# --------------------------------------------------------------------------- measures in code

def _norm(word: Any) -> str:
    return re.sub(r"[^a-z0-9%']", "", str(word).lower().replace("’", "'")).strip("'")


def _after_first_sentence(words: Sequence[Dict[str, Any]]) -> List[str]:
    tokens = [str(w.get("w", "")) for w in words]
    for i, token in enumerate(tokens):
        if re.search(r"[.?!][\"')\]]*$", token.strip()):
            tokens = tokens[i + 1:]
            break
    return [t for t in (_norm(x) for x in tokens) if t]


def _phrases(tokens: List[str]) -> set:
    return {" ".join(tokens[i:i + 4]) for i in range(len(tokens) - 3)}


def self_readback(previous: Sequence[Dict[str, Any]], current: Sequence[Dict[str, Any]]) -> Optional[float]:
    """Percent of the distinct four-word phrases in this opener answer, after its first sentence, that the
    last answer to the same classic also said after its first sentence. The first sentence is exempt, so a
    stable positioning line can repeat."""
    now, before = _phrases(_after_first_sentence(current)), _phrases(_after_first_sentence(previous))
    if not now or not before:
        return None
    return round(100.0 * len(now & before) / len(now), 1)


def first_claim_seconds(answer: Sequence[Dict[str, Any]], slide_start: float, question: str) -> Optional[float]:
    """Seconds from the opener slide to the end of the first sentence, less the time to read the question
    (four words a second): a short, early first sentence is a claim made first."""
    words = sorted(answer, key=lambda w: float(w["s"]))
    for w in words[:80]:
        if re.search(r"[.?!][\"')\]]*$", str(w.get("w", "")).strip()):
            reading = sum(1 for t in str(question or "").split() if _norm(t)) / 4.0
            return round(max(0.0, float(w["e"]) - slide_start - reading), 1)
    return None


# --------------------------------------------------------------------------- what the coach is told

def _fmt(value: Any, pattern: str, missing: str = "not measured yet") -> str:
    return missing if value is None else pattern.format(value)


def self_evidence_lines(evidence: Optional[Dict[str, Any]]) -> List[str]:
    """The learner's own growth data as short lines of labels and numbers (no transcripts, no names), for
    the coach to check a strengths-and-weaknesses or a pressure answer against."""
    ev = evidence or {}
    if not ev.get("ready"):
        return [f"Not enough blind-scored sessions yet ({int(ev.get('paired') or 0)} of 4 paired). "
                "Set calibrated_self to null and leave out self_check."]
    lines = []
    strength = ev.get("strength")
    if strength:
        lines.append(f"Strength with proof: {strength['label']}, coach average {_fmt(strength.get('coach_average'), '{:.1f}')} "
                     f"({str(strength.get('quadrant', '')).replace('_', ' ')}).")
    weakness = ev.get("weakness")
    if weakness:
        lines.append(f"Top growth area: {weakness['label']}. Drill: {weakness['drill'].rstrip('.')}. "
                     f"Watch: {weakness['watch_label']} = {weakness['watch_value']}, trend {weakness['trend']}.")
    pressure = ev.get("pressure") or {}
    lines.append(f"Pressure: thinking time {_fmt(pressure.get('thinking_time'), '{:.1f} s')} (target under 5 s, trend "
                 f"{pressure.get('thinking_trend', 'steady')}); {int(pressure.get('freezes') or 0)} freezes over the last "
                 f"{int(pressure.get('sessions') or 0)} sessions (trend {pressure.get('freezes_trend', 'steady')}); "
                 f"pressure filler delta {_fmt(pressure.get('pressure_filler_delta'), '{:+.1f}/min')}.")
    return lines
