"""Case Drill content: the offline case bank (assets/case_bank.json), the story spine, the six
rubric dimensions, the three phases, which domain a weekday gets, and the case of the day
(Claude first, checked for novelty against history; the bank when Claude is unreachable, so a
deck is always built).

Every company is fictional. Friday's "your story" brief comes from case.stories in the
learner's local config, never from the repo, and it is never sent to Claude.
"""
from __future__ import annotations

import datetime as dt
import json
import logging
import os
import random
import re
import subprocess
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .config import ASSETS_DIR, REFERENCES_DIR, Paths
from .state import History, parse_days

log = logging.getLogger("fdecoach")

BANK_FILE = ASSETS_DIR / "case_bank.json"
DESIGN_FILE = REFERENCES_DIR / "case_design.md"

# Single timing contract across card, deck, phase gate and scoring:
# the hook + headline window closes at 0:30 from the story start; starting by 0:20 is the top-1% pace.
HEADLINE_BY_SECONDS = 30
HEADLINE_ELITE_SECONDS = 20
DEFAULT_CARRY_FIX = "First case: no fix yet. Start your recommendation by 0:30 (aim for 0:20), before any background."

# The canonical 5:00 (300 s) story spine; `story_beats(story_seconds)` scales it to the session clock
# (e.g. 360 s in phase 1, 180 s C-suite or 600 s deep dive in phase 3) so beat budgets always sum to story_seconds.
BEATS = (
    ("hook", "Hook", 15,
     "A brief point of view or tension that makes the listener lean in and clears room for your headline."),
    ("headline", "Headline", 20,
     "Your recommendation and the outcome it buys, started by 0:30 (0:20 for top-1%), before any background."),
    ("clarity", "Clarity", 55,
     "The business decision behind the ask, one primary success metric (plus 1-2 guardrails), and the 2-3 unknowns "
     "that could change your recommendation."),
    ("alignment", "Alignment", 45,
     "Who wins and who loses: the sponsor, the skeptic, and the trade-off you put to them."),
    ("reality", "Reality", 70,
     "After the decision is clear: data quality, architecture shaped by messy feeds, evals, top two failure modes, "
     "build vs buy, cost and latency."),
    ("execution", "Execution", 70,
     "The first decision-ready milestone scoped to the deadline/constraint, adoption, honest value math out loud "
     "(baseline, target, value vs cost to serve; state missing denominators instead of inventing them), go/no-go gate."),
    ("open_loop", "Open loop", 25,
     "End on a real choice that invites the listener in."),
)

_NUM_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
    "fourteen": 14, "sixteen": 16, "eighteen": 18, "twenty": 20, "twenty-four": 24,
}


def deadline_horizon(case_obj: Optional[Dict[str, Any]]) -> Optional[str]:
    """Extract the earliest concrete deadline from a timeline constraint (e.g. '4-week' or '9-month'), if any."""
    c = case_obj or {}
    if c.get("constraint_kind") != "timeline":
        return None
    txt = str(c.get("constraint") or "")
    candidates: List[Tuple[float, str]] = []
    # Match explicit "<N> <unit>" or "<N>-<unit>" as well as trailing "... in four." after an earlier unit.
    unit_matches = list(re.finditer(
        r"\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fourteen|sixteen|eighteen|twenty)"
        r"[\s-]+(day|days|week|weeks|month|months|quarter|quarters)\b",
        txt, flags=re.IGNORECASE,
    ))
    last_unit = ""
    for m in unit_matches:
        raw_n, raw_u = m.group(1).lower(), m.group(2).lower().rstrip("s")
        n = int(raw_n) if raw_n.isdigit() else _NUM_WORDS.get(raw_n, 0)
        if n <= 0:
            continue
        days = n * {"day": 1, "week": 7, "month": 30, "quarter": 90}[raw_u]
        candidates.append((days, f"{n}-{raw_u}"))
        last_unit = raw_u
    if last_unit:
        for m in re.finditer(
            r"\bin\s+(\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)(?=[\s.,;]|$)",
            txt, flags=re.IGNORECASE,
        ):
            after = txt[m.end():m.end() + 14].lower()
            if re.match(r"^[\s-]+(day|week|month|quarter)", after):
                continue
            raw_n = m.group(1).lower()
            n = int(raw_n) if raw_n.isdigit() else _NUM_WORDS.get(raw_n, 0)
            if n > 0:
                days = n * {"day": 1, "week": 7, "month": 30, "quarter": 90}[last_unit]
                candidates.append((days, f"{n}-{last_unit}"))
    return min(candidates, key=lambda x: x[0])[1] if candidates else None


