"""Case Drill calibration, growth areas, delivery trends and real interview readiness."""
from __future__ import annotations

import datetime as dt
import html
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from . import case
from . import case_classics as cc
from .case import DIM_KEYS, DIMENSIONS, SEATS
from .case_score import MOVE_KEYS, MOVES, coach_path, self_done
from .state import _read_json, file_lock, now, today

DIM_LABELS = dict(DIMENSIONS)
SEAT_KEYS = tuple(key for key, _ in SEATS)
PHASE_BARS = {1: 3.0, 2: 3.5, 3: 4.0}
DELIVERY_TARGETS = {
    "thinking_time": ("Thinking time", "< 5.0 s", "s", "timing"),
    "pressure_filler_delta": ("Pressure filler delta", "≤ 0.0/min", "/min", "count_rate"),
    "card_readback": ("Card read-back", "< 20%", "%", "rate"),
    "hedged_openings": ("Hedged openings", "0 of 4", "count", "count"),
}
REAL_OUTCOMES = ("advanced", "declined")


def _history(ctx):
    from .case_session import case_history
    return case_history(ctx)


def _mean(values: Sequence[Optional[float]]) -> Optional[float]:
    known = [float(value) for value in values if value is not None]
    return sum(known) / len(known) if known else None


def _rounded(value: Optional[float], places: int = 2) -> Optional[float]:
    return round(value, places) if value is not None else None


def _scores(value: Any) -> Dict[str, int]:
    if not isinstance(value, dict) or any(type(value.get(key)) is not int or not 1 <= value[key] <= 5
                                          for key in DIM_KEYS):
        return {}
    return {key: value[key] for key in DIM_KEYS}


def _self_scores(session: Dict[str, Any]) -> Dict[str, int]:
    if not self_done(session):
        return {}
    return _scores((session.get("self") or {}).get("scores"))


def _coach_scores(session: Dict[str, Any]) -> Dict[str, int]:
    if not self_done(session):
        return {}
    return _scores((session.get("coach") or {}).get("scores"))


def _recorded_sessions(hist, start: dt.date, end: dt.date) -> List[Dict[str, Any]]:
    return [hist.sessions[key] for key in sorted(hist.sessions)
            if start.isoformat() <= key <= end.isoformat() and hist.sessions[key].get("recorded")]


def _quadrants(sessions: List[Dict[str, Any]], phase_bar: float) -> Dict[str, Dict[str, Any]]:
    paired = [s for s in sessions if _self_scores(s) and _coach_scores(s)][-6:]
    output: Dict[str, Dict[str, Any]] = {}
    for key in DIM_KEYS:
        rows = [(_self_scores(s)[key], _coach_scores(s)[key]) for s in paired]
        n = len(rows)
        self_average = _mean([a for a, _ in rows])
        coach_average = _mean([b for _, b in rows])
        mean_gap = _mean([a - b for a, b in rows])
        blind_count = sum(a >= b + 1 for a, b in rows)
        hidden_count = sum(a <= b - 1 for a, b in rows)
        if n < 4:
            quadrant = "insufficient_data"
        elif mean_gap is not None and mean_gap >= 0.75 and blind_count >= n / 2.0:
            quadrant = "blind_spot"
        elif mean_gap is not None and mean_gap <= -0.75 and hidden_count >= n / 2.0:
            quadrant = "hidden_strength"
        elif mean_gap is not None and abs(mean_gap) <= 0.75 and coach_average is not None:
            quadrant = "known_weakness" if coach_average < phase_bar else "known_strength"
        else:
            quadrant = "mixed"

        human_confirmation = None
        human_gap = None
        human_rows = []
        if quadrant == "blind_spot":
            for session in sessions:
                mine = _self_scores(session)
                if not mine:
                    continue
                scores = [_scores(item.get("scores")) for item in session.get("human_scores") or []
                          if isinstance(item, dict)]
                scores = [item for item in scores if item]
                if scores:
                    human_rows.append((mine[key], _mean([item[key] for item in scores])))
            human_gap = _mean([mine - human for mine, human in human_rows])
            if len(human_rows) >= 2:
                human_confirmation = "confirmed" if human_gap is not None and human_gap >= 0.75 else "coach_only"
            else:
                human_confirmation = "insufficient_human_data"
        output[key] = {
            "quadrant": quadrant,
            "sessions": n,
            "sessions_needed": max(0, 4 - n),
            "self_average": _rounded(self_average),
            "coach_average": _rounded(coach_average),
            "mean_gap": _rounded(mean_gap),
            "blind_rule_hits": blind_count,
            "hidden_rule_hits": hidden_count,
            "human_confirmation": human_confirmation,
            "human_sessions": len(human_rows),
            "human_mean_gap": _rounded(human_gap),
        }
    return output


def _session_calibration_error(session: Dict[str, Any]) -> Optional[float]:
    mine, coach = _self_scores(session), _coach_scores(session)
    if not mine or not coach:
        return None
    return _mean([abs(mine[key] - coach[key]) for key in DIM_KEYS])


def _calibration(sessions: List[Dict[str, Any]]) -> Dict[str, Any]:
    paired = [(s, _self_scores(s), _coach_scores(s)) for s in sessions]
    paired = [(s, mine, coach) for s, mine, coach in paired if mine and coach]
    errors = [abs(mine[key] - coach[key]) for _, mine, coach in paired for key in DIM_KEYS]
    matched = 0
    for _, mine, coach in paired:
        mine_low = {key for key in DIM_KEYS if mine[key] == min(mine.values())}
        coach_low = {key for key in DIM_KEYS if coach[key] == min(coach.values())}
        matched += bool(mine_low & coach_low)
    return {
        "error": _rounded(_mean(errors)),
        "paired_sessions": len(paired),
        "weak_spot_match": {
            "matches": matched,
            "sessions": len(paired),
            "rate": _rounded(100.0 * matched / len(paired), 1) if paired else None,
        },
    }


