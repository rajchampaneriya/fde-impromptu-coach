"""Case Drill's week: the Saturday redo of the weakest case, the Sunday review page (8-week trends
in inline SVG, the recurring weak spot, the gap between the learner's scores and the coach's, the
week's best story and next week's single focus), the phase gates, the local story library and the
safety checks (private names, human calibration) that the scorecard and the coach use.
"""
from __future__ import annotations

import datetime as dt
import html
import json
import random
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from . import case, macos
from .case import DIM_KEYS, DIMENSIONS, HEADLINE_BY_SECONDS, HEADLINE_ELITE_SECONDS, PHASES
from .case_score import scores_of, self_done
from .state import History, _read_json, _write_json, now, today

FOCUS = {
    "storytelling": f"Start your headline by 0:{HEADLINE_BY_SECONDS:02d} (0:{HEADLINE_ELITE_SECONDS:02d} for top-1%), before any background, and end on a real choice.",
    "strategy": "Lock the business decision and one primary metric first, then name the 2-3 unknowns that could change your call.",
    "domain": "Use metrics that fit this exact operation and connect where the data is messy to the workflow.",
    "system_design": "Defer architecture until the decision is clear, then name the top two failure modes, their guardrails and cost per transaction.",
    "product": "Scope the first decision-ready milestone to the deadline and state honest value math out loud (flagging missing data).",
    "leadership": "First sentence answers; concede what is true, hold what matters, end on a next step.",
}
DIM_LABELS = dict(DIMENSIONS)
METRICS = (("words_per_minute", "Words per minute"), ("fillers_per_minute", "Fillers per minute"),
           ("time_to_headline", "Time to headline (s)"), ("longest_pause", "Longest pause (s)"))


def monday(date: dt.date) -> dt.date:
    return date - dt.timedelta(days=date.weekday())


def _hist(ctx) -> History:
    from .case_session import case_history
    return case_history(ctx)


def _avg(values: Sequence[float]) -> Optional[float]:
    vals = [float(v) for v in values if v is not None]
    return round(sum(vals) / len(vals), 2) if vals else None


def _sessions(hist: History, start: dt.date, end: dt.date) -> List[Dict[str, Any]]:
    return [hist.sessions[k] for k in sorted(hist.sessions)
            if start.isoformat() <= k <= end.isoformat() and hist.sessions[k].get("recorded")]


# --------------------------------------------------------------------------- the Saturday redo

def weakest_this_week(hist: History, date: dt.date) -> Optional[Dict[str, Any]]:
    """The week's lowest-scoring case (the coach's scores when there are any, else the learner's);
    the earliest wins a tie. Redos never count."""
    scored = [(sum(scores_of(s).values()) / len(scores_of(s)), s["date"], s)
              for s in _sessions(hist, monday(date), date - dt.timedelta(days=1))
              if s.get("kind") != "redo" and scores_of(s)]
    return min(scored, key=lambda x: (x[0], x[1]))[2] if scored else None


def build_redo(hist: History, cfg: Dict[str, Any], date: dt.date) -> Tuple[Dict[str, Any], List[str]]:
    """The week's weakest case again, in the current phase, with three new follow-ups."""
    original = weakest_this_week(hist, date)
    if original is None:
        raise RuntimeError("Nothing scored this week yet: score a case first (fde-coach case score --self ...).")
    phase = case.current_phase(hist)
    ph = PHASES[phase]
    variant, story_seconds = case.story_shape(hist, phase)
    asked = {q["text"] for q in original.get("follow_ups") or []}
    if original.get("kind") == "story":
        n = len([s for s in hist.sessions.values() if s.get("kind") == "story"])
        follow = case.story_follow_ups(n + 2, skip=sorted(asked))
    else:
        follow = [q for q in original.get("spare_follow_ups") or [] if q["text"] not in asked] or \
            case.story_follow_ups(0, skip=sorted(asked))
    interruption, at = "", None
    if ph["interruption"]:
        at = case.interruption_at(date, story_seconds)
        lines = [x for x in case.bank().get("interruptions") or [] if x != original.get("interruption")]
        interruption = random.Random(f"{date.isoformat()}:redo").choice(lines)
    content = {
        "source": "redo", "kind": "redo", "redo_of": original["date"], "redo_kind": original.get("kind"),
        "phase": phase, "phase_name": ph["name"], "variant": variant, "story_seconds": story_seconds,
        "cold": False, "interrupt_at": at, "interruption": interruption, "domain": original.get("domain", ""),
        "domain_label": original.get("domain_label", ""), "target_role": original.get("target_role", ""),
        "case": original.get("case"), "case_id": original.get("case_id", ""), "follow_ups": follow,
        "spare_follow_ups": [], "brief": original.get("brief", ""), "program_week": case.program_week(hist, date),
        "carry_fix": case.last_fix(hist, date), "focus": case.week_focus(hist, date),
    }
    for key in ("story_classic", "question_back"):        # a Friday story keeps its framing and its close
        if original.get(key):
            content[key] = original[key]
    if isinstance((original.get("opener") or {}).get("classic"), int):
        from .case_classics import redo_opener
        content["opener"] = redo_opener(hist, original["opener"], date, phase, cfg)
    avg = sum(scores_of(original).values()) / len(scores_of(original))
    return content, [f"redo of {original['date']} (average {avg:.1f}), three new follow-ups"]