def execution_what(case_obj: Optional[Dict[str, Any]] = None) -> str:
    horizon = deadline_horizon(case_obj)
    first_slice = (f"The {horizon} decision-ready milestone buyers/users touch inside the deadline"
                   if horizon else "The first decision-ready milestone inside the constraint")
    return (f"{first_slice}, adoption, honest value math out loud (baseline, target, value vs cost to serve; "
            "flag missing denominators rather than inventing numbers), and the go/no-go gate.")


def story_beats(story_seconds: Optional[int] = None,
                case_obj: Optional[Dict[str, Any]] = None) -> Tuple[Tuple[str, str, int, str], ...]:
    """Return the seven beats scaled in 5-second steps so their budgets sum to `story_seconds`,
    with Hook + Headline respecting `HEADLINE_BY_SECONDS` whenever the story is >= 3:00."""
    base_total = sum(secs for _, _, secs, _ in BEATS)
    total = int(story_seconds or base_total)
    if total <= 0:
        total = base_total
    raw = [secs * total / base_total for _, _, secs, _ in BEATS]
    rounded = [max(5, int(round(x / 5.0)) * 5) for x in raw]
    # Keep Hook <= 20 s on standard stories so the speaker starts Headline before 0:30.
    if total >= 180 and rounded[0] > 20:
        rounded[0] = 20
    if total <= 180:
        rounded[0] = min(rounded[0], 10)
        rounded[1] = min(rounded[1], 15)
    diff = total - sum(rounded)
    # Distribute 5-second adjustments across CARE beats first so Hook/Headline stay crisp.
    order = (2, 4, 5, 3, 6, 1, 0)
    idx = 0
    while diff != 0 and idx < 200:
        slot = order[idx % len(order)]
        step = 5 if diff > 0 else -5
        if step < 0 and rounded[slot] + step < 10:
            idx += 1
            continue
        if abs(diff) < 5:
            rounded[slot] += diff
            break
        rounded[slot] += step
        diff -= step
        idx += 1
    out: List[Tuple[str, str, int, str]] = []
    for (key, name, _, what), secs in zip(BEATS, rounded):
        if key == "execution" and case_obj is not None:
            what = execution_what(case_obj)
        out.append((key, name, secs, what))
    return tuple(out)


def case_metrics(case_obj: Optional[Dict[str, Any]], domain_key: str = "") -> List[str]:
    """Case-specific primary + guardrail metrics (3-4 items), falling back to a concise domain subset."""
    c = case_obj or {}
    own = [str(m).strip() for m in (c.get("metrics") or []) if str(m).strip()]
    if own:
        return own[:4]
    dom = [str(m).strip() for m in ((domains().get(domain_key) or {}).get("metrics") or []) if str(m).strip()]
    if not dom:
        return []
    blob = " ".join(str(c.get(k) or "") for k in ("company_profile", "situation", "data_reality", "constraint", "ask")).lower()
    ranked = sorted(
        enumerate(dom),
        key=lambda item: (-sum(1 for w in re.findall(r"[a-z0-9]+", item[1].lower()) if len(w) > 3 and w in blob), item[0]),
    )
    return [m for _, m in ranked[:4]]
DIMENSIONS = (
    ("storytelling", "Storytelling"),
    ("strategy", "Strategy"),
    ("domain", "Domain"),
    ("system_design", "System design"),
    ("product", "Product and business"),
    ("leadership", "Leadership under pushback"),
)
DIM_KEYS = tuple(k for k, _ in DIMENSIONS)
SEATS = (("listener", "The listener's seat"), ("skeptic", "The technical skeptic"), ("people", "People and the domain"))
SEAT_KEYS = tuple(k for k, _ in SEATS)
CUE_WORDS = ("Hook", "Headline", "CARE", "Open loop")
PHASES: Dict[int, Dict[str, Any]] = {
    1: {"name": "Structure", "weeks": "1-4", "story": 360, "screen": "beats", "interruption": False,
        "cold": False, "tone": "friendly"},
    2: {"name": "Pressure", "weeks": "5-8", "story": 300, "screen": "cues", "interruption": True,
        "cold": False, "tone": "skeptical"},
    3: {"name": "Boardroom", "weeks": "9-12", "story": 180, "deep_story": 600, "screen": "none",
        "interruption": True, "cold": True, "tone": "panel"},
}
TONE_WORDS = {"friendly": "friendly and curious", "skeptical": "skeptical and pointed",
              "panel": "a two-person panel: the listener and a Chief Architect, both pressing"}
MONTH_DOMAINS = {1: ("financial_services", "telecom", "healthcare", "retail"),
                 2: ("insurance", "manufacturing", "energy", "public_sector")}
STORY_DEFAULT = ("A project where your first plan failed: what you saw, what you changed, what shipped, "
                 "and the number that proved it.")