def _fix_follow_through(sessions: List[Dict[str, Any]]) -> Dict[str, Any]:
    counts = {"yes": 0, "partly": 0, "no": 0}
    for session in sessions:
        if not self_done(session):
            continue
        check = (session.get("coach") or {}).get("fix_check")
        if isinstance(check, dict) and check.get("applied") in counts:
            counts[check["applied"]] += 1
    total = sum(counts.values())
    return {
        **counts,
        "tracked": total,
        "applied": counts["yes"] + counts["partly"],
        "rate": _rounded(100.0 * (counts["yes"] + counts["partly"]) / total, 1) if total else None,
        "fully_applied_rate": _rounded(100.0 * counts["yes"] / total, 1) if total else None,
    }


def _move_value(session: Dict[str, Any], key: str) -> Optional[bool]:
    if not self_done(session):
        return None
    value = ((session.get("coach") or {}).get("moves") or {}).get(key)
    if isinstance(value, dict):
        value = value.get("hit")
    return value if value is True or value is False else None


def _move_rates(sessions: List[Dict[str, Any]], limit: int = 10) -> Dict[str, Dict[str, Any]]:
    recent = sessions[-limit:]
    output = {}
    for key in MOVE_KEYS:
        values = [_move_value(session, key) for session in recent]
        applicable = [value for value in values if value is not None]
        hits = sum(value is True for value in applicable)
        output[key] = {
            "dimension": MOVES[key]["dimension"],
            "hits": hits,
            "applicable": len(applicable),
            "rate": _rounded(100.0 * hits / len(applicable), 1) if applicable else None,
            "target": 80.0,
            "label": MOVES[key]["label"],
            "drill": MOVES[key]["drill"],
        }
    return output


def _effective_fix_dimension(session: Dict[str, Any], scores: Dict[str, int]) -> str:
    if session.get("fix"):
        return min(DIM_KEYS, key=lambda key: (scores[key], DIM_KEYS.index(key)))
    dimension = (session.get("coach") or {}).get("fix_dimension")
    if dimension in DIM_KEYS:
        return dimension
    return min(DIM_KEYS, key=lambda key: (scores[key], DIM_KEYS.index(key)))