# --------------------------------------------------------------------------- phases

def phase_since(hist: History) -> Optional[dt.date]:
    since = case.phase_state(hist).get("since")
    if since:
        return dt.date.fromisoformat(since)
    first = case.first_session_date(hist)
    return monday(first) if first else None


def gate(ctx, date: Optional[dt.date] = None) -> Dict[str, Any]:
    """The current phase's gate: each criterion, whether it is met, and whether the phase can move up."""
    date = date or today()
    hist = _hist(ctx)
    phase = case.current_phase(hist)
    since = phase_since(hist)
    weeks = ((date - since).days // 7) if since else 0
    min_weeks = int((ctx.cfg.get("case") or {}).get("min_weeks_per_phase", 4))
    in_phase = [s for s in _sessions(hist, dt.date(2000, 1, 1), date) if int(s.get("phase", 1)) == phase]
    scored = [s for s in in_phase if scores_of(s)]
    two_weeks = [s for s in scored if s["date"] >= (date - dt.timedelta(days=13)).isoformat()]
    crit: List[Dict[str, Any]] = []

    def add(name: str, met: bool, detail: str) -> None:
        crit.append({"name": name, "met": bool(met), "detail": detail})

    if phase == 1:
        last5 = [s for s in in_phase if (s.get("analysis") or {}).get("metrics")][-5:]
        hits = sum(1 for s in last5 if (s["analysis"]["metrics"].get("time_to_headline") is not None
                                        and s["analysis"]["metrics"]["time_to_headline"] <= HEADLINE_BY_SECONDS))
        add(f"Headline within {HEADLINE_BY_SECONDS} s in 4 of the last 5 sessions", len(last5) == 5 and hits >= 4,
            f"{hits} of the last {len(last5)}" + ("" if len(last5) == 5 else " (needs 5 transcribed sessions)"))
        last = scored[-5:]
        for k in ("storytelling", "strategy"):
            a = _avg([scores_of(s).get(k) for s in last])
            add(f"{DIM_LABELS[k]} averages at least 3", len(last) == 5 and a is not None and a >= 3,
                f"{a if a is not None else '-'} over the last {len(last)}" + ("" if len(last) == 5 else " (needs 5 scored)"))
    else:
        floor = 3.5 if phase == 2 else 4.0
        enough = len(two_weeks) >= 5
        for k in DIM_KEYS:
            a = _avg([scores_of(s).get(k) for s in two_weeks])
            add(f"{DIM_LABELS[k]} averages at least {floor:g} over two weeks", enough and a is not None and a >= floor,
                f"{a if a is not None else '-'} over {len(two_weeks)} sessions" + ("" if enough else " (needs 5)"))
        if phase == 2:
            mets = [(s.get("analysis") or {}).get("metrics") for s in two_weeks]
            over = sum(1 for m in mets if m and any(m.get("follow_up_ran_over") or []))
            add("No follow-up answer still running when its slide ends", enough and over == 0 and all(mets),
                f"{over} session(s) ran over" if all(mets) else "needs a transcript for every session")
        else:
            hires = [h for s in in_phase for h in s.get("human_scores") or [] if h.get("hire") == "yes"]
            add("A human mock scored \u201cwould hire\u201d", bool(hires),
                f"{len(hires)} would-hire" if hires else "log one: fde-coach case human-score DATE --scores ... --by NAME --hire yes")
    met = bool(crit) and all(c["met"] for c in crit)
    return {"phase": phase, "name": PHASES[phase]["name"], "since": since.isoformat() if since else None,
            "weeks_in_phase": weeks, "min_weeks": min_weeks, "criteria": crit, "met": met,
            "can_move": met and weeks >= min_weeks and phase < 3, "graduated": met and phase == 3,
            "missing": [c["name"] + f" ({c['detail']})" for c in crit if not c["met"]]
            + ([f"{min_weeks} weeks in the phase ({weeks} so far)"] if weeks < min_weeks and phase < 3 else [])}


def set_phase(ctx, n: int, how: str = "manual", since: Optional[dt.date] = None) -> Dict[str, Any]:
    from .state import file_lock
    if n not in PHASES:
        raise ValueError("phase must be 1, 2 or 3")
    since = since or monday(today())
    with file_lock(ctx.paths, "history", blocking=True):
        hist = _hist(ctx)
        old = case.phase_state(hist)
        log = list(old.get("log") or [])
        log.append({"phase": n, "from": since.isoformat(), "how": how})
        hist.data["phase"] = {"current": n, "since": since.isoformat(), "how": how, "log": log}
        hist.save()
    return hist.data["phase"]


# --------------------------------------------------------------------------- trends

def week_scores(hist: History, start: dt.date) -> Dict[str, Optional[float]]:
    ss = [scores_of(s) for s in _sessions(hist, start, start + dt.timedelta(days=6))
          if s.get("kind") != "redo" and scores_of(s)]
    return {k: _avg([x.get(k) for x in ss]) for k in DIM_KEYS}


def week_metrics(hist: History, start: dt.date) -> Dict[str, Optional[float]]:
    ms = [(s.get("analysis") or {}).get("metrics") or {}
          for s in _sessions(hist, start, start + dt.timedelta(days=6)) if s.get("kind") != "redo"]
    out = {k: _avg([m.get(k) for m in ms]) for k, _ in METRICS}
    out["follow_up_seconds"] = _avg([sum(m["follow_up_seconds"]) / len(m["follow_up_seconds"])
                                     for m in ms if m.get("follow_up_seconds")])
    return out


def weak_spot(hist: History, date: dt.date) -> Optional[str]:
    """The dimension with the lowest average over the last two weeks; ties go to the one that was
    the session's lowest most often."""
    ss = [scores_of(s) for s in _sessions(hist, monday(date) - dt.timedelta(days=7), date) if scores_of(s)]
    if not ss:
        return None
    lowest = {k: sum(1 for x in ss if x.get(k) == min(x.values())) for k in DIM_KEYS}
    return min(DIM_KEYS, key=lambda k: (_avg([x.get(k) for x in ss]) or 9, -lowest[k], DIM_KEYS.index(k)))


def self_coach_gap(hist: History, start: dt.date, end: dt.date) -> Dict[str, Optional[float]]:
    pairs = [((s.get("self") or {}).get("scores") or {}, (s.get("coach") or {}).get("scores") or {})
             for s in _sessions(hist, start, end)]
    pairs = [(a, b) for a, b in pairs if a and b]
    return {k: _avg([a[k] - b[k] for a, b in pairs]) for k in DIM_KEYS}


def best_of_week(hist: History, date: dt.date) -> Optional[Dict[str, Any]]:
    ss = [s for s in _sessions(hist, monday(date), date) if scores_of(s)]
    return max(ss, key=lambda s: (sum(scores_of(s).values()) / len(scores_of(s)), s["date"])) if ss else None


def sparkline(values: Sequence[Optional[float]], lo: float, hi: float, labels: Sequence[str], fmt: str = "{:.1f}") -> str:
    """A small inline SVG line chart; missing weeks leave a gap."""
    w, h, pad = 260, 70, 8
    n = max(1, len(values) - 1)
    span = (hi - lo) or 1.0

    def xy(i: int, v: float) -> Tuple[float, float]:
        return pad + (w - 2 * pad) * i / n, h - pad - (h - 2 * pad) * (min(max(v, lo), hi) - lo) / span

    parts, run = [], []
    for i, v in enumerate(values):
        if v is None:
            if len(run) > 1:
                parts.append(run)
            run = []
            continue
        run.append(xy(i, v))
    if len(run) > 1:
        parts.append(run)
    lines = "".join('<polyline fill="none" stroke="var(--blue)" stroke-width="2" points="'
                    + " ".join(f"{x:.1f},{y:.1f}" for x, y in r) + '"/>' for r in parts)
    dots = "".join(f'<circle cx="{xy(i, v)[0]:.1f}" cy="{xy(i, v)[1]:.1f}" r="3" fill="var(--blue)"><title>'
                   f'{html.escape(labels[i])}: {fmt.format(v)}</title></circle>' for i, v in enumerate(values) if v is not None)
    grid = "".join(f'<line x1="{pad}" x2="{w - pad}" y1="{xy(0, g)[1]:.1f}" y2="{xy(0, g)[1]:.1f}" stroke="var(--line)"/>'
                   for g in (lo, (lo + hi) / 2, hi))
    return f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="8-week trend">{grid}{lines}{dots}</svg>'


# --------------------------------------------------------------------------- safety: names and calibration

ORG_SUFFIX = re.compile(r"\b((?:[A-Z][a-zA-Z&'-]+\s){1,3}(?:Bank|Group|Health|Hospital|Insurance|Telecom|Energy|"
                        r"Pharma|Pharmaceuticals|Capital|Partners|Holdings|Systems|Technologies|Labs|Corp|Inc|Ltd|LLC|"
                        r"Motors|Airlines|Retail|Foods|Logistics|Mutual|Council|Authority))\b")


def name_check(session: Dict[str, Any], transcript: Optional[Dict[str, Any]], cfg: Dict[str, Any]) -> List[str]:
    """Reminders to anonymize: any case.private_names in the transcript, and company-like names the
    brief did not contain."""
    if not transcript:
        return []
    text = " ".join(w["w"] for w in transcript["words"])
    out: List[str] = []
    for name in (cfg.get("case") or {}).get("private_names") or []:
        n = str(name).strip()
        if n and re.search(rf"(?i)(?<![A-Za-z]){re.escape(n)}(?![A-Za-z])", text):
            out.append(f"Private name in the transcript: \u201c{n}\u201d. Anonymize it before you share this video.")
    brief = json.dumps(session.get("case") or {}).lower()
    seen = set()
    for m in ORG_SUFFIX.finditer(text):
        org = m.group(1).strip()
        if org.lower() not in brief and org.lower() not in seen:
            seen.add(org.lower())
            out.append(f"\u201c{org}\u201d is not in the brief. If it is a real client or employer, anonymize it.")
    return out


def human_agreement(hist: History) -> Dict[str, Any]:
    """How often self, coach and human scores agree: exact and within 1, per pair."""
    pairs = {"you and the coach": [], "you and humans": [], "the coach and humans": []}
    for s in hist.sessions.values():
        me = (s.get("self") or {}).get("scores") or {}
        co = ((s.get("coach") or {}).get("scores") or {}) if self_done(s) else {}
        for a, b, key in ((me, co, "you and the coach"),):
            if a and b:
                pairs[key] += [(a[k], b[k]) for k in DIM_KEYS]
        for hs in s.get("human_scores") or []:
            hu = hs.get("scores") or {}
            if me:
                pairs["you and humans"] += [(me[k], hu[k]) for k in DIM_KEYS]
            if co:
                pairs["the coach and humans"] += [(co[k], hu[k]) for k in DIM_KEYS]
    out = {}
    for key, ps in pairs.items():
        out[key] = {"n": len(ps), "exact": round(100 * sum(a == b for a, b in ps) / len(ps)) if ps else None,
                    "within_1": round(100 * sum(abs(a - b) <= 1 for a, b in ps) / len(ps)) if ps else None}
    return out


def coach_drift(hist: History) -> Dict[str, Any]:
    """The coach's average minus the humans' over the last four human-scored videos."""
    rows = []
    for k in sorted(hist.sessions):
        s = hist.sessions[k]
        co = ((s.get("coach") or {}).get("scores") or {}) if self_done(s) else {}
        hs = s.get("human_scores") or []
        if co and hs:
            hu = _avg([sum(h["scores"].values()) / len(h["scores"]) for h in hs])
            rows.append((k, sum(co.values()) / len(co), hu, s))
    last = rows[-4:]
    drift = _avg([c - h for _, c, h, _ in last]) if len(last) == 4 else None
    return {"videos": len(rows), "drift": drift, "warn": drift is not None and drift > 0.75,
            "dates": [d for d, _, _, _ in last]}


def calibration_anchors(ctx) -> List[str]:
    """When the coach drifts generous, the human-scored videos go into the scoring prompt."""
    hist = _hist(ctx)
    d = coach_drift(hist)
    if not d["warn"]:
        return []
    out = []
    for date in d["dates"]:
        s = hist.sessions[date]
        hu = s["human_scores"][-1]["scores"]
        co = s["coach"]["scores"]
        title = "a Friday story" if case.is_story(s) else f"{(s.get('case') or {}).get('company')} ({s.get('domain_label')})"
        out.append(f"{date}, {title}: humans " + ", ".join(f"{k} {hu[k]}" for k in DIM_KEYS)
                   + "; you gave " + ", ".join(f"{k} {co[k]}" for k in DIM_KEYS))
    return out


def add_human_score(ctx, date: dt.date, scores: Dict[str, int], by: str, hire: str = "", note: str = "") -> Dict[str, Any]:
    """A mentor's or peer's six scores for one recorded video (and, for a mock, would they hire)."""
    from .case_score import recorded_session, update_session
    recorded_session(ctx, date)
    item = {"scores": scores, "by": re.sub(r"\s+", " ", by).strip()[:80], "hire": hire, "note": note.strip()[:300],
            "at": today().isoformat()}
    s = update_session(ctx, date, lambda x: x.setdefault("human_scores", []).append(item)) or {}
    hist = _hist(ctx)
    return {"date": date.isoformat(), "human": item,
            "coach": (s.get("coach") or {}).get("scores") if self_done(s) else "hidden until you score yourself",
            "self": (s.get("self") or {}).get("scores"), "agreement": human_agreement(hist), "coach_drift": coach_drift(hist)}


# --------------------------------------------------------------------------- the review page

def review_path(paths, sunday: dt.date) -> Path:
    return paths.case / f"review_{sunday.isoformat()}.html"


def _e(x: Any) -> str:
    return html.escape(str(x if x is not None else ""), quote=True)


def review(ctx, date: Optional[dt.date] = None, focus: str = "", move_phase: bool = True) -> Dict[str, Any]:
    """Write the week's review page and set next week's single focus (shown on every intro slide)."""
    from .state import file_lock
    from . import case_growth
    date = date or today()
    start = monday(date)
    sunday = start + dt.timedelta(days=6)
    hist = _hist(ctx)
    growth = case_growth.growth_report(ctx, sunday)
    growth_areas = growth["growth_areas"]
    top_growth_area = growth_areas[0] if growth_areas else None
    weeks = [start - dt.timedelta(days=7 * i) for i in range(7, -1, -1)]
    labels = [w.strftime("%d %b") for w in weeks]
    trend = {w: week_scores(hist, w) for w in weeks}
    mtrend = {w: week_metrics(hist, w) for w in weeks}
    weak = weak_spot(hist, sunday)
    default_focus = (top_growth_area["drill"] if top_growth_area else FOCUS[weak] if weak else "")
    text = focus.strip() or default_focus
    focus_dimension = top_growth_area["dimension"] if top_growth_area and not focus.strip() else weak
    current = start == monday(today())      # a past week's review never moves today's focus or phase
    if text and current:
        with file_lock(ctx.paths, "history", blocking=True):
            h2 = _hist(ctx)
            h2.data["focus"] = {"week_of": (start + dt.timedelta(days=7)).isoformat(),
                                "dimension": focus_dimension or "",
                                "text": text, "set_at": now().isoformat(timespec="seconds"),
                                "how": "by hand" if focus.strip() else "review"}
            h2.save()
    g = gate(ctx, sunday)
    moved = None
    if move_phase and current and g["can_move"]:
        set_phase(ctx, g["phase"] + 1, how="gate", since=start + dt.timedelta(days=7))
        moved = g["phase"] + 1
    week_sessions = _sessions(hist, start, sunday)
    gap_week = self_coach_gap(hist, start, sunday)
    gap_all = self_coach_gap(hist, weeks[0], sunday)
    best = best_of_week(hist, sunday)
    agree = human_agreement(hist)
    drift = coach_drift(hist)

    def last(v: Optional[float]) -> str:
        return "-" if v is None else f"{v:.1f}"

    charts = "".join(f'<div class="chart"><b>{_e(label)}</b><span class="last">{last(trend[start][k])}</span>'
                     f'{sparkline([trend[w][k] for w in weeks], 1, 5, labels)}</div>' for k, label in DIMENSIONS)
    mcharts = ""
    for k, label in METRICS + (("follow_up_seconds", "Seconds per follow-up"),):
        vals = [mtrend[w][k] for w in weeks]
        known = [v for v in vals if v is not None]
        if known:
            lo, hi = min(known), max(known)
            mcharts += (f'<div class="chart"><b>{_e(label)}</b><span class="last">{last(vals[-1])}</span>'
                        f'{sparkline(vals, lo - 1, hi + 1, labels)}</div>')
    gap_rows = "".join(f"<tr><td>{_e(DIM_LABELS[k])}</td><td class='num'>{_e('-' if gap_week[k] is None else f'{gap_week[k]:+.1f}')}</td>"
                       f"<td class='num'>{_e('-' if gap_all[k] is None else f'{gap_all[k]:+.1f}')}</td></tr>" for k in DIM_KEYS)
    sess_rows = "".join(
        f"<tr><td>{_e(s['date'])}</td><td>{_e(s.get('kind'))}</td><td>{_e(s.get('domain_label'))}</td>"
        f"<td class='num'>{_e(round(sum(scores_of(s).values()) / len(scores_of(s)), 1) if scores_of(s) else '-')}</td>"
        f"<td>{'blind' if (s.get('self') or {}).get('scores') else 'skipped' if self_done(s) else 'not yet'}</td></tr>"
        for s in week_sessions)
    best_html = "<p class='sub'>No scored case this week.</p>"
    if best:
        title = "Your story" if case.is_story(best) else f"{(best.get('case') or {}).get('company')} · {best.get('domain_label')}"
        avg = sum(scores_of(best).values()) / len(scores_of(best))
        best_html = (f"<div class='fu'><p class='label'>The week's best story</p><p class='a'><b>{_e(best['date'])}</b>: "
                     f"{_e(title)} (average {avg:.1f})</p><p class='q'>Keep it: <code>fde-coach case promote {_e(best['date'])}</code></p></div>")
    gate_rows = "".join(f"<li>{'✓' if c['met'] else '✗'} {_e(c['name'])}: {_e(c['detail'])}</li>" for c in g["criteria"])
    moved_html = f"<div class='fixbox'>Gate met: phase {moved} starts on Monday.</div>" if moved else ""
    agree_rows = "".join(f"<tr><td>{_e(k)}</td><td class='num'>{_e(v['n'])}</td><td class='num'>{_e('-' if v['exact'] is None else str(v['exact']) + '%')}</td>"
                         f"<td class='num'>{_e('-' if v['within_1'] is None else str(v['within_1']) + '%')}</td></tr>" for k, v in agree.items())
    drift_html = (f"<div class='flag'>The coach averages {drift['drift']:+.2f} above humans over the last 4 human-scored "
                  "videos. Those videos now go to the scoring prompt as calibration anchors.</div>") if drift["warn"] else ""
    def signed_gap(value: Optional[float]) -> str:
        return "-" if value is None else f"{value:+.2f}"

    quadrant_rows = "".join(
        f"<tr><td>{_e(case_growth.DIM_LABELS[key])}</td><td>{_e(row['quadrant'].replace('_', ' '))}</td>"
        f"<td class='num'>{_e(row['sessions'])}</td>"
        f"<td class='num'>{_e(signed_gap(row['mean_gap']))}</td>"
        f"<td>{_e(row['human_confirmation'] or '-')}</td></tr>"
        for key, row in growth["quadrants"].items()
    )
    growth_area_rows = []
    for index, area in enumerate(growth_areas, 1):
        evidence = "".join(f"<li>{_e(line)}</li>" for line in area["evidence"])
        watch = area["watch_metric"]
        watch_value = case_growth._value(watch["value"], watch["unit"])
        watch_target = watch["target"] if watch["target"] is not None else "-"
        growth_area_rows.append(
            f"<div class='fu'><p class='label'>#{index} · {_e(area['dimension_label'])}</p>"
            f"<ul>{evidence}</ul><p><b>Drill:</b> {_e(area['drill'])}</p>"
            f"<p><b>Watch:</b> {_e(watch['label'])} = {_e(watch_value)} "
            f"(target {_e(watch_target)})</p></div>"
        )
    if not growth_area_rows:
        growth_area_rows.append("<p class='sub'>No active growth area yet. Keep recording and scoring blind.</p>")
    scoreboard_rows = "".join(
        f"<tr><td>{_e(row['label'])}</td><td class='num'>{_e(case_growth._value(row['value'], row['unit']))}</td>"
        f"<td class='num'>{_e(row['target'] if row['target'] is not None else '-')}</td>"
        f"<td>{_e(row['trend'])}</td></tr>"
        for row in growth["scoreboard"]
    )
    readiness_rows = "".join(
        f"<tr><td>{_e(outcome)}</td><td class='num'>{_e(row['count'])}</td>"
        f"<td class='num'>{_e(case_growth._value(row['drill_average'], 'score'))}</td>"
        f"<td class='num'>{_e(row['sample_size'])}</td>"
        f"<td class='num'>{_e(case_growth._value(row.get('opener_average'), 'score'))}</td></tr>"
        for outcome, row in growth["readiness"]["outcomes"].items()
    )
    last_human = max((h.get("at", "") for s in hist.sessions.values() for h in s.get("human_scores") or []), default="")
    human_due = "" if last_human and last_human >= (sunday - dt.timedelta(days=14)).isoformat() else \
        "<p class='sub'>A human score is due: one video every two weeks (fde-coach case human-score DATE --scores ... --by NAME).</p>"
    from .answers import CSS
    from .case_score import EXTRA_CSS
    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Case Drill review · week of {_e(start.isoformat())}</title><style>{CSS}{EXTRA_CSS}
.charts{{display:grid;grid-template-columns:repeat(auto-fill,minmax(270px,1fr));gap:12px;margin:0 0 22px}}
.chart{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:10px 12px}}
.chart b{{font-size:14px}}.chart .last{{float:right;font-weight:700;color:var(--blue)}}
</style></head>
<body><main>
<div class="kicker">Case Drill · Sunday review · phase {_e(g['phase'])} {_e(g['name'])}</div>
<h1>Week of {_e(start.strftime('%d %B %Y'))}</h1>
<p class="sub">{len(week_sessions)} case(s) recorded this week. No camera today: read, decide the one focus, rest.</p>
{moved_html}
<div class="fixbox"><b>Next week's focus</b>{' (' + _e(top_growth_area['dimension_label']) + ', top growth area)' if top_growth_area and not focus.strip() else ' (' + _e(DIM_LABELS.get(weak, '')) + ', the recurring weak spot)' if weak and not focus.strip() else ''}: {_e(text or 'score a few cases first')}</div>
<h2>Eight weeks, per dimension</h2><div class="charts">{charts}</div>
<h2>Delivery, measured not scored</h2><div class="charts">{mcharts or '<p class="sub">No transcripts yet.</p>'}</div>
<h2>This week</h2><table class="grid"><tr><th>Date</th><th>Kind</th><th>Domain</th><th>Average</th><th>Self-score</th></tr>{sess_rows}</table>
{best_html}
<h2>Blind spots by quadrant</h2><table class="grid"><tr><th>Dimension</th><th>Quadrant</th><th>Paired sessions</th><th>Self minus coach</th><th>Human check</th></tr>{quadrant_rows}</table>
<h2>Top growth areas</h2>{''.join(growth_area_rows)}
<h2>Scoreboard and interview readiness</h2>
<table class="grid"><tr><th>Metric</th><th>Value</th><th>Target</th><th>Trend</th></tr>{scoreboard_rows}</table>
<h3>Real interview outcomes</h3>
<table class="grid"><tr><th>Outcome</th><th>Loops</th><th>Prior 14-day drill average</th><th>With drill data</th><th>Prior 14-day opener average</th></tr>{readiness_rows}</table>
{case_growth.classics_html(growth)}
<h2>Your scores minus the coach's</h2><table class="grid"><tr><th>Dimension</th><th>This week</th><th>Eight weeks</th></tr>{gap_rows}</table>
<h2>Calibration</h2>{drift_html}<table class="grid"><tr><th>Agreement</th><th>Scores</th><th>Exact</th><th>Within 1</th></tr>{agree_rows}</table>{human_due}
<h2>The phase gate</h2><p class="sub">Phase {_e(g['phase'])} {_e(g['name'])}, week {_e(g['weeks_in_phase'] + 1)} (moves up when the gate is met and {_e(g['min_weeks'])} weeks have passed).</p>
<ul>{gate_rows}</ul>
<footer>Watch the trend; don't chase the numbers. Rubric: references/case_rubric.md.</footer>
</main></body></html>
"""
    out = review_path(ctx.paths, sunday)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    return {"page": str(out), "week_of": start.isoformat(), "focus": text, "weak_spot": weak,
            "phase": moved or g["phase"], "moved_to": moved, "gate_met": g["met"], "sessions": len(week_sessions),
            "best": best["date"] if best else None, "coach_drift": drift["drift"], "calibration_warning": drift["warn"]}


# --------------------------------------------------------------------------- the story library

def library_path(paths) -> Path:
    from .case_classics import library_path as path
    return path(paths)


def promote(ctx, date: dt.date) -> Dict[str, Any]:
    """Keep a recorded, scored case in the local story library (never in the repo)."""
    from .case_score import coach_path
    s = _hist(ctx).get(date)
    if not s or not s.get("recorded"):
        raise RuntimeError(f"No recorded case on {date.isoformat()}.")
    if not scores_of(s):
        raise RuntimeError(f"Score the case on {date.isoformat()} first (fde-coach case score --date {date.isoformat()} --self ...).")
    coach = _read_json(coach_path(ctx.paths, date), {})
    c = s.get("case") or {}
    entry = {"date": s["date"], "kind": s.get("kind"), "domain": s.get("domain_label"),
             "title": "Your story" if case.is_story(s) else f"{c.get('company')}: {c.get('ask')}",
             "brief": c.get("situation"), "listener": (c.get("listener") or {}).get("role"),
             "scores": scores_of(s), "fix": s.get("fix") or coach.get("fix", ""),
             "model_answer": coach.get("model_answer"), "best_for": coach.get("best_for", ""),
             "probes": [p for p in coach.get("probes") or [] if isinstance(p, int)],   # the classics it answers
             "video": s.get("video_path"), "youtube": (s.get("youtube") or {}).get("url", ""),
             "promoted_at": now().isoformat(timespec="seconds")}
    path = library_path(ctx.paths)
    lib = _read_json(path, {"stories": []})
    lib["stories"] = [x for x in lib.get("stories") or [] if x.get("date") != entry["date"]] + [entry]
    lib["stories"].sort(key=lambda x: x["date"])
    _write_json(path, lib)
    return {"library": str(path), "date": entry["date"], "title": entry["title"], "stories": len(lib["stories"])}


# --------------------------------------------------------------------------- the weekend runs

def weekend_run(ctx, date: dt.date) -> Dict[str, Any]:
    """The scheduled run on a day outside case.days: Saturday offers the redo, Sunday writes the review."""
    from . import case_session, practice
    from .config import APP_NAME
    from .state import lock_is_held
    if date.weekday() == case.weekday_of(ctx.cfg, "review_day", "Sun"):
        out = review(ctx, date)
        macos.open_path(Path(out["page"]))
        macos.notify("Case Drill: your week in review", f"Next week's focus: {out['focus'] or 'score a few cases first'}")
        return {"ok": True, "review": out["page"], "focus": out["focus"], "moved_to": out["moved_to"]}
    if date.weekday() != case.weekday_of(ctx.cfg, "redo_day", "Sat"):
        return {"ok": True, "off_day": True}
    try:
        session, _ = case_session.ensure_today(ctx)
    except Exception as exc:  # noqa: BLE001 - a bonus must never fail loudly
        return {"ok": True, "off_day": True, "redo": None, "note": str(exc)}
    if session.get("recorded"):
        return {"ok": True, "already_recorded": True}
    if session.get("kind") != "redo":
        return {"ok": True, "off_day": True, "redo": None, "note": "nothing scored this week to redo"}
    macos.notify("Case Drill: Saturday redo", f"Your weakest case this week ({session['redo_of']}), three new follow-ups.")
    if not lock_is_held(ctx.paths, "session"):
        answer = macos.dialog(f"Saturday bonus: redo {session['redo_of']}'s case, your weakest this week, against three "
                              "new follow-ups (about 10 minutes on camera). Never required.", APP_NAME,
                              ["Later", "Start now"], "Start now", timeout_seconds=900)
        if answer == "Start now":
            practice.run_session(ctx, case_session.SPEC)
    return {"ok": True, "redo": session["redo_of"], "deck": session["deck_path"]}