PANELIST = "Chief Architect"
CONSTRAINT_KINDS = ("budget", "timeline", "regulation", "politics")
FIELD_WORDS = {"company_profile": (8, 25), "situation": (20, 60), "data_reality": (10, 45),
               "constraint": (8, 30), "ask": (5, 20), "interruption": (4, 16)}
CASE_FIELDS = ("company", "company_profile", "situation", "data_reality", "constraint", "constraint_kind",
               "listener", "ask", "techniques", "interruption", "follow_ups")
# Real organisations a fictional company must never be named after (checked against the name only).
REAL_NAMES = (
    "jpmorgan", "chase", "citibank", "citigroup", "wells fargo", "bank of america", "hsbc", "barclays", "lloyds",
    "santander", "goldman", "morgan stanley", "verizon", "at&t", "t-mobile", "vodafone", "comcast", "airtel",
    "kaiser", "mayo clinic", "walmart", "tesco", "kroger", "costco", "amazon", "aldi", "carrefour", "allianz",
    "axa", "geico", "state farm", "aviva", "siemens", "general electric", "bosch", "caterpillar", "exxon",
    "chevron", "national grid", "google", "microsoft", "apple", "meta", "ibm", "openai", "anthropic",
    "databricks", "snowflake", "salesforce", "oracle", "pfizer", "novartis", "roche", "astrazeneca", "fedex",
    "maersk", "accenture", "deloitte", "mckinsey", "infosys", "tata", "reliance", "unilever", "nestle",
)

_BANK: Optional[Dict[str, Any]] = None


# --------------------------------------------------------------------------- the bank

def bank() -> Dict[str, Any]:
    global _BANK
    if _BANK is None:
        _BANK = json.loads(BANK_FILE.read_text(encoding="utf-8"))
    return _BANK


def domains() -> Dict[str, Dict[str, Any]]:
    return bank()["domains"]


def domain_label(key: str) -> str:
    return (domains().get(key) or {}).get("label") or key.replace("_", " ").capitalize()


def cases() -> List[Dict[str, Any]]:
    return bank()["cases"]


def case_by_id(case_id: str) -> Dict[str, Any]:
    for c in cases():
        if c["id"] == case_id:
            return c
    raise KeyError(f"no case {case_id!r} in assets/case_bank.json")


def is_story(session: Dict[str, Any]) -> bool:
    """A Friday story, or a Saturday redo of one: its brief comes from local config and never goes to Claude."""
    return session.get("kind") == "story" or session.get("redo_kind") == "story"


def redact(text: str, names: Sequence[str]) -> str:
    """Private names (client, employer) never leave the Mac: they become [name] before Claude sees text."""
    for n in sorted((str(x).strip() for x in names if str(x).strip()), key=len, reverse=True):
        text = re.sub(rf"(?i)(?<![A-Za-z]){re.escape(n)}(?![A-Za-z])", "[name]", text)
    return text


def words(text: Any) -> int:
    return len(str(text or "").split())


def _clean(text: Any, limit: int = 600) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip().replace("<", "").replace(">", "")[:limit]


def real_name_in(company: str) -> Optional[str]:
    low = f" {company.lower()} "
    for name in REAL_NAMES:
        if re.search(rf"(?<![a-z]){re.escape(name)}(?![a-z])", low):
            return name
    return None