def _stuck_habits(sessions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    scored = [(session, _coach_scores(session)) for session in sessions]
    scored = [(session, scores) for session, scores in scored if scores]
    observations = []
    for (before, before_scores), (after, after_scores) in zip(scored, scored[1:]):
        fix = str(before.get("fix") or (before.get("coach") or {}).get("fix") or "").strip()
        if not fix:
            continue
        dimension = _effective_fix_dimension(before, before_scores)
        observations.append({
            "date": before.get("date"),
            "dimension": dimension,
            "gain": after_scores[dimension] - before_scores[dimension],
        })
    recent = observations[-5:]
    output = []
    for key in DIM_KEYS:
        matches = [row for row in recent if row["dimension"] == key]
        low_gain = sum(row["gain"] < 0.5 for row in matches)
        if len(matches) >= 3 and low_gain >= 3:
            output.append({
                "dimension": key,
                "observations": len(matches),
                "low_gain": low_gain,
                "fix_share": _rounded(low_gain / len(matches), 2),
                "average_gain": _rounded(_mean([row["gain"] for row in matches])),
            })
    return output


def listener_family(role: Any) -> str:
    """Reduce a listener title to a stable, non-identifying practice context."""
    text = re.sub(r"[^a-z0-9 ]+", " ", str(role or "").lower())
    text = re.sub(r"\s+", " ", text).strip()
    if any(term in text for term in ("engineer", "architect", "technical", "technology", "data scientist",
                                      "security", "skeptic", "cto", "cio")):
        return "technical"
    if any(term in text for term in ("chief", "ceo", "cfo", "coo", "president", "board", "executive", "ciso")):
        return "executive"
    if any(term in text for term in ("nurse", "claims", "operations", "operator", "dispatch", "frontline",
                                      "plant manager", "service manager")):
        return "operations"
    if any(term in text for term in ("people", "human resources", " hr ", "employee", "workforce", "team lead")):
        return "people"
    if any(term in text for term in ("customer", "commercial", "sales", "account", "procurement", "finance")):
        return "business"
    return "other"


def _context_stats(sessions: List[Dict[str, Any]]) -> Tuple[Dict[str, Dict[str, Any]], List[Dict[str, Any]]]:
    scored = [(session, _coach_scores(session)) for session in sessions]
    scored = [(session, scores) for session, scores in scored if scores]
    overall = _mean([_mean(list(scores.values())) for _, scores in scored])
    groups: Dict[str, List[Tuple[Dict[str, Any], Dict[str, int]]]] = {}
    for session, scores in scored:
        role = ((session.get("case") or {}).get("listener") or {}).get("role")
        groups.setdefault(listener_family(role), []).append((session, scores))
    contexts = {}
    dips = []
    for family, rows in sorted(groups.items()):
        by_dimension = {key: _mean([scores[key] for _, scores in rows]) for key in DIM_KEYS}
        average = _mean([_mean(list(scores.values())) for _, scores in rows])
        entry = {
            "sessions": len(rows),
            "average": _rounded(average),
            "dimensions": {key: _rounded(value) for key, value in by_dimension.items()},
        }
        contexts[family] = entry
        if len(rows) >= 6 and overall is not None and average is not None and overall - average >= 0.5:
            dips.append({
                "context": family,
                "sessions": len(rows),
                "average": _rounded(average),
                "overall_average": _rounded(overall),
                "dip": _rounded(overall - average),
                "dimension": min(DIM_KEYS, key=lambda key: (by_dimension[key], DIM_KEYS.index(key))),
            })
    return contexts, sorted(dips, key=lambda row: (-row["dip"], row["context"]))


def _seat_stats(sessions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    groups = {key: {"sessions": 0, "overruns": 0, "seconds": []} for key in SEAT_KEYS}
    for session in sessions:
        metrics = (session.get("analysis") or {}).get("metrics") or {}
        seconds = metrics.get("follow_up_seconds") or []
        ran_over = metrics.get("follow_up_ran_over") or []
        for index, follow_up in enumerate(session.get("follow_ups") or []):
            seat = follow_up.get("seat")
            if seat not in groups or index >= len(seconds) or seconds[index] is None:
                continue
            groups[seat]["sessions"] += 1
            groups[seat]["seconds"].append(float(seconds[index]))
            if index < len(ran_over) and ran_over[index]:
                groups[seat]["overruns"] += 1
    return [{
        "seat": key,
        "sessions": values["sessions"],
        "overruns": values["overruns"],
        "average_seconds": _rounded(_mean(values["seconds"]), 1),
    } for key, values in groups.items()]


def _trend_value(session: Dict[str, Any], key: str) -> Optional[float]:
    if key in DIM_KEYS:
        return float(_coach_scores(session)[key]) if key in _coach_scores(session) else None
    if key in MOVE_KEYS:
        value = _move_value(session, key)
        return 100.0 if value is True else 0.0 if value is False else None
    if key == "calibration_error":
        return _session_calibration_error(session)
    metrics = (session.get("analysis") or {}).get("metrics") or {}
    value = metrics.get(key)
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def _trend(sessions: List[Dict[str, Any]], key: str, kind: str) -> str:
    latest = sessions[-10:]
    if len(latest) < 10:
        return "steady"
    previous_values = [_trend_value(session, key) for session in latest[:5]]
    latest_values = [_trend_value(session, key) for session in latest[5:]]
    previous_values = [value for value in previous_values if value is not None]
    latest_values = [value for value in latest_values if value is not None]
    if len(previous_values) < 5 or len(latest_values) < 5:
        return "steady"
    previous, current = _mean(previous_values), _mean(latest_values)
    if previous is None or current is None:
        return "steady"
    delta = current - previous
    if kind == "score":
        significant = abs(delta) >= 0.5
    elif kind == "rate":
        significant = abs(delta) >= 20.0
    else:
        minimum = 0.5 if kind == "timing" else 1.0
        relative = abs(delta) / abs(previous) if abs(previous) > 1e-9 else (1.0 if abs(delta) > 1e-9 else 0.0)
        significant = abs(delta) >= minimum and relative >= 0.2
    if not significant:
        return "steady"
    return "up" if delta > 0 else "down"


def _delivery_metrics(non_redo: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    recent = non_redo[-10:]
    output = {}
    for key, (label, target, unit, kind) in DELIVERY_TARGETS.items():
        values = [_trend_value(session, key) for session in recent]
        output[key] = {
            "label": label,
            "value": _rounded(_mean(values), 1),
            "samples": sum(value is not None for value in values),
            "target": target,
            "unit": unit,
            "trend": _trend(non_redo, key, kind),
        }
    return output


def _scoreboard(non_redo: List[Dict[str, Any]], sessions: List[Dict[str, Any]], phase_bar: float,
                moves: Dict[str, Dict[str, Any]], calibration: Dict[str, Any]) -> List[Dict[str, Any]]:
    rows = []
    for key, label in DIMENSIONS:
        values = [_coach_scores(session).get(key) for session in non_redo]
        rows.append({
            "key": key, "label": label, "value": _rounded(_mean(values)),
            "target": phase_bar, "unit": "score", "trend": _trend(non_redo, key, "score"),
        })
    for key in MOVE_KEYS:
        result = moves[key]
        rows.append({
            "key": key, "label": MOVES[key]["label"], "value": result["rate"],
            "target": 80.0, "unit": "%", "trend": _trend(non_redo, key, "rate"),
        })
    rows.append({
        "key": "calibration_error", "label": "Calibration error",
        "value": calibration["error"], "target": None, "unit": "points",
        "trend": _trend(non_redo, "calibration_error", "score"),
    })
    return rows


def _readiness(interviews: List[Dict[str, Any]], all_sessions: List[Dict[str, Any]], as_of: dt.date) -> Dict[str, Any]:
    results = {outcome: {"count": 0, "averages": [], "openers": []} for outcome in REAL_OUTCOMES}
    session_dates = [(dt.date.fromisoformat(session["date"]), session) for session in all_sessions]
    for item in interviews:
        if not isinstance(item, dict) or item.get("outcome") not in REAL_OUTCOMES:
            continue
        interview_date = dt.date.fromisoformat(str(item["date"]))
        if interview_date > as_of:
            continue
        result = results[item["outcome"]]
        result["count"] += 1
        start = interview_date - dt.timedelta(days=14)
        prior = [session for day, session in session_dates if start <= day < interview_date
                 and session.get("kind") != "redo" and _coach_scores(session)]
        average = _mean([_mean(list(_coach_scores(session).values())) for session in prior])
        if average is not None:
            result["averages"].append(average)
        openers = _mean([cc.rating(session) for day, session in session_dates
                         if start <= day < interview_date and (session.get("opener") or {}).get("classic")])
        if openers is not None:
            result["openers"].append(openers)
    return {
        "outcomes": {
            outcome: {
                "count": result["count"],
                "sample_size": len(result["averages"]),
                "drill_average": _rounded(_mean(result["averages"])),
                "opener_average": _rounded(_mean(result["openers"])),
            }
            for outcome, result in results.items()
        }
    }


# --------------------------------------------------------------------------- the interview classics

def _latest_quote(ctx, sessions: List[Dict[str, Any]], dimension: str) -> Tuple[str, str, str]:
    """The newest coach evidence quote for a dimension, from a blind-cleared session's coach file."""
    for session in reversed(sessions):
        if not _coach_scores(session):
            continue
        coach = _read_json(coach_path(ctx.paths, dt.date.fromisoformat(session["date"])), {})
        item = (coach.get("scores") or {}).get(dimension) or {}
        if item.get("quote"):
            return str(item["quote"]), str(item.get("at") or ""), str(session["date"])
    return "", "", ""


def _self_evidence(ctx, quadrants: Dict[str, Dict[str, Any]], areas: List[Dict[str, Any]],
                   scoreboard: List[Dict[str, Any]], delivery: Dict[str, Dict[str, Any]],
                   non_redo: List[Dict[str, Any]], sessions: List[Dict[str, Any]], calibration: Dict[str, Any],
                   phase_bar: float) -> Dict[str, Any]:
    """Three facts the learner can say in an interview, all from blind-cleared data: a strength with proof,
    an honest weakness with its trend, and how they hold up under questions."""
    from .case_review import FOCUS
    recent = non_redo[-10:]
    pressure = {
        "thinking_time": delivery["thinking_time"]["value"], "thinking_trend": delivery["thinking_time"]["trend"],
        "freezes": sum(int(((s.get("analysis") or {}).get("metrics") or {}).get("freezes") or 0) for s in recent),
        "freezes_trend": _trend(non_redo, "freezes", "count"), "sessions": len(recent),
        "pressure_filler_delta": delivery["pressure_filler_delta"]["value"],
    }
    paired = int(calibration["paired_sessions"])
    out: Dict[str, Any] = {"ready": paired >= 4, "paired": paired, "strength": None, "weakness": None,
                           "pressure": pressure}
    if not out["ready"]:
        return out
    trends = {row["key"]: row["trend"] for row in scoreboard}
    strengths = [k for k in DIM_KEYS if quadrants[k]["quadrant"] in ("known_strength", "hidden_strength")]
    if strengths:
        key = max(strengths, key=lambda k: (quadrants[k]["coach_average"] or 0.0, -DIM_KEYS.index(k)))
        quote, at, date = _latest_quote(ctx, sessions, key)
        out["strength"] = {"dimension": key, "label": DIM_LABELS[key], "quadrant": quadrants[key]["quadrant"],
                           "coach_average": quadrants[key]["coach_average"], "quote": quote, "at": at, "date": date}
    if areas:
        area, watch = areas[0], areas[0]["watch_metric"]
        out["weakness"] = {"dimension": area["dimension"], "label": area["dimension_label"], "drill": area["drill"],
                           "watch_label": watch["label"], "watch_value": _value(watch["value"], watch["unit"]),
                           "trend": trends.get(watch["key"]) or trends.get(area["dimension"], "steady")}
    else:
        weak = [k for k in DIM_KEYS if quadrants[k]["quadrant"] == "known_weakness"]
        if weak:
            key = min(weak, key=lambda k: (quadrants[k]["coach_average"] or 5.0, DIM_KEYS.index(k)))
            out["weakness"] = {"dimension": key, "label": DIM_LABELS[key], "drill": FOCUS[key],
                               "watch_label": DIM_LABELS[key],
                               "watch_value": _value(quadrants[key]["coach_average"], "score"),
                               "trend": trends.get(key, "steady")}
    return out


def _measure(key: str, label: str, value: str, target: str, met: Optional[bool], samples: int) -> Dict[str, Any]:
    return {"key": key, "label": label, "value": value, "target": target, "met": met, "samples": samples}


def _openers(all_sessions: List[Dict[str, Any]], coverage: List[Dict[str, Any]], date: dt.date) -> Dict[str, Any]:
    """The opener rotation (when each classic comes back) and the measures that say the classics are landing."""
    done = [s for s in all_sessions if (s.get("opener") or {}).get("classic")]
    rotation = []
    for c in cc.OPENER_CLASSICS:
        rows = [s for s in done if s["opener"]["classic"] == c]
        last = rows[-1] if rows else None
        rotation.append({"classic": c, "label": cc.label(c), "question": cc.classic(c)["question"],
                         "times_asked": len(rows), "last_asked": last["date"] if last else None,
                         "rating": cc.rating(last) if last else None,
                         "next_drill": cc.next_drill(dt.date.fromisoformat(last["date"]), last).isoformat() if last else None})

    def opener_coach(s: Dict[str, Any]) -> Dict[str, Any]:
        return ((s.get("coach") or {}).get("opener") or {}) if self_done(s) else {}

    claims = [m for m in (((s.get("analysis") or {}).get("metrics") or {}).get("opener_first_claim") for s in done)
              if m is not None][-5:]
    claim_hits = sum(1 for m in claims if m <= cc.FIRST_CLAIM_TARGET)
    traps = [v for v in (opener_coach(s).get("trap_avoided") for s in done) if v is not None][-10:]
    pairs = [(rating, opener_coach(s).get("score")) for s in done
             for rating in [(s.get("opener_self") or {}).get("score")]
             if isinstance(rating, int) and isinstance(opener_coach(s).get("score"), int)][-6:]
    gap = _mean([abs(a - b) for a, b in pairs])
    selves = [v for v in ((opener_coach(s).get("moves") or {}).get(cc.SELF_MOVE) for s in done
                          if s["opener"]["classic"] in cc.SELF_CLASSICS) if v is not None][-5:]
    agrees = [v for v in (opener_coach(s).get("positioning_agrees") for s in done
                          if s["opener"]["classic"] in cc.POSITIONING_CLASSICS) if v is not None][-5:]
    readbacks = [m for m in (((s.get("analysis") or {}).get("metrics") or {}).get("self_readback") for s in done)
                 if m is not None][-5:]
    readback = _mean(readbacks)
    covered = sum(1 for row in coverage if row["story"] and (row["story"].get("average") or 0) >= cc.STRONG_STORY)
    measures = [
        _measure("first_claim", "Time to first claim", f"{claim_hits} of the last {len(claims)}",
                 f"{cc.FIRST_CLAIM_TARGET:.0f} s or less in 4 of 5", len(claims) == 5 and claim_hits >= 4 if claims else None,
                 len(claims)),
        _measure("trap_avoided", "Trap avoided",
                 f"{100.0 * sum(traps) / len(traps):.0f}%" if traps else "-", "80% or more of the last 10",
                 (100.0 * sum(traps) / len(traps) >= 80.0) if traps else None, len(traps)),
        _measure("opener_calibration", "Opener calibration (your score minus the coach's)",
                 f"{gap:.2f}" if gap is not None else "-", "0.75 or less over the last 6",
                 (gap <= 0.75) if gap is not None else None, len(pairs)),
        _measure("calibrated_self", "Calibrated self (classics 2 and 9)", f"{sum(selves)} of the last {len(selves)}",
                 "4 of the last 5", (len(selves) == 5 and sum(selves) >= 4) if selves else None, len(selves)),
        _measure("positioning_agreement", "Positioning agreement (classics 1, 4, 5, 8)",
                 f"{sum(agrees)} of the last {len(agrees)}", "4 of the last 5",
                 (len(agrees) == 5 and sum(agrees) >= 4) if agrees else None, len(agrees)),
        _measure("self_readback", "Self read-back", f"{readback:.0f}%" if readback is not None else "-",
                 f"under {cc.READBACK_FLAG:.0f}%", (readback < cc.READBACK_FLAG) if readback is not None else None,
                 len(readbacks)),
        _measure("story_coverage", "Story coverage (classics 1, 2, 5, 6, 7, 9)", f"{covered} of {len(coverage)}",
                 f"{len(coverage)} of {len(coverage)} with a story averaging {cc.STRONG_STORY:.0f} or more",
                 covered == len(coverage), len(coverage)),
    ]
    return {"asked": len(done), "rotation": rotation, "measures": measures}


def _lowest_move(dimension: str, moves: Dict[str, Dict[str, Any]], minimum: int,
                 under_target: bool) -> Optional[str]:
    candidates = [
        key for key in MOVE_KEYS
        if MOVES[key]["dimension"] == dimension
        and moves[key]["applicable"] >= minimum
        and moves[key]["rate"] is not None
        and (not under_target or moves[key]["rate"] < 80.0)
    ]
    return min(candidates, key=lambda key: (moves[key]["rate"], MOVE_KEYS.index(key))) if candidates else None


def _metric_watch(key: str, label: str, value: Optional[float], target: Any, unit: str) -> Dict[str, Any]:
    return {"key": key, "label": label, "value": value, "target": target, "unit": unit}


def _growth_areas(quadrants: Dict[str, Dict[str, Any]], moves: Dict[str, Dict[str, Any]],
                  stuck: List[Dict[str, Any]], context_dips: List[Dict[str, Any]],
                  non_redo: List[Dict[str, Any]], phase_bar: float, date: dt.date,
                  contexts: Dict[str, Dict[str, Any]], seats: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    from .case_review import FOCUS

    candidates: Dict[str, Dict[str, Any]] = {}

    def add(dimension: str, priority: float, source: str, drill: str,
            watch: Dict[str, Any], evidence: str) -> None:
        if dimension not in DIM_KEYS:
            return
        if dimension not in candidates:
            candidates[dimension] = {
                "dimension": dimension, "dimension_label": DIM_LABELS[dimension],
                "priority": priority, "source": source, "sources": [source],
                "drill": drill, "watch_metric": watch, "evidence": [evidence],
            }
            return
        current = candidates[dimension]
        if source not in current["sources"]:
            current["sources"].append(source)
        if evidence not in current["evidence"]:
            current["evidence"].append(evidence)
        if priority > current["priority"]:
            current.update(priority=priority, source=source, drill=drill, watch_metric=watch)

    def dimension_drill(dimension: str, under_target: bool) -> Tuple[str, Dict[str, Any]]:
        move = _lowest_move(dimension, moves, 5, under_target)
        if move:
            row = moves[move]
            return row["drill"], _metric_watch(move, row["label"], row["rate"], 80.0, "%")
        score = _mean([_coach_scores(session).get(dimension) for session in non_redo])
        return FOCUS[dimension], _metric_watch(dimension, DIM_LABELS[dimension], _rounded(score), phase_bar, "score")

    for key, quadrant in quadrants.items():
        if quadrant["quadrant"] != "blind_spot":
            continue
        confirmed = quadrant["human_confirmation"] == "confirmed"
        gap = float(quadrant["mean_gap"] or 0.0)
        source = "blind_spot_confirmed" if confirmed else "blind_spot_coach_only"
        priority = (4.0 if confirmed else 3.0) + gap
        drill, watch = dimension_drill(key, under_target=True)
        human_text = "confirmed by human scores" if confirmed else "not confirmed by available human scores"
        evidence = (f"{human_text}: self averages {quadrant['self_average']}, coach "
                    f"{quadrant['coach_average']} (gap +{gap:.2f}) across {quadrant['sessions']} paired sessions.")
        add(key, priority, source, drill, watch, evidence)

    for habit in stuck:
        key = habit["dimension"]
        drill, watch = dimension_drill(key, under_target=False)
        evidence = (f"{habit['low_gain']} of {habit['observations']} recent fixes gained less than "
                    "0.5 coach-score points in this dimension.")
        add(key, 3.0 + float(habit["fix_share"]), "stuck_habit", drill, watch, evidence)

    recent_floor = date - dt.timedelta(days=13)
    recent_scored = [session for session in non_redo
                     if session["date"] >= recent_floor.isoformat() and _coach_scores(session)]
    if len(recent_scored) >= 5:
        for key in DIM_KEYS:
            average = _mean([_coach_scores(session)[key] for session in recent_scored])
            if average is not None and average < phase_bar:
                drill, watch = dimension_drill(key, under_target=True)
                evidence = (f"Two-week coach average is {average:.2f}, below the phase bar of "
                            f"{phase_bar:.1f} across {len(recent_scored)} non-redo sessions.")
                add(key, 2.0 + phase_bar - average, "below_phase_bar", drill, watch, evidence)

    for dip in context_dips:
        key = dip["dimension"]
        drill = f'fde-coach case generate --replace --brief "{dip["context"]} listener interview"'
        watch = _metric_watch(f"context:{dip['context']}", f"{dip['context']} listener average",
                              dip["average"], dip["overall_average"], "score")
        evidence = (f"{dip['context']} listeners average {dip['average']:.2f}, "
                    f"{dip['dip']:.2f} below the overall {dip['overall_average']:.2f} across "
                    f"{dip['sessions']} sessions.")
        add(key, 1.0 + float(dip["dip"]), "context_dip", drill, watch, evidence)

    recent = non_redo[-10:]
    metric_rows = [((session.get("analysis") or {}).get("metrics") or {}) for session in recent]
    freeze_count = sum(int(metrics.get("freezes") or 0) for metrics in metric_rows)
    filler_delta = _mean([metrics.get("pressure_filler_delta") for metrics in metric_rows])
    overruns = sum(sum(bool(value) for value in (metrics.get("follow_up_ran_over") or []))
                   for metrics in metric_rows)
    if freeze_count >= 2 or filler_delta is not None and filler_delta > 1.0:
        leadership = _mean([_coach_scores(session).get("leadership") for session in non_redo])
        seat = max(seats, key=lambda row: (row["overruns"], -SEAT_KEYS.index(row["seat"])))
        if overruns:
            watch = _metric_watch("follow_up_ran_over", f"{seat['seat']} seat overruns", float(seat["overruns"]),
                                  0.0, "count")
        elif filler_delta is not None and filler_delta > 1.0:
            watch = _metric_watch("pressure_filler_delta", "Pressure filler delta", _rounded(filler_delta, 1),
                                  0.0, "/min")
        else:
            watch = _metric_watch("freezes", "Follow-up freezes", float(freeze_count), 0.0, "count")
        evidence = (f"The last {len(recent)} non-redo sessions include {freeze_count} freezes, "
                    f"{overruns} follow-up overruns and a pressure filler delta of "
                    f"{_rounded(filler_delta, 1) if filler_delta is not None else 'not available'}.")
        add("leadership", 1.0 + freeze_count / max(1, len(recent)), "composure",
            "Answer in the first sentence and stop at the next step by 60 seconds.", watch, evidence)

    for key, row in moves.items():
        if row["applicable"] < 5 or row["rate"] is None or row["rate"] >= 80.0:
            continue
        evidence = (f"{row['label']} landed in {row['hits']} of {row['applicable']} applicable sessions "
                    f"({row['rate']:.1f}%, target 80%).")
        add(row["dimension"], 1.0 + (0.8 - row["rate"] / 100.0), "move_gap",
            row["drill"], _metric_watch(key, row["label"], row["rate"], 80.0, "%"), evidence)

    ranked = sorted(candidates.values(), key=lambda row: (-row["priority"], DIM_KEYS.index(row["dimension"])))
    for row in ranked:
        row["priority"] = round(row["priority"], 2)
    return ranked[:3]


def growth_report(ctx, date: Optional[dt.date] = None, weeks: int = 8) -> Dict[str, Any]:
    """Build a side-effect-free growth report from compact case history summaries."""
    if weeks < 1:
        raise ValueError("weeks must be at least 1")
    date = date or today()
    period_start = date - dt.timedelta(days=weeks * 7 - 1)
    hist = _history(ctx)
    sessions = _recorded_sessions(hist, period_start, date)
    non_redo = [session for session in sessions if session.get("kind") != "redo"]
    phase = case.current_phase(hist)
    phase_bar = PHASE_BARS.get(phase, 3.0)
    quadrants = _quadrants(sessions, phase_bar)
    calibration = _calibration(sessions)
    moves = _move_rates(sessions)
    fix_follow_through = _fix_follow_through(sessions)
    stuck_habits = _stuck_habits(sessions)
    contexts, context_dips = _context_stats(non_redo)
    seats = _seat_stats(non_redo)
    scoreboard = _scoreboard(non_redo, sessions, phase_bar, moves, calibration)
    delivery = _delivery_metrics(non_redo)
    all_sessions = _recorded_sessions(hist, dt.date(2000, 1, 1), date)
    readiness = _readiness(hist.data.get("real_interviews") or [], all_sessions, date)
    areas = _growth_areas(quadrants, moves, stuck_habits, context_dips, non_redo, phase_bar, date, contexts, seats)
    move_watchlist = sorted(
        ({"key": key, **row} for key, row in moves.items() if row["applicable"] >= 5 and row["rate"] is not None),
        key=lambda row: (row["rate"], MOVE_KEYS.index(row["key"])),
    )[:3]
    coverage = cc.coverage(ctx.paths)
    self_evidence = _self_evidence(ctx, quadrants, areas, scoreboard, delivery, non_redo, sessions, calibration,
                                   phase_bar)
    openers = _openers(all_sessions, coverage, date)
    return {
        "date": date.isoformat(),
        "weeks": weeks,
        "period": {"from": period_start.isoformat(), "through": date.isoformat()},
        "phase": phase,
        "phase_bar": phase_bar,
        "sample": {
            "recorded": len(sessions),
            "non_redo": len(non_redo),
            "paired": calibration["paired_sessions"],
        },
        "quadrants": quadrants,
        "calibration": calibration,
        "fix_follow_through": fix_follow_through,
        "moves": moves,
        "move_watchlist": move_watchlist,
        "stuck_habits": stuck_habits,
        "contexts": contexts,
        "context_dips": context_dips,
        "seat_dips": seats,
        "scoreboard": scoreboard,
        "delivery_metrics": delivery,
        "readiness": readiness,
        "growth_areas": areas,
        "coverage": coverage,
        "self_evidence": self_evidence,
        "openers": openers,
    }


def _value(value: Any, unit: str = "") -> str:
    if value is None:
        return "-"
    if unit == "%":
        return f"{float(value):.1f}%"
    if unit == "score":
        return f"{float(value):.2f}"
    if unit == "points":
        return f"{float(value):.2f}"
    if unit == "s":
        return f"{float(value):.1f} s"
    if unit == "/min":
        return f"{float(value):+.1f}/min"
    if unit == "count":
        return f"{float(value):.1f}"
    return str(value)


def format_growth_report(report: Dict[str, Any]) -> str:
    lines = [f"Case Drill growth · through {report['date']} · last {report['weeks']} weeks",
             f"Phase {report['phase']} · target average {report['phase_bar']:.1f} · "
             f"{report['sample']['recorded']} recorded, {report['sample']['paired']} blind-cleared pairs"]
    lines.append("\nBlind spots and strengths")
    for key, label in DIMENSIONS:
        row = report["quadrants"][key]
        if row["quadrant"] == "insufficient_data":
            lines.append(f"* {label}: insufficient data ({row['sessions_needed']} more paired sessions needed)")
        else:
            suffix = f", humans {row['human_confirmation']}" if row["human_confirmation"] else ""
            lines.append(f"* {label}: {row['quadrant'].replace('_', ' ')} "
                         f"(gap {_value(row['mean_gap'], 'points')}, n={row['sessions']}{suffix})")
    lines.append("\nTop growth areas")
    if not report["growth_areas"]:
        lines.append("* No active growth area yet; keep recording and scoring blind.")
    for index, area in enumerate(report["growth_areas"], 1):
        lines.append(f"{index}. {area['dimension_label']} (priority {area['priority']:.2f})")
        lines.extend(f"   {evidence}" for evidence in area["evidence"])
        lines.append(f"   Drill: {area['drill']}")
        watch = area["watch_metric"]
        lines.append(f"   Watch: {watch['label']} = {_value(watch['value'], watch['unit'])}")
    lines.append("\nScoreboard")
    for row in report["scoreboard"]:
        lines.append(f"* {row['label']}: {_value(row['value'], row['unit'])} "
                     f"(target {row['target'] if row['target'] is not None else '-'}, {row['trend']})")
    lines.append("\nDelivery")
    for row in report["delivery_metrics"].values():
        lines.append(f"* {row['label']}: {_value(row['value'], row['unit'])} "
                     f"(target {row['target']}, {row['trend']})")
    lines.append("\nReal interview readiness")
    for outcome in REAL_OUTCOMES:
        row = report["readiness"]["outcomes"][outcome]
        lines.append(f"* {outcome}: {row['count']} loop(s), prior 14-day drill average "
                     f"{_value(row['drill_average'], 'score')} (n={row['sample_size']}), opener average "
                     f"{_value(row.get('opener_average'), 'score')}")
    if report["context_dips"]:
        lines.append("\nContext dips")
        lines.extend(f"* {row['context']}: {row['dip']:.2f} below average across {row['sessions']} sessions"
                     for row in report["context_dips"])
    if report["seat_dips"]:
        lines.append("\nFollow-up seats (counts only)")
        lines.extend(f"* {row['seat']}: {row['overruns']} overrun(s) across {row['sessions']} answers"
                     for row in report["seat_dips"])
    lines.extend(classics_lines(report))
    return "\n".join(lines)


def _story_text(story: Optional[Dict[str, Any]]) -> str:
    if not story:
        return "no story yet"
    average = f", average {story['average']:.1f}" if story.get("average") is not None else ""
    return f"{story['date']}: {story['best_for'] or 'a promoted story'}{average}"


def classics_lines(report: Dict[str, Any]) -> List[str]:
    """The interview classics as plain text: opener measures, story coverage and the self-evidence."""
    lines = ["\nInterview classics: openers"]
    for row in report["openers"]["measures"]:
        state = "" if row["met"] is None else (", met" if row["met"] else ", not yet")
        lines.append(f"* {row['label']}: {row['value']} (target {row['target']}{state})")
    lines.append("\nStory coverage (promoted stories, labels and scores only)")
    lines.extend(f"* {row['classic']} {row['label']}: {_story_text(row['story'])}" for row in report["coverage"])
    lines.append("\nSelf-evidence (what your answers to classics 2 and 9 can stand on)")
    lines.extend(f"* {line}" for line in cc.self_evidence_lines(report["self_evidence"]))
    return lines


def classics_html(report: Dict[str, Any]) -> str:
    """The interview classics section of the growth page and the Sunday review."""
    measures = "".join(
        f"<tr><td>{_e(row['label'])}</td><td class='num'>{_e(row['value'])}</td><td>{_e(row['target'])}</td>"
        f"<td>{'met' if row['met'] else '-' if row['met'] is None else 'not yet'}</td></tr>"
        for row in report["openers"]["measures"])
    rotation = "".join(
        f"<tr><td>{_e(row['classic'])} · {_e(row['question'])}</td><td class='num'>{_e(row['times_asked'])}</td>"
        f"<td>{_e(row['last_asked'] or '-')}</td><td class='num'>{_e(row['rating'] if row['rating'] is not None else '-')}</td>"
        f"<td>{_e(row['next_drill'] or 'next free day')}</td></tr>"
        for row in report["openers"]["rotation"])
    coverage = "".join(
        f"<tr><td>{_e(row['classic'])} · {_e(row['question'])}</td><td>{_e(_story_text(row['story']))}</td>"
        f"<td class='num'>{_e(row['stories'])}</td></tr>" for row in report["coverage"])
    ev = report["self_evidence"]
    cards = []
    if not ev["ready"]:
        cards.append(f"<p class='sub'>Self-evidence needs four blind-scored sessions ({_e(ev['paired'])} so far).</p>")
    else:
        strength = ev.get("strength")
        if strength:
            quote = (f"<p class='q'><b>[{_e(strength['at'])}]</b> “{_e(strength['quote'])}” ({_e(strength['date'])})</p>"
                     if strength.get("quote") else "")
            cards.append(f"<div class='fu'><p class='label'>A strength with proof</p><p class='a'>{_e(strength['label'])}, "
                         f"coach average {_e(_value(strength['coach_average'], 'score'))} "
                         f"({_e(strength['quadrant'].replace('_', ' '))})</p>{quote}</div>")
        weakness = ev.get("weakness")
        if weakness:
            cards.append(f"<div class='fu'><p class='label'>An honest weakness, with its trend</p><p class='a'>"
                         f"{_e(weakness['label'])}: {_e(weakness['watch_label'])} = {_e(weakness['watch_value'])}, "
                         f"trend {_e(weakness['trend'])}</p><p class='q'>What you practise: {_e(weakness['drill'])}</p></div>")
    pressure = ev["pressure"]
    cards.append(f"<div class='fu'><p class='label'>Under pressure</p><p class='a'>Thinking time "
                 f"{_e(_value(pressure['thinking_time'], 's'))} (trend {_e(pressure['thinking_trend'])}), "
                 f"{_e(pressure['freezes'])} freezes in the last {_e(pressure['sessions'])} sessions "
                 f"(trend {_e(pressure['freezes_trend'])}), pressure filler delta "
                 f"{_e(_value(pressure['pressure_filler_delta'], '/min'))}</p></div>")
    return f"""<h2>Interview classics</h2>
<p class="sub">The ten questions every loop asks. Openers come back by your ratings; Friday stories prove them.</p>
<table class="grid"><tr><th>Opener measure</th><th>Value</th><th>Target</th><th>State</th></tr>{measures}</table>
<table class="grid"><tr><th>Classic</th><th>Times asked</th><th>Last asked</th><th>Last rating</th><th>Comes back</th></tr>{rotation}</table>
<h3>Story coverage</h3>
<table class="grid"><tr><th>Classic</th><th>Strongest promoted story</th><th>Stories</th></tr>{coverage}</table>
<p class="sub">Promote a Friday story to count it: fde-coach case promote YYYY-MM-DD. Briefs stay out of this page.</p>
<h3>Self-evidence</h3>{''.join(cards)}"""


def growth_page_path(paths, date: dt.date) -> Path:
    return paths.case / f"growth_{date.isoformat()}.html"


def _e(value: Any) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def _watch_text(watch: Dict[str, Any]) -> str:
    return f"{watch['label']}: {_value(watch['value'], watch['unit'])}"


def write_growth_page(ctx, date: Optional[dt.date] = None, weeks: int = 8) -> Path:
    date = date or today()
    report = growth_report(ctx, date, weeks)
    from .answers import CSS
    from .case_score import EXTRA_CSS

    quadrant_rows = "".join(
        f"<tr><td>{_e(DIM_LABELS[key])}</td><td>{_e(row['quadrant'].replace('_', ' '))}</td>"
        f"<td class='num'>{_e(row['sessions'])}</td><td class='num'>{_e(_value(row['mean_gap'], 'points'))}</td>"
        f"<td>{_e(row['human_confirmation'] or '-')}</td></tr>"
        for key, row in report["quadrants"].items()
    )
    area_cards = []
    for index, area in enumerate(report["growth_areas"], 1):
        evidence = "".join(f"<li>{_e(line)}</li>" for line in area["evidence"])
        area_cards.append(
            f"<div class='fu'><p class='label'>#{index} · {_e(area['dimension_label'])}</p>"
            f"<ul>{evidence}</ul><p><b>Drill:</b> {_e(area['drill'])}</p>"
            f"<p><b>Watch:</b> {_e(_watch_text(area['watch_metric']))}</p></div>"
        )
    if not area_cards:
        area_cards.append("<p class='sub'>No active growth area yet. Keep recording and scoring blind.</p>")
    scoreboard_rows = "".join(
        f"<tr><td>{_e(row['label'])}</td><td class='num'>{_e(_value(row['value'], row['unit']))}</td>"
        f"<td class='num'>{_e(row['target'] if row['target'] is not None else '-')}</td>"
        f"<td>{_e(row['trend'])}</td></tr>"
        for row in report["scoreboard"]
    )
    delivery_rows = "".join(
        f"<tr><td>{_e(row['label'])}</td><td class='num'>{_e(_value(row['value'], row['unit']))}</td>"
        f"<td>{_e(row['target'])}</td><td>{_e(row['trend'])}</td></tr>"
        for row in report["delivery_metrics"].values()
    )
    readiness_rows = "".join(
        f"<tr><td>{_e(outcome)}</td><td class='num'>{_e(row['count'])}</td>"
        f"<td class='num'>{_e(_value(row['drill_average'], 'score'))}</td>"
        f"<td class='num'>{_e(row['sample_size'])}</td>"
        f"<td class='num'>{_e(_value(row.get('opener_average'), 'score'))}</td></tr>"
        for outcome, row in report["readiness"]["outcomes"].items()
    )
    context_rows = "".join(
        f"<tr><td>{_e(context)}</td><td class='num'>{_e(row['sessions'])}</td>"
        f"<td class='num'>{_e(_value(row['average'], 'score'))}</td></tr>"
        for context, row in report["contexts"].items()
    )
    seat_rows = "".join(
        f"<tr><td>{_e(row['seat'])}</td><td class='num'>{_e(row['sessions'])}</td>"
        f"<td class='num'>{_e(row['overruns'])}</td>"
        f"<td class='num'>{_e(_value(row['average_seconds'], 's'))}</td></tr>"
        for row in report["seat_dips"]
    )
    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Case Drill growth · {_e(date.isoformat())}</title><style>{CSS}{EXTRA_CSS}
.growth-meta{{color:var(--muted);margin:0 0 22px}}
</style></head><body><main>
<div class="kicker">Case Drill · growth · phase {_e(report['phase'])}</div>
<h1>Growth through {_e(date.strftime('%d %B %Y'))}</h1>
<p class="growth-meta">Last {_e(weeks)} weeks · {_e(report['sample']['recorded'])} recorded drills ·
  {_e(report['sample']['paired'])} blind-cleared paired sessions</p>
<h2>Blind spots by quadrant</h2>
<table class="grid"><tr><th>Dimension</th><th>Quadrant</th><th>Paired sessions</th><th>Self minus coach</th>
<th>Human check</th></tr>{quadrant_rows}</table>
<h2>Top growth areas</h2>{''.join(area_cards)}
<h2>Scoreboard</h2>
<table class="grid"><tr><th>Metric</th><th>Value</th><th>Target</th><th>Trend</th></tr>{scoreboard_rows}</table>
<h2>Delivery, measured not scored</h2>
<table class="grid"><tr><th>Metric</th><th>Value</th><th>Target</th><th>Trend</th></tr>{delivery_rows}</table>
<h2>Real interview readiness</h2>
<table class="grid"><tr><th>Outcome</th><th>Loops</th><th>Prior 14-day drill average</th><th>With drill data</th><th>Prior 14-day opener average</th>
</tr>{readiness_rows}</table>
<h2>Contexts and seats</h2>
<table class="grid"><tr><th>Listener family</th><th>Sessions</th><th>Coach average</th></tr>{context_rows}</table>
<p class="sub">Follow-up seats show counts only; prompt text and private interview notes are not included.</p>
<table class="grid"><tr><th>Seat</th><th>Answers</th><th>Overruns</th><th>Mean answer time</th></tr>{seat_rows}</table>
{classics_html(report)}
<footer>Older sessions without growth fields count as missing, not misses. Scores appear only after a blind self-score.</footer>
</main></body></html>"""
    out = growth_page_path(ctx.paths, date)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name("." + out.name + ".tmp")
    tmp.write_text(page, encoding="utf-8")
    os.replace(tmp, out)
    return out


def add_real_interview(ctx, date: dt.date, outcome: str, stage: str = "", note: str = "") -> Dict[str, Any]:
    if outcome not in REAL_OUTCOMES:
        raise ValueError("outcome must be advanced or declined")
    item = {
        "date": date.isoformat(),
        "outcome": outcome,
        "stage": re.sub(r"\s+", " ", str(stage)).strip()[:120],
        "note": re.sub(r"\s+", " ", str(note)).strip()[:1000],
        "at": now().isoformat(timespec="seconds"),
    }
    with file_lock(ctx.paths, "history", blocking=True):
        hist = _history(ctx)
        interviews = list(hist.data.get("real_interviews") or [])
        interviews.append(item)
        hist.data["real_interviews"] = interviews
        hist.save()
    totals = {name: sum(row.get("outcome") == name for row in interviews if isinstance(row, dict))
              for name in REAL_OUTCOMES}
    return {"date": item["date"], "outcome": outcome, "counts": totals}