def check_case(c: Dict[str, Any], sets: int = 2, private_names: Sequence[str] = ()) -> List[str]:
    """Problems with one case (from the bank or from Claude); empty when it is fit to use."""
    problems: List[str] = []
    for f in CASE_FIELDS:
        if f not in c:
            problems.append(f"missing {f}")
    if problems:
        return problems
    company = str(c["company"]).strip()
    if not 1 <= words(company) <= 4:
        problems.append("company must be 1-4 words")
    hit = real_name_in(company)
    if hit:
        problems.append(f"company {company!r} names a real organisation ({hit}); invent a fictional one")
    for name in private_names:
        if name and name.lower() in company.lower():
            problems.append("company matches a private name; invent a fictional one")
    for f, (lo, hi) in FIELD_WORDS.items():
        n = words(c.get(f))
        if not lo <= n <= hi:
            problems.append(f"{f} must be {lo}-{hi} words (got {n})")
    for f in ("company", "company_profile", "situation", "data_reality", "constraint", "ask", "interruption"):
        if re.search(r"[<>\n]", str(c.get(f, ""))):
            problems.append(f"{f} has angle brackets or a line break")
    if c.get("constraint_kind") not in CONSTRAINT_KINDS:
        problems.append(f"constraint_kind must be one of {', '.join(CONSTRAINT_KINDS)}")
    listener = c.get("listener") or {}
    if not isinstance(listener, dict) or not str(listener.get("role", "")).strip() \
            or not 3 <= words(listener.get("cares")) <= 12:
        problems.append("listener needs a role and what they care about (3-12 words)")
    techs = c.get("techniques") or []
    known = set(bank().get("techniques") or [])
    if not isinstance(techs, list) or not 1 <= len(techs) <= 3 or (known and not set(techs) <= known):
        problems.append(f"techniques must be 1-3 of {', '.join(sorted(known))}")
    if "metrics" in c and c.get("metrics") is not None:
        ms = c.get("metrics")
        if not isinstance(ms, list) or not 3 <= len(ms) <= 4:
            problems.append("metrics must be 3-4 case-specific metrics (1 primary outcome + 2-3 guardrails)")
        else:
            for m in ms:
                mt = str(m or "").strip()
                if not 1 <= words(mt) <= 6 or re.search(r"[<>\n]", mt):
                    problems.append(f"each metric must be 1-6 plain words (got {mt!r})")
                    break
    if not re.search(r"\d", str(c.get("situation", ""))):
        problems.append("situation needs at least one concrete number")
    fu = c.get("follow_ups")
    if not isinstance(fu, list) or len(fu) != sets:
        problems.append(f"follow_ups must be {sets} set(s) of three")
    else:
        for s in fu:
            if not isinstance(s, list) or [str((x or {}).get("seat")) for x in s] != list(SEAT_KEYS):
                problems.append("each follow-up set is three items, seats listener, skeptic, people in that order")
                break
            for x in s:
                t = str(x.get("text", ""))
                if not t.endswith("?") or not 10 <= words(t) <= 35 or re.search(r"[<>\n]", t):
                    problems.append(f"follow-up must be 10-35 words ending in '?' (got {words(t)} words)")
    return problems


def validate_bank(data: Optional[Dict[str, Any]] = None) -> List[str]:
    """Problems with the bank, empty when it is fit to ship (the tests run this)."""
    from .questions import is_duplicate
    data = data or bank()
    problems: List[str] = []
    doms = data.get("domains") or {}
    for key, d in doms.items():
        if len(d.get("metrics") or []) < 5:
            problems.append(f"domain {key}: needs at least 5 metrics")
    if len(data.get("interruptions") or []) < 8:
        problems.append("interruptions: at least 8")
    sf = data.get("story_follow_ups") or {}
    for seat in SEAT_KEYS:
        if len(sf.get(seat) or []) < 4:
            problems.append(f"story_follow_ups.{seat}: at least 4")
    ids, companies, situations = set(), set(), []
    for c in data.get("cases") or []:
        cid = c.get("id", "?")
        if cid in ids:
            problems.append(f"{cid}: duplicate id")
        ids.add(cid)
        if c.get("company") in companies:
            problems.append(f"{cid}: duplicate company {c.get('company')!r}")
        companies.add(c.get("company"))
        if c.get("domain") not in doms:
            problems.append(f"{cid}: unknown domain {c.get('domain')!r}")
        if not c.get("metrics"):
            problems.append(f"{cid}: missing case-fit metrics list")
        problems += [f"{cid}: {p}" for p in check_case(c)]
        if is_duplicate(str(c.get("situation", "")), situations):
            problems.append(f"{cid}: situation too close to another case")
        situations.append(str(c.get("situation", "")))
    if len(ids) < 40:
        problems.append(f"the bank needs at least 40 cases (has {len(ids)})")
    return problems


# --------------------------------------------------------------------------- program, phase, kind, domain

def first_session_date(hist: History) -> Optional[dt.date]:
    dates = hist.recorded_dates()
    return dates[0] if dates else None


def program_week(hist: History, date: dt.date) -> int:
    """Week 1 is the Monday-to-Sunday week of the first recorded case."""
    first = first_session_date(hist)
    if first is None or first > date:
        return 1
    monday = first - dt.timedelta(days=first.weekday())
    return (date - monday).days // 7 + 1


def month_for(week: int) -> int:
    return 1 if week <= 4 else 2 if week <= 8 else 3


def phase_state(hist: History) -> Dict[str, Any]:
    return dict(hist.data.get("phase") or {"current": 1, "since": None, "how": "start"})


def current_phase(hist: History) -> int:
    return max(1, min(3, int(phase_state(hist).get("current", 1))))


def weekday_of(cfg: Dict[str, Any], key: str, default: str) -> Optional[int]:
    days = parse_days([(cfg.get("case") or {}).get(key) or default])
    return min(days) if days else None


def kind_for(cfg: Dict[str, Any], date: dt.date) -> str:
    """new (Monday to Thursday, and any bonus day), story (Friday), redo (case.redo_day)."""
    if date.weekday() == weekday_of(cfg, "redo_day", "Sat"):
        return "redo"
    if date.weekday() == 4:
        return "story"
    return "new"


def _sessions_before(hist: History, date: dt.date, kind: str) -> List[Dict[str, Any]]:
    return [s for k, s in sorted(hist.sessions.items()) if k < date.isoformat() and s.get("kind") == kind]


def domain_for(hist: History, cfg: Dict[str, Any], date: dt.date) -> Tuple[str, str]:
    """(domain key, target role). Months 1 and 2 give Monday to Thursday the month's four domains
    in a fixed order; month 3 draws from case.target_roles and rotates every domain."""
    month = month_for(program_week(hist, date))
    if month in MONTH_DOMAINS:
        return MONTH_DOMAINS[month][date.weekday() % 4], ""
    n = len(_sessions_before(hist, date, "new"))
    keys = sorted(domains())
    roles = [str(r).strip() for r in (cfg.get("case") or {}).get("target_roles") or [] if str(r).strip()]
    return keys[n % len(keys)], (roles[n % len(roles)] if roles else "")


def story_shape(hist: History, phase: int) -> Tuple[str, int]:
    """(variant, story seconds). Phase 3 alternates the C-suite telling and the deep dive."""
    ph = PHASES[phase]
    if phase != 3:
        return "", int(ph["story"])
    done = sum(1 for s in hist.sessions.values() if s.get("recorded") and s.get("phase") == 3)
    return ("csuite", int(ph["story"])) if done % 2 == 0 else ("deep", int(ph["deep_story"]))


def interruption_at(date: dt.date, story_seconds: int) -> int:
    """A random point 90-150 s into the story, leaving at least a minute to finish it."""
    hi = max(30, min(150, story_seconds - 60))
    lo = min(90, hi)
    return random.Random(f"{date.isoformat()}:interrupt").randint(lo, hi)


# --------------------------------------------------------------------------- fix and focus carried forward

def last_fix(hist: History, before: dt.date) -> str:
    """The one fix from the latest scorecard before `before`: the learner's own, else the coach's,
    which carries only once the learner has scored blind (or skipped it): it is coach output."""
    for key in sorted(hist.sessions, reverse=True):
        if key >= before.isoformat():
            continue
        s = hist.sessions[key]
        mine = s.get("self") or {}
        fix = s.get("fix") or ((s.get("coach") or {}).get("fix") if mine.get("scores") or mine.get("skipped") else "")
        if fix:
            return str(fix)
    return ""


def week_focus(hist: History, date: dt.date) -> str:
    focus = hist.data.get("focus") or {}
    monday = date - dt.timedelta(days=date.weekday())
    return str(focus.get("text", "")) if focus.get("week_of") == monday.isoformat() else ""


# --------------------------------------------------------------------------- Claude

def rubric_text() -> str:
    """The case-writing rubric: the part of case_design.md between its two markers."""
    text = DESIGN_FILE.read_text(encoding="utf-8")
    start, end = "<!-- case-rubric:start -->", "<!-- case-rubric:end -->"
    if start in text and end in text:
        return text.split(start, 1)[1].split(end, 1)[0].strip()
    return text


def past_cases(hist: History, exclude: Optional[dt.date] = None) -> List[Dict[str, Any]]:
    out = []
    for key in sorted(hist.sessions):
        if exclude and key == exclude.isoformat():
            continue
        c = hist.sessions[key].get("case") or {}
        if c and not is_story(hist.sessions[key]):
            out.append(c)
    return out


def build_prompt(domain: str, role: str, phase: int, cfg: Dict[str, Any], hist: History, date: dt.date,
                 brief: str = "", feedback: Sequence[str] = ()) -> str:
    ph = PHASES[phase]
    d = domains().get(domain) or {}
    names = (cfg.get("case") or {}).get("private_names") or []
    brief, role = redact(brief, names), redact(role, names)
    recent = past_cases(hist, exclude=date)[-60:]
    recent_lines = "\n".join(f"- {c.get('company', '')}: {str(c.get('situation', ''))[:160]}" for c in recent) \
        or "- (none yet)"
    context = ""
    if str(cfg.get("learner_context") or "").strip():
        context += f"\n\n# About the learner\n\n{redact(str(cfg['learner_context']).strip()[:800], names)}"
    if role:
        context += (f"\n\n# Target role\n\nThe learner is interviewing for: {role[:200]}. Write the case that "
                    "company's interviewers would give, with a fictional customer.")
    if brief.strip():
        context += f"\n\n# Today's brief from the learner\n\n{brief.strip()[:500]}\n\nHonour the brief."
    fb = ""
    if feedback:
        fb = "\n\nYour previous attempt was rejected for these reasons; fix them:\n" + "\n".join(f"- {f}" for f in feedback)
    techniques = ", ".join(bank().get("techniques") or [])
    return (
        "You are writing today's case for a learner who practises explaining analytics and applied-AI use "
        f"cases on camera for {cfg.get('role', 'Forward Deployed Engineer')} interviews. Do not use any tools. "
        "Do not ask questions. Reply with the JSON object only.\n\n"
        f"# Case rubric\n\n{rubric_text()}\n\n"
        f"# Today ({date.isoformat()})\n\n"
        f"- Domain: {domain_label(domain)} (example subsector metrics: {', '.join(d.get('metrics') or [])}; "
        "pick 3-4 case-fit `metrics` for this exact business — 1 primary outcome + 2-3 guardrails — and leave out unrelated subsectors)\n"
        f"- Phase {phase} ({ph['name']}): follow-ups are {TONE_WORDS[ph['tone']]}\n"
        f"- techniques: one to three of {techniques}{context}\n\n"
        "# Past cases: do not repeat or lightly reword any of these, and never reuse a company name\n\n"
        f"{recent_lines}{fb}\n\n"
        "Return only the JSON object described in the Case output schema section."
    )


def validate_claude_case(raw: Any, hist: History, cfg: Dict[str, Any], date: dt.date) -> Tuple[Optional[Dict[str, Any]], List[str]]:
    from .questions import is_duplicate
    if not isinstance(raw, dict):
        return None, ["JSON has no 'case' object"]
    c = {k: raw.get(k) for k in CASE_FIELDS}
    if "metrics" in raw:
        c["metrics"] = [_clean(m, 80) for m in raw["metrics"]] if isinstance(raw["metrics"], list) else raw["metrics"]
    else:
        return None, ["missing metrics (provide 3-4 case-fit metrics: 1 primary outcome + 2-3 guardrails)"]
    for f in ("company", "company_profile", "situation", "data_reality", "constraint", "ask", "interruption"):
        c[f] = _clean(c.get(f), 500)
    if isinstance(c.get("listener"), dict):
        c["listener"] = {"role": _clean(c["listener"].get("role"), 80), "cares": _clean(c["listener"].get("cares"), 120)}
    if isinstance(c.get("follow_ups"), list):
        c["follow_ups"] = [[{"seat": str(x.get("seat", "")), "text": _clean(x.get("text"), 300)}
                            if isinstance(x, dict) else {"seat": "", "text": ""} for x in s]
                           if isinstance(s, list) else s for s in c["follow_ups"]]
    private = (cfg.get("case") or {}).get("private_names") or []
    problems = check_case(c, sets=2, private_names=private)
    if problems:
        return None, problems
    past = past_cases(hist, exclude=date)
    if c["company"].lower() in {str(p.get("company", "")).lower() for p in past}:
        return None, [f"company {c['company']!r} was used before; invent a new one"]
    if is_duplicate(c["situation"], [str(p.get("situation", "")) for p in past]):
        return None, ["the situation repeats a past case; change the setting, the stakes and the ask"]
    return c, []


def generate_with_claude(domain: str, role: str, phase: int, cfg: Dict[str, Any], hist: History, paths: Paths,
                         date: dt.date, brief: str = "") -> Tuple[Optional[Dict[str, Any]], List[str]]:
    from .questions import _wait_for_network, call_claude, extract_json_object
    if os.environ.get("FDE_COACH_SKIP_NETWORK_WAIT") != "1" and not _wait_for_network():
        return None, ["network unavailable"]
    feedback: List[str] = []
    for attempt in (1, 2):
        try:
            data = extract_json_object(call_claude(build_prompt(domain, role, phase, cfg, hist, date, brief, feedback),
                                                   cfg, paths))
        except Exception as exc:  # noqa: BLE001 - any failure falls back to the bank
            log.warning("case generation attempt %d failed: %s", attempt, exc)
            feedback = [f"attempt {attempt}: {exc}"]
            if isinstance(exc, (FileNotFoundError, subprocess.TimeoutExpired)):
                break
            continue
        try:
            case, feedback = validate_claude_case(data.get("case"), hist, cfg, date)
        except Exception as exc:  # noqa: BLE001 - a malformed reply is a rejected attempt, never a crash
            case, feedback = None, [f"attempt {attempt}: the reply did not follow the schema ({exc})"]
        if case:
            return case, []
        log.info("case attempt %d rejected: %s", attempt, "; ".join(feedback))
    return None, feedback


# --------------------------------------------------------------------------- the bank fallback

def _tokens(text: str) -> set:
    from .questions import _tokens as tok
    return set(tok(text))


def pick_from_bank(hist: History, domain: str, date: dt.date, brief: str = "", role: str = "",
                   exclude: Sequence[str] = ()) -> Dict[str, Any]:
    """Never-used cases of the domain first (seeded by the date), else the least recently used.
    A brief or target role picks the case that shares the most words with it. `exclude` holds
    cases replaced today (generate --replace never brings one straight back)."""
    last_used: Dict[str, str] = {}
    for key in sorted(hist.sessions):
        cid = (hist.sessions[key].get("case") or {}).get("id")
        if cid and key != date.isoformat():
            last_used[cid] = key
    want = _tokens(f"{brief} {role}")
    if want:
        scored = []
        for c in cases():
            if c["id"] in exclude:
                continue
            text = " ".join(str(c.get(f, "")) for f in ("company_profile", "situation", "ask", "domain")) \
                + " " + " ".join(c.get("techniques") or [])
            overlap = len(want & _tokens(text.replace("_", " ")))
            if overlap:
                scored.append((-overlap, last_used.get(c["id"], ""), c["id"], c))
        if scored:
            return sorted(scored, key=lambda x: x[:3])[0][3]
    allowed = [c for c in cases() if c["id"] not in exclude] or list(cases())
    pool = [c for c in allowed if c["domain"] == domain] or allowed
    fresh = [c for c in pool if c["id"] not in last_used]
    if fresh:
        return random.Random(f"{date.isoformat()}:case").choice(sorted(fresh, key=lambda c: c["id"]))
    return sorted(pool, key=lambda c: (last_used.get(c["id"], ""), c["id"]))[0]


# --------------------------------------------------------------------------- Friday: your story

def story_brief(hist: History, cfg: Dict[str, Any], date: dt.date) -> str:
    stories = [str(s).strip() for s in (cfg.get("case") or {}).get("stories") or [] if str(s).strip()]
    if not stories:
        return STORY_DEFAULT
    return stories[len(_sessions_before(hist, date, "story")) % len(stories)]


def story_follow_ups(n: int, skip: Sequence[str] = ()) -> List[Dict[str, str]]:
    """Three probing questions from the bank's story pool, rotating with the number of stories told."""
    pool = bank().get("story_follow_ups") or {}
    out = []
    for i, seat in enumerate(SEAT_KEYS):
        options = [q for q in pool.get(seat) or [] if q not in skip] or list(pool.get(seat) or [])
        out.append({"seat": seat, "text": options[(n + i) % len(options)]})
    return out


def story_ask(story_classic: Optional[int] = None) -> str:
    """Friday's ask: the story told as the answer to interview classic 6 or 7 when one frames it."""
    if not story_classic:
        return "Tell the story with the spine, for an interviewer."
    from .case_classics import classic
    # The question goes last: classic 6 ends in a period, which would otherwise end the sentence mid-way.
    return f"Tell the story with the spine, as your answer to \"{classic(story_classic)['question']}\""


def story_case(brief: str, story_classic: Optional[int] = None) -> Dict[str, Any]:
    return {
        "id": "your-story", "company": "Your story", "company_profile": "One real project of yours, anonymized.",
        "situation": brief,
        "data_reality": "Name no client and change any number that would identify one.",
        "constraint": "Include the number that proved it, and end ready for \u201cwhat would you do differently?\u201d",
        "constraint_kind": "politics",
        "listener": {"role": "Interviewer", "cares": "how you decide, what you own, and what you learned"},
        "ask": story_ask(story_classic),
        "techniques": [],
    }


def check_classic(classic: Optional[int], kind: str) -> Optional[int]:
    """A classic asked for by hand (--classic N): an opener (1, 2, 3, 4, 5, 8, 9) on any day, the Friday
    framing (6, 7) only on a story day, never 10 (it is the Friday question back)."""
    if not classic:
        return None
    from . import case_classics as cc
    n = int(classic)
    if n == cc.CLOSE_CLASSIC:
        raise RuntimeError("Classic 10 is the Friday question back (\"Do you have any questions for us?\"). "
                           "Pick an opener: 1, 2, 3, 4, 5, 8 or 9.")
    if n in cc.STORY_CLASSICS and kind != "story":
        raise RuntimeError("Classics 6 and 7 are answered by the Friday story. On other days pick an opener: "
                           "1, 2, 3, 4, 5, 8 or 9.")
    if n not in cc.OPENER_CLASSICS + cc.STORY_CLASSICS:
        raise RuntimeError(f"There is no classic {n}: pick 1 to 9.")
    return n


# --------------------------------------------------------------------------- the Practice hooks

def generate_content(hist: History, cfg: Dict[str, Any], paths: Paths, date: dt.date, brief: str = "",
                     source: Optional[str] = None, exclude: Sequence[str] = (), classic: Optional[int] = None,
                     **_: Any) -> Tuple[Dict[str, Any], List[str]]:
    from . import case_classics as cc
    kind = kind_for(cfg, date)
    notes: List[str] = []
    if kind == "redo":
        from .case_review import build_redo
        forced = check_classic(classic, "redo")
        try:
            content, redo_notes = build_redo(hist, cfg, date)
        except RuntimeError as exc:
            notes.append(f"{exc} A new case instead.")
            kind = "new"
        else:
            if forced in cc.OPENER_CLASSICS:
                content["opener"] = cc.make_opener(hist, cfg, date, int(content["phase"]), forced,
                                                   cc.target_for(cfg, content.get("brief", ""),
                                                                 content.get("target_role", "")))
            return content, redo_notes
    classic = check_classic(classic, kind)
    phase = current_phase(hist)
    domain, role = "", ""
    framing: Dict[str, Any] = {}
    if kind == "story":
        n = len(_sessions_before(hist, date, "story"))
        story_classic = classic if classic in cc.STORY_CLASSICS else cc.story_classic_for(paths, hist, date)
        the_case = story_case(story_brief(hist, cfg, date), story_classic)
        follow, spare = story_follow_ups(n), story_follow_ups(n + 1)
        label = "story"
        framing = {"story_classic": story_classic, "question_back": cc.QUESTION_BACK_INTERVIEW}
        notes.append("Friday: your story" + (" (from case.stories)" if (cfg.get("case") or {}).get("stories") else "")
                     + f", told as the answer to \"{cc.classic(story_classic)['question']}\"")
    else:
        domain, role = domain_for(hist, cfg, date)
        src = source or str((cfg.get("case") or {}).get("source", "auto"))
        found: Optional[Dict[str, Any]] = None
        if src in ("auto", "claude"):
            found, errs = generate_with_claude(domain, role, phase, cfg, hist, paths, date, brief)
            notes += errs
            if found is None:
                notes.append("Claude unavailable or rejected; using the case bank")
        if found is not None:
            found["id"] = f"claude-{date.isoformat()}"
            the_case, label = found, "claude"
        else:
            the_case = dict(pick_from_bank(hist, domain, date, brief, role, exclude=exclude))
            label = "bank"
            domain = the_case["domain"]
        follow, spare = the_case["follow_ups"][0], the_case["follow_ups"][1]
        if not (PHASES[phase]["cold"]):   # a cold case stays hidden until its slide
            notes.append(f"{domain_label(domain)}: {the_case['company']} ({the_case['id']})")
    variant, story_seconds = story_shape(hist, phase)
    ph = PHASES[phase]
    interruption = ""
    at = None
    if ph["interruption"]:
        at = interruption_at(date, story_seconds)
        interruption = str(the_case.get("interruption") or "") or \
            random.Random(f"{date.isoformat()}:line").choice(bank().get("interruptions") or ["Stop. Why should I believe that number?"])
    public = {k: v for k, v in the_case.items() if k not in ("follow_ups", "interruption")}
    content = {
        "source": label, "kind": kind, "phase": phase, "phase_name": ph["name"], "variant": variant,
        "story_seconds": story_seconds, "cold": bool(ph["cold"]) and kind != "story", "interrupt_at": at,
        "interruption": interruption,
        "domain": domain, "domain_label": domain_label(domain) if domain else "Your story", "target_role": role,
        "case": public, "case_id": the_case.get("id", ""), "follow_ups": follow, "spare_follow_ups": spare, "brief": brief.strip()[:500],
        "program_week": program_week(hist, date), "carry_fix": last_fix(hist, date), "focus": week_focus(hist, date),
    }
    content.update(framing)
    if classic in cc.OPENER_CLASSICS or (classic is None and cc.is_opener_day(cfg, date, kind)):
        content["opener"] = cc.make_opener(hist, cfg, date, phase, classic if classic in cc.OPENER_CLASSICS else None,
                                           cc.target_for(cfg, brief, role))
        notes.append("An interview classic opens the case (hidden until its slide)")
    return content, notes


def session_fields(content: Dict[str, Any]) -> Dict[str, Any]:
    return {k: v for k, v in content.items() if k != "source"}


def listener_role(session: Dict[str, Any]) -> str:
    return str(((session.get("case") or {}).get("listener") or {}).get("role") or "the listener")


def asked_by(session: Dict[str, Any], seat: str) -> str:
    """Who asks a follow-up: the listener, or in phase 3 the technical seat goes to the panel's architect."""
    if seat == "skeptic" and int(session.get("phase", 1)) == 3:
        return PANELIST
    return listener_role(session)
