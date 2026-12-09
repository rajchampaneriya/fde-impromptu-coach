"""Case Drill scoring: after the day is recorded, a local transcript, delivery metrics computed in
code, the learner's blind self-score, the coach's scores with evidence, the one fix and a top-1%
model answer, all on one scorecard page.

Flow (like the exec answer key): recording -> `start` marks the analysis pending and runs
`analyze` in the background (transcribe, metrics, coach) -> the learner scores blind
(`fde-coach case score --self ...`); the coach's scores stay hidden until then -> the scorecard
(`fde-coach case scorecard --open`). With no transcriber the coach still writes the model answers
and nothing is scored but the learner's own scores. The 15-minute tick retries what Claude or the
transcriber could not do at the time.
"""
from __future__ import annotations

import datetime as dt
import html
import logging
import os
import re
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from . import case, macos, transcribe
from . import case_classics as cc
from .case import BEATS, DEFAULT_CARRY_FIX, DIM_KEYS, DIMENSIONS, SEATS
from .config import REFERENCES_DIR
from .state import LockBusy, _read_json, _write_json, file_lock, now, today

log = logging.getLogger("fdecoach")

FILLERS = {"um", "uh", "umm", "uhm", "erm", "er", "ah", "hmm", "mm", "mhm"}
FILLER_PHRASES = (("you", "know"), ("i", "mean"), ("kind", "of"), ("sort", "of"))
HEADLINE_MARKERS = tuple(tuple(m.split()) for m in (
    "i recommend", "i'd recommend", "i would recommend", "we recommend", "my recommendation", "the recommendation",
    "recommendation is", "my headline", "the headline", "headline is", "here's what i'd do", "here's what we do",
    "my advice", "i propose", "we should", "you should", "the answer is", "bottom line", "my bet", "my call"))
MOVES = {
    "listener_outcome": {"label": "Listener outcome", "beat": "Headline", "dimension": "storytelling",
                        "criterion": "Name the outcome this listener cares about in the headline",
                        "drill": "Name the listener's own outcome in your opening headline before any background."},
    "decision_first": {"label": "Decision first", "beat": "Clarity", "dimension": "strategy",
                       "criterion": "Name the business decision before any architecture",
                       "drill": "State the business decision the listener owns before naming any model or pipeline."},
    "one_metric": {"label": "One metric", "beat": "Clarity", "dimension": "strategy",
                   "criterion": "Pick one primary success metric with one or two guardrails",
                   "drill": "Say your one primary metric and its guardrail before any architecture."},
    "unknowns": {"label": "Unknowns", "beat": "Clarity", "dimension": "strategy",
                 "criterion": "Name two or three unknowns that could change your call",
                 "drill": "Name the two or three unknowns that could change your recommendation in Clarity."},
    "sponsor_skeptic": {"label": "Sponsor and skeptic", "beat": "Alignment", "dimension": "leadership",
                        "criterion": "Name who wins, who resists, and the trade-off to put to them",
                        "drill": "Name the sponsor, the resistor, and the concrete trade-off you put to them."},
    "messy_data": {"label": "Messy data", "beat": "Reality", "dimension": "domain",
                   "criterion": "Shape the design around the messy feed, with a guardrail for it",
                   "drill": "Tie the messiest data feed directly to the operational guardrail around it."},
    "failure_modes": {"label": "Failure modes", "beat": "Reality", "dimension": "system_design",
                      "criterion": "Name the top two failure modes and their guardrails",
                      "drill": "Name the top two failure modes and the guardrail for each in Reality."},
    "eval_plan": {"label": "Evaluation plan", "beat": "Reality", "dimension": "system_design",
                  "criterion": "Say how you will know it works before it touches a real user",
                  "drill": "State the offline evaluation and shadow check before any live rollout."},
    "cost": {"label": "Cost", "beat": "Reality", "dimension": "system_design",
             "criterion": "State a cost per transaction or a running cost",
             "drill": "State a concrete cost per transaction or monthly run cost in Reality."},
    "milestone": {"label": "Decision-ready milestone", "beat": "Execution", "dimension": "product",
                  "criterion": "Scope the first decision-ready milestone inside the deadline",
                  "drill": "Scope one user, one workflow, and one metric inside the stated deadline."},
    "value_math": {"label": "Value math", "beat": "Execution", "dimension": "product",
                   "criterion": "Say baseline, target, and value against cost out loud, flagging gaps",
                   "drill": "Say baseline, target, and value against cost out loud, and flag missing denominators."},
    "open_loop": {"label": "Open-loop choice", "beat": "Open loop", "dimension": "storytelling",
                  "criterion": "End on a real choice for the listener",
                  "drill": "End the story on a real trade-off choice for the listener instead of asking for questions."},
    "answer_first": {"label": "Answer first", "beat": "Follow-ups", "dimension": "leadership",
                     "criterion": "Start every follow-up answer with the answer",
                     "drill": "Answer every follow-up in your first sentence, then stop at next step by 60 seconds."},
    "concede_hold": {"label": "Concede and hold", "beat": "Follow-ups", "dimension": "leadership",
                     "criterion": "Concede something true and hold what matters when challenged, else null",
                     "drill": "Concede the fair part of a pushback in one clause, then hold the decision line."},
    "question_back": {"label": "Question back", "beat": "Question back", "dimension": "leadership",
                      "criterion": "Ask a question that moves the decision forward",
                      "drill": "Use the question back to test a decision boundary or unblock the first milestone."},
}
MOVE_KEYS = tuple(MOVES)
HEDGES = ("i think", "i guess", "i feel like", "i suppose", "maybe", "probably", "perhaps", "hopefully",
          "a little bit", "i'm not sure")
BEAT_KEYS = tuple(k for k, _, _, _ in BEATS)
DIM_LABELS = dict(DIMENSIONS)
SEAT_LABELS = dict(SEATS)
MAX_ATTEMPTS = 6


class ScoreError(RuntimeError):
    """A refusal the CLI shows as it is (not recorded yet, already scored...)."""


# --------------------------------------------------------------------------- paths and session access

def transcript_path(paths, date: dt.date) -> Path:
    return paths.case / f"{date.isoformat()}_transcript.json"


def coach_path(paths, date: dt.date) -> Path:
    return paths.case / f"{date.isoformat()}_coach.json"


def scorecard_path(paths, date: dt.date) -> Path:
    return paths.case / f"{date.isoformat()}_Case_scorecard.html"


def _history(ctx):
    from .case_session import case_history
    return case_history(ctx)


def update_session(ctx, date: dt.date, fn: Callable[[Dict[str, Any]], None]) -> Optional[Dict[str, Any]]:
    """Read-modify-write one case session under the history lock (fresh read every time)."""
    with file_lock(ctx.paths, "history", blocking=True):
        hist = _history(ctx)
        session = hist.get(date)
        if session is None:
            return None
        fn(session)
        hist.put(session)
        hist.save()
        return session


def recorded_session(ctx, date: dt.date) -> Dict[str, Any]:
    s = _history(ctx).get(date)
    if not s:
        raise ScoreError(f"No case on {date.isoformat()}.")
    if not s.get("recorded"):
        raise ScoreError("The scorecard stays hidden until you record this case (fde-coach case session --detach).")
    return s


def self_done(s: Dict[str, Any]) -> bool:
    return bool((s.get("self") or {}).get("scores") or (s.get("self") or {}).get("skipped"))


# --------------------------------------------------------------------------- delivery metrics (code, not the model)

def norm(word: str) -> str:
    return re.sub(r"[^a-z0-9%']", "", str(word).lower().replace("\u2019", "'")).strip("'")


def _inside(words: List[Dict[str, Any]], span: Tuple[float, float]) -> List[Dict[str, Any]]:
    return [w for w in words if span[0] <= float(w["s"]) < span[1]]


def _speaking(ws: List[Dict[str, Any]]) -> float:
    return max(0.0, float(ws[-1]["e"]) - float(ws[0]["s"])) if ws else 0.0


def _fillers(ws: List[Dict[str, Any]]) -> int:
    toks = [norm(w["w"]) for w in ws]
    n = sum(1 for t in toks if t in FILLERS)
    for a, b in FILLER_PHRASES:
        n += sum(1 for i in range(len(toks) - 1) if toks[i] == a and toks[i + 1] == b)
    return n


def headline_seconds(story_words: List[Dict[str, Any]], story_start: float) -> Optional[float]:
    """Seconds from the start of the story to the first recommendation marker ("I recommend",
    "my recommendation", "we should", "bottom line"...), or None when there is none."""
    toks = [norm(w["w"]) for w in story_words]
    for i in range(len(toks)):
        for m in HEADLINE_MARKERS:
            if tuple(toks[i:i + len(m)]) == m:
                return round(max(0.0, float(story_words[i]["s"]) - story_start), 1)
    return None


def metrics(words: List[Dict[str, Any]], session: Dict[str, Any], cfg: Dict[str, Any],
            offset: Optional[float] = None) -> Dict[str, Any]:
    """Words per minute, fillers per minute, time to headline, longest pause and seconds per
    follow-up answer, measured inside the deck's speaking windows."""
    from .case_deck import windows
    w = windows(session, cfg, float(offset or 0.0))
    story_parts = [_inside(words, span) for span in w["story"]]
    story = [x for part in story_parts for x in part]
    spans: List[Tuple[str, List[Dict[str, Any]]]] = [("the story", p) for p in story_parts]
    if w["interruption"]:
        spans.append(("the interruption", _inside(words, w["interruption"])))
    follow = [_inside(words, span) for span in w["follow_ups"]]
    spans += [(f"follow-up {i}", ws) for i, ws in enumerate(follow, 1)]
    spans.append(("the question back", _inside(words, w["question_back"])))
    story_min = sum(_speaking(p) for p in story_parts) / 60.0
    all_min = sum(_speaking(ws) for _, ws in spans) / 60.0
    n_fill = sum(_fillers(ws) for _, ws in spans)
    thinking_seconds: List[Optional[float]] = []
    for question, span in zip(session.get("follow_ups") or [], w["follow_ups"]):
        answer = _inside(words, span)
        if not answer:
            thinking_seconds.append(None)
            continue
        question_words = sum(bool(norm(token)) for token in str(question.get("text") or "").split())
        first_word = min(float(word["s"]) for word in answer)
        thinking_seconds.append(round(max(0.0, first_word - span[0] - question_words / 4.0), 1))
    known_thinking = sorted(value for value in thinking_seconds if value is not None)
    if not known_thinking:
        thinking_time = None
    elif len(known_thinking) % 2:
        thinking_time = round(known_thinking[len(known_thinking) // 2], 1)
    else:
        middle = len(known_thinking) // 2
        thinking_time = round((known_thinking[middle - 1] + known_thinking[middle]) / 2.0, 1)
    pressure_spans = []
    if w["interruption"]:
        pressure_spans.append(_inside(words, w["interruption"]))
    pressure_spans.extend(follow)
    if w["question_back"]:
        pressure_spans.append(_inside(words, w["question_back"]))
    pressure_seconds = sum(_speaking(part) for part in pressure_spans)
    pressure_fillers = sum(_fillers(part) for part in pressure_spans)
    pressure_filler_delta = (round(pressure_fillers / (pressure_seconds / 60.0)
                                   - _fillers(story) / story_min, 1)
                             if pressure_seconds and story_min else None)
    case_obj = session.get("case") or {}
    card_phrases = set()
    for key in ("company_profile", "situation", "data_reality", "constraint", "ask"):
        card_tokens = [norm(token) for token in str(case_obj.get(key) or "").split()]
        card_tokens = [token for token in card_tokens if token]
        card_phrases.update(" ".join(card_tokens[i:i + 4]) for i in range(len(card_tokens) - 3))
    story_tokens = [norm(word["w"]) for word in story if norm(word["w"])]
    story_phrases = {" ".join(story_tokens[i:i + 4]) for i in range(len(story_tokens) - 3)}
    card_readback = (None if case.is_story(session) or not card_phrases else
                     round(100.0 * len(card_phrases & story_phrases) / len(card_phrases), 1))

    hedge_phrases = [tuple(norm(token) for token in phrase.split()) for phrase in HEDGES]

    def has_hedge(opening: List[Dict[str, Any]]) -> bool:
        tokens = [norm(word["w"]) for word in opening if norm(word["w"])]
        return any(tuple(tokens[i:i + len(phrase)]) == phrase
                   for phrase in hedge_phrases for i in range(len(tokens) - len(phrase) + 1))

    story_start = w["story"][0][0]
    hedged_openings = int(has_hedge(_inside(words, (story_start, story_start + 30.0))))
    for answer in follow:
        opening = sorted(answer, key=lambda word: float(word["s"]))[:10]
        hedged_openings += int(has_hedge(opening))
    # The opener (an interview classic before the story) is measured on its own: it never enters the
    # story, filler or pressure numbers, so their trends stay comparable with sessions that had none.
    opener_words = sorted(_inside(words, w["opener"]), key=lambda word: float(word["s"])) if w["opener"] else []
    opener_text = str((session.get("opener") or {}).get("text") or "")
    pause, where = 0.0, ""
    for label, ws in spans:
        for a, b in zip(ws, ws[1:]):
            gap = float(b["s"]) - float(a["e"])
            if gap > pause:
                pause, where = gap, label
    ran_over = [bool(ws) and float(ws[-1]["e"]) >= span[1] - 1.0 for ws, span in zip(follow, w["follow_ups"])]
    override = session.get("headline_at")
    return {
        "words_per_minute": round(len(story) / story_min) if story_min else None,
        "fillers_per_minute": round(n_fill / all_min, 1) if all_min else None,
        "fillers": n_fill,
        "time_to_headline": float(override) if override is not None else headline_seconds(story, w["story"][0][0]),
        "headline_by_hand": override is not None,
        "longest_pause": round(pause, 1),
        "longest_pause_in": where,
        "follow_up_seconds": [round(_speaking(ws)) for ws in follow],
        "follow_up_ran_over": ran_over,
        "thinking_seconds": thinking_seconds,
        "thinking_time": thinking_time,
        "freezes": sum(value is not None and value > 5.0 for value in thinking_seconds),
        "pressure_filler_delta": pressure_filler_delta,
        "card_readback": card_readback,
        "hedged_openings": hedged_openings,
        "opener_first_claim": (cc.first_claim_seconds(opener_words, w["opener"][0], opener_text)
                               if opener_words else None),
        "opener_hedged": has_hedge(opener_words[:10]) if opener_words else None,
        "opener_seconds": round(_speaking(opener_words)) if opener_words else None,
        "opener_ran_over": (float(opener_words[-1]["e"]) >= w["opener"][1] - 1.0) if opener_words else None,
        "self_readback": None,          # set by the analysis, which can read the last answer to the same classic
        "story_words": len(story),
        "approximate": offset is None or bool(session.get("ended_early")),
    }


METRIC_ROWS = (("words_per_minute", "Words per minute", "{:.0f}"), ("fillers_per_minute", "Fillers per minute", "{:.1f}"),
               ("time_to_headline", "Time to headline (s)", "{:.0f}"), ("longest_pause", "Longest pause (s)", "{:.1f}"),
               ("thinking_time", "Thinking time (s)", "{:.1f}"),
               ("pressure_filler_delta", "Pressure filler delta/min", "{:+.1f}"),
               ("card_readback", "Card read-back", "{:.1f}%"),
               ("hedged_openings", "Hedged openings", "{:.0f}/4"),
               ("opener_first_claim", "Opener: time to first claim (s)", "{:.0f}"),
               ("self_readback", "Opener: self read-back", "{:.0f}%"))


def opener_window_words(session: Dict[str, Any], transcript: Optional[Dict[str, Any]],
                        cfg: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The words said on the opener slide of a recorded session (empty when it had no opener)."""
    from .case_deck import windows
    if not transcript or not (session.get("opener") or {}).get("classic"):
        return []
    span = windows(session, cfg, float(session.get("chapter_offset") or 0.0))["opener"]
    return sorted(_inside(transcript["words"], span), key=lambda word: float(word["s"])) if span else []


def readback_against_last(ctx, session: Dict[str, Any], words: List[Dict[str, Any]]) -> Optional[float]:
    """Self read-back: this opener against the last recorded answer to the same classic."""
    op = session.get("opener") or {}
    if not words or not op.get("classic"):
        return None
    hist = _history(ctx)
    for key in sorted(hist.sessions, reverse=True):
        prev = hist.sessions[key]
        if key >= session["date"] or not prev.get("recorded"):
            continue
        if (prev.get("opener") or {}).get("classic") != op["classic"]:
            continue
        before = opener_window_words(prev, transcribe.load(transcript_path(ctx.paths, dt.date.fromisoformat(key))),
                                     ctx.cfg)
        if before:
            return cc.self_readback(before, words)
    return None


# --------------------------------------------------------------------------- the blind self-score

def parse_scores(text: str) -> Dict[str, int]:
    parts = [p.strip() for p in str(text).split(",") if p.strip()]
    if len(parts) != len(DIM_KEYS) or not all(p.isdigit() and 1 <= int(p) <= 5 for p in parts):
        raise ValueError("six scores from 1 to 5 in rubric order: "
                         + ", ".join(label for _, label in DIMENSIONS) + " (for example 3,4,2,3,3,4)")
    return dict(zip(DIM_KEYS, (int(p) for p in parts)))


def parse_mmss(value: str) -> int:
    m = re.match(r"^(\d{1,2}):([0-5]\d)$", str(value).strip())
    if not m:
        raise ValueError(f"{value!r} must look like M:SS, for example 0:18")
    return int(m.group(1)) * 60 + int(m.group(2))


def save_self(ctx, date: dt.date, scores: Optional[Dict[str, int]] = None, skip: bool = False,
              fix: Optional[str] = None, headline_at: Optional[int] = None,
              opener: Optional[int] = None) -> Dict[str, Any]:
    """Blind first: the learner's six scores can be saved once, before they see the coach's. The opener
    score (one number, 1 to 5) is blind too: before, or together with, the six scores."""
    s = recorded_session(ctx, date)
    if scores and self_done(s):
        raise ScoreError(f"Your blind scores for {date.isoformat()} are already saved; they can't change once the "
                         "coach's are shown. Update the fix with --fix.")
    if opener is not None:
        if not isinstance(opener, int) or not 1 <= opener <= 5:
            raise ScoreError("The opener score is one number from 1 to 5.")
        if not (s.get("opener") or {}).get("classic"):
            raise ScoreError(f"The case on {date.isoformat()} had no opener to score.")
        if (s.get("opener_self") or {}).get("score"):
            raise ScoreError(f"Your blind opener score for {date.isoformat()} is already saved; it can't change.")
        if self_done(s):
            raise ScoreError("The coach's opener score is already visible, so a score now would not be blind. Next "
                             "time give it with the six: fde-coach case score --self 3,4,2,3,3,4 --opener 3")

    def change(x: Dict[str, Any]) -> None:
        stamp = now().isoformat(timespec="seconds")
        if opener is not None:
            x["opener_self"] = {"score": int(opener), "at": stamp}
        if scores:
            x["self"] = {"scores": scores, "at": stamp}
        elif skip and not self_done(x):
            x["self"] = {"skipped": True, "at": stamp}
        if fix is not None:
            x["fix"] = re.sub(r"\s+", " ", fix).strip()[:200]
        if headline_at is not None:
            x["headline_at"] = int(headline_at)
            a = x.setdefault("analysis", {})
            if a.get("metrics"):
                a["metrics"]["time_to_headline"] = float(headline_at)
                a["metrics"]["headline_by_hand"] = True

    return update_session(ctx, date, change) or s


# --------------------------------------------------------------------------- the coach (headless Claude)

redact = case.redact


def _has_prior_fix(session: Dict[str, Any]) -> bool:
    carry_fix = str(session.get("carry_fix") or "").strip()
    return bool(carry_fix and carry_fix != DEFAULT_CARRY_FIX)


def _quote_ok(quote: str, transcript_norm: List[str]) -> bool:
    q = [norm(w) for w in quote.split() if norm(w)]
    if len(q) < 3:
        return False
    joined = " ".join(transcript_norm)
    if " ".join(q) in joined:
        return True
    n = len(q)
    for i in range(0, max(1, len(transcript_norm) - n + 1)):
        if SequenceMatcher(None, q, transcript_norm[i:i + n]).ratio() >= 0.85:
            return True
    return False


def _words(text: Any) -> int:
    return len(str(text or "").split())


def _clean(text: Any, limit: int = 600) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip().replace("<", "").replace(">", "")[:limit]


def build_coach_prompt(session: Dict[str, Any], transcript: Optional[Dict[str, Any]], mets: Optional[Dict[str, Any]],
                       cfg: Dict[str, Any], anchors: Sequence[str] = (), feedback: Sequence[str] = (),
                       evidence: Optional[Dict[str, Any]] = None) -> str:
    from .case_deck import windows
    rubric = (REFERENCES_DIR / "case_rubric.md").read_text(encoding="utf-8")
    names = (cfg.get("case") or {}).get("private_names") or []
    c = session.get("case") or {}
    lst = c.get("listener") or {}
    story = case.is_story(session)
    offset = float(session.get("chapter_offset") or 0.0)
    w = windows(session, cfg, offset)
    mm = transcribe.mmss
    op = session.get("opener") or {}
    lines = [f"- Kind: {'Friday story (a real project, anonymized)' if story else 'new case'}; phase "
             f"{session.get('phase')} {session.get('phase_name', '')}; story {mm(int(session.get('story_seconds', 0)))}",
             f"- Domain: {session.get('domain_label', '')}"]
    if op.get("classic") and w.get("opener"):
        card = cc.classic(int(op["classic"]))
        rec = op.get("receiver") or {}
        role = f"; the role: {redact(str(op['target']), names)}" if op.get("target") else ""
        lines.append(f"- Opener at {mm(w['opener'][0])}, before the case: interview classic {op['classic']}, "
                     f"“{card['question']}”, asked as “{op.get('text')}” by the {rec.get('role')} "
                     f"(cares about {rec.get('cares')}){role}. Write the `opener` block.")
        lines.append(f"- Opener shape: {card['shape']} The trap: {card['trap']}")
    if story:
        lines.append("- The brief stays on the learner's Mac: work from the transcript alone.")
    else:
        c_mets = case.case_metrics(c, str(session.get("domain") or ""))
        lines += [f"- Company (fictional): {c.get('company')}: {c.get('company_profile')}",
                  f"- Situation: {c.get('situation')}", f"- Data reality: {c.get('data_reality')}",
                  f"- Constraint ({c.get('constraint_kind')}): {c.get('constraint')}", f"- Ask: {c.get('ask')}"]
        if c_mets:
            lines.append(f"- Case-fit metrics (primary first, then guardrails): {', '.join(c_mets)}")
    lines.append(f"- Listener: {lst.get('role')}. Their goal: {lst.get('cares')}")
    lines.append(f"- The story starts at {mm(w['story'][0][0])}")
    if w["interruption"]:
        lines.append(f"- Interruption at {mm(w['interruption'][0])}: \u201c{session.get('interruption')}\u201d "
                     "(write `interruption_answer`)")
    for i, (q, span) in enumerate(zip(session.get("follow_ups") or [], w["follow_ups"]), 1):
        lines.append(f"- Follow-up {i} ({SEAT_LABELS.get(q.get('seat'), '')}) at {mm(span[0])}: \u201c{q.get('text')}\u201d")
    lines.append(f"- Question back at {mm(w['question_back'][0])}")
    if session.get("question_back"):
        lines.append(f"- The question back is the interviewer's close, “{session['question_back']}”: the learner "
                     "asks them one question. Also write "
                     + ("`question_back_kind` and `questions_for_us`." if transcript else "`questions_for_us`."))
    if story:
        if session.get("story_classic"):
            lines.append(f"- The story is told as the answer to interview classic {session['story_classic']}: "
                         f"“{cc.classic(int(session['story_classic']))['question']}”.")
        lines.append("- A Friday story: also write `best_for` and `probes`.")
    blocks = ""
    if op.get("classic") in cc.SELF_CLASSICS and transcript:
        blocks += ("\n\n# Self-evidence (from the learner's own growth data)\n\n"
                   + "\n".join(f"- {line}" for line in cc.self_evidence_lines(evidence))
                   + ("\n\nUse it to check `calibrated_self` and to write `self_check`." if _self_ready(evidence)
                      else ""))
    positioning = str((cfg.get("case") or {}).get("positioning") or "").strip()
    if op.get("classic") in cc.POSITIONING_CLASSICS and positioning and transcript:
        blocks += (f"\n\n# The learner's positioning line\n\n{_clean(redact(positioning, names), 300)}\n\n"
                   "Say in `opener.positioning` whether the opener agrees with it.")
    met = ""
    if mets:
        met = ("\n\n# Delivery metrics (computed from the transcript; context only, do not score them)\n\n"
               + "\n".join(f"- {label}: {mets.get(k)}" for k, label, _ in METRIC_ROWS)
               + f"\n- Seconds per follow-up answer: {mets.get('follow_up_seconds')}")
    if transcript:
        body = redact("\n".join(transcribe.timed_lines(transcript["words"])), names)
        tx = f"# Transcript (timestamps from the start of the video)\n\n{body}"
    else:
        tx = ("# Transcript\n\nNone: no transcriber on this Mac. Follow the No transcript section: model answers "
              "only, no scores, no fix.")
    anchor = ""
    if anchors:
        anchor = ("\n\n# Calibration anchors\n\nHuman reviewers scored these videos lower than you did. Score "
                  "as strictly as they did:\n" + "\n".join(f"- {a}" for a in anchors))
    ctx_line = ""
    if str(cfg.get("learner_context") or "").strip():
        ctx_line = f"\n\n# About the learner\n\n{redact(str(cfg['learner_context']).strip()[:800], names)}"
    prior_fix = ""
    if transcript and _has_prior_fix(session):
        carry_fix = _clean(redact(str(session.get("carry_fix") or ""), names), 240)
        prior_fix = f"\n\n# Prior fix to check\n\n{carry_fix}"
    fb = ""
    if feedback:
        fb = "\n\nYour previous attempt was rejected for these reasons; fix them:\n" + "\n".join(f"- {f}" for f in feedback)
    return (
        "You are the coach scoring a recorded Case Drill session for a learner preparing for "
        f"{cfg.get('role', 'Forward Deployed Engineer')} interviews. Do not use any tools. Do not ask questions. "
        "Reply with the JSON object only.\n\n"
        f"# Coach rubric\n\n{rubric}{anchor}{ctx_line}\n\n# The case\n\n" + "\n".join(lines) + blocks + met + "\n\n"
        + tx + fb + prior_fix + "\n\nReturn only the JSON object described in the Output schema section."
    )


def _at_ok(at: str, duration: float) -> bool:
    return bool(re.match(r"^\d{1,2}:[0-5]\d$", at)) and parse_mmss(at) <= duration + 5


def _evidence(item: Dict[str, Any], tnorm: List[str], duration: float) -> Tuple[str, str]:
    """A quote and timestamp kept only when the quote is in the transcript, else both blank."""
    quote, at = _clean(item.get("quote"), 400), str(item.get("at", ""))
    if quote and 3 <= _words(quote) <= 40 and _quote_ok(quote, tnorm) and _at_ok(at, duration):
        return quote, at
    return "", ""


def _self_ready(evidence: Optional[Dict[str, Any]]) -> bool:
    """Enough blind-scored sessions to check a strengths, weaknesses or pressure answer against."""
    return bool((evidence or {}).get("ready"))


def validate_opener(raw: Any, opener: Dict[str, Any], transcript: Optional[Dict[str, Any]],
                    evidence: Optional[Dict[str, Any]] = None) -> Tuple[Optional[Dict[str, Any]], List[str]]:
    """The opener block: with a transcript a score with evidence, the moves, the trap check and the model
    answer (headline, proof, bridge); without one the model answer only. A move or trap whose quote is not
    in the transcript is kept as missing (never a retry); positioning and self_check are optional. On
    classics 2 and 9 without ready self-evidence, calibrated_self is null and self_check is dropped,
    whatever the reply says: the learner never reads a mirror held up to data that does not exist."""
    if not isinstance(raw, dict):
        return None, ["opener must be an object with score, quote, at, feedback, moves, trap and model_answer"]
    errors: List[str] = []
    good: Dict[str, Any] = {}
    parts = ("headline", "proof", "bridge")
    ma = raw.get("model_answer")
    if isinstance(ma, dict) and all(3 <= _words(ma.get(k)) <= 30 for k in parts) and \
            sum(_words(ma.get(k)) for k in parts) <= 60:
        good["model_answer"] = {k: _clean(ma[k], 300) for k in parts}
    else:
        errors.append("opener.model_answer needs headline, proof and bridge: 3-30 words each, at most 60 in total")
    if not transcript:
        return (good if "model_answer" in good else None), errors
    tnorm = [norm(w["w"]) for w in transcript["words"] if norm(w["w"])]
    dur = float(transcript.get("duration") or transcript["words"][-1]["e"])
    score, quote, at, fbk = raw.get("score"), _clean(raw.get("quote"), 400), str(raw.get("at", "")), \
        _clean(raw.get("feedback"), 300)
    if not isinstance(score, int) or isinstance(score, bool) or not 1 <= score <= 5:
        errors.append("opener.score must be an integer from 1 to 5")
    elif not 3 <= _words(quote) <= 40 or not _quote_ok(quote, tnorm):
        errors.append("opener.quote must be 3-40 words copied exactly from the transcript")
    elif not _at_ok(at, dur):
        errors.append("opener.at must be the m:ss of the quoted line")
    elif not 4 <= _words(fbk) <= 40:
        errors.append("opener.feedback must be one sentence of at most 35 words")
    else:
        good.update(score=score, quote=quote, at=at, feedback=fbk)
    keys = cc.opener_move_keys(int(opener["classic"]))
    raw_moves = raw.get("moves") if isinstance(raw.get("moves"), dict) else {}
    moves: Dict[str, Any] = {}
    self_ready = _self_ready(evidence)
    for key in keys:
        if key == cc.SELF_MOVE and not self_ready:
            moves[key] = {"hit": None, "quote": "", "at": ""}
            continue
        item = raw_moves.get(key)
        hit = item.get("hit") if isinstance(item, dict) else "missing"
        if not (hit is True or hit is False or hit is None):
            continue
        if hit is True:
            q, a = _evidence(item, tnorm, dur)
            moves[key] = {"hit": True, "quote": q, "at": a} if q else {"hit": None, "quote": "", "at": ""}
        else:
            moves[key] = {"hit": hit, "quote": "", "at": ""}
    if len(moves) == len(keys):
        good["moves"] = moves
    else:
        asked = [k for k in keys if self_ready or k != cc.SELF_MOVE]
        errors.append("opener.moves must report " + ", ".join(asked) + " (hit true, false or null)")
    trap = raw.get("trap")
    avoided = trap.get("avoided") if isinstance(trap, dict) else "missing"
    if avoided is True or avoided is False or avoided is None:
        q, a = _evidence(trap, tnorm, dur)
        good["trap"] = {"avoided": avoided, "quote": q, "at": a}
    else:
        errors.append("opener.trap must say avoided true, false or null")
    pos = raw.get("positioning")
    if int(opener["classic"]) in cc.POSITIONING_CLASSICS and isinstance(pos, dict) and \
            (pos.get("agrees") is True or pos.get("agrees") is False or pos.get("agrees") is None):
        note = _clean(pos.get("note"), 240)
        good["positioning"] = {"agrees": pos.get("agrees"), "note": note if _words(note) <= 30 else ""}
    check = raw.get("self_check")
    if int(opener["classic"]) in cc.SELF_CLASSICS and self_ready and isinstance(check, dict) and \
            (check.get("match") is True or check.get("match") is False):
        named, data = _clean(check.get("named"), 160).rstrip(". "), _clean(check.get("data"), 200).rstrip(". ")
        if 1 <= _words(named) <= 20 and 1 <= _words(data) <= 25:
            good["self_check"] = {"named": named, "data": data, "match": check["match"]}
    complete = all(k in good for k in ("score", "moves", "trap", "model_answer"))
    return (good if complete else None), errors


def validate_coach(raw: Any, session: Dict[str, Any], transcript: Optional[Dict[str, Any]],
                   evidence: Optional[Dict[str, Any]] = None) -> Tuple[Dict[str, Any], List[str]]:
    """The sections that pass the rubric, plus the reasons the others were rejected."""
    ok: Dict[str, Any] = {}
    errors: List[str] = []
    if not isinstance(raw, dict):
        return ok, ["the reply is not a JSON object"]
    if transcript:
        tnorm = [norm(w["w"]) for w in transcript["words"] if norm(w["w"])]
        dur = float(transcript.get("duration") or transcript["words"][-1]["e"])
        scores = raw.get("scores")
        good: Dict[str, Any] = {}
        if not isinstance(scores, dict):
            errors.append("scores must be an object with all six dimensions")
        else:
            for k in DIM_KEYS:
                item = scores.get(k)
                if not isinstance(item, dict):
                    errors.append(f"{k}: must be an object with score, quote, at and feedback")
                    continue
                sc, quote, at, fbk = item.get("score"), _clean(item.get("quote"), 400), str(item.get("at", "")), \
                    _clean(item.get("feedback"), 300)
                if not isinstance(sc, int) or not 1 <= sc <= 5:
                    errors.append(f"{k}: score must be an integer from 1 to 5")
                elif not 3 <= _words(quote) <= 40 or not _quote_ok(quote, tnorm):
                    errors.append(f"{k}: the quote must be 3-40 words copied exactly from the transcript")
                elif not re.match(r"^\d{1,2}:[0-5]\d$", at) or parse_mmss(at) > dur + 5:
                    errors.append(f"{k}: `at` must be the m:ss of the quoted line")
                elif not 4 <= _words(fbk) <= 40:
                    errors.append(f"{k}: feedback must be one sentence of at most 35 words")
                else:
                    good[k] = {"score": sc, "quote": quote, "at": at, "feedback": fbk}
            if len(good) == len(DIM_KEYS):
                ok["scores"] = good
        fix = _clean(raw.get("fix"), 240)
        if 4 <= _words(fix) <= 25:
            ok["fix"] = fix
        else:
            errors.append("fix must be one instruction of 4-25 words")
        dimension = raw.get("fix_dimension")
        if dimension in DIM_KEYS:
            ok["fix_dimension"] = dimension
        else:
            errors.append("fix_dimension must name one of the six rubric dimensions")
        raw_moves = raw.get("moves")
        if not isinstance(raw_moves, dict):
            errors.append("moves must contain all 15 observable move keys")
        else:
            moves: Dict[str, Any] = {}
            for key in MOVE_KEYS:
                item = raw_moves.get(key)
                if not isinstance(item, dict):
                    errors.append(f"moves.{key} must have hit, quote and at")
                    continue
                hit = item.get("hit")
                if not (hit is True or hit is False or hit is None):
                    errors.append(f"moves.{key} must have hit, quote and at")
                    continue
                quote = _clean(item.get("quote"), 400)
                at = str(item.get("at", ""))
                if hit is True:
                    valid_quote = (3 <= _words(quote) <= 40 and _quote_ok(quote, tnorm)
                                   and bool(re.match(r"^\d{1,2}:[0-5]\d$", at))
                                   and parse_mmss(at) <= dur + 5)
                    moves[key] = ({"hit": True, "quote": quote, "at": at} if valid_quote else
                                  {"hit": None, "quote": "", "at": ""})
                else:
                    moves[key] = {"hit": hit, "quote": quote, "at": at}
            if len(moves) == len(MOVE_KEYS):
                ok["moves"] = moves
            elif not any(error.startswith("moves.") for error in errors):
                errors.append("moves must contain all 15 observable move keys")
        if _has_prior_fix(session):
            item = raw.get("fix_check")
            if not isinstance(item, dict) or item.get("applied") not in ("yes", "partly", "no"):
                errors.append("fix_check must report yes, partly or no")
            elif item.get("applied") in ("yes", "partly"):
                quote = _clean(item.get("quote"), 400)
                at = str(item.get("at", ""))
                valid_quote = (3 <= _words(quote) <= 40 and _quote_ok(quote, tnorm)
                               and bool(re.match(r"^\d{1,2}:[0-5]\d$", at))
                               and parse_mmss(at) <= dur + 5)
                ok["fix_check"] = ({"applied": item["applied"], "quote": quote, "at": at}
                                   if valid_quote else None)
            else:
                ok["fix_check"] = {"applied": "no", "quote": "", "at": ""}
    ma = raw.get("model_answer")
    if isinstance(ma, dict) and all(5 <= _words(ma.get(k)) <= 60 for k in BEAT_KEYS):
        ok["model_answer"] = {k: _clean(ma[k], 500) for k in BEAT_KEYS}
    else:
        errors.append("model_answer needs all seven beats (" + ", ".join(BEAT_KEYS) + "), 5-60 words each")
    fua = raw.get("follow_up_answers")
    n = len(session.get("follow_ups") or [])
    if isinstance(fua, list) and len(fua) == n and all(4 <= _words(a) <= 50 for a in fua):
        ok["follow_up_answers"] = [_clean(a, 400) for a in fua]
    else:
        errors.append(f"follow_up_answers must be {n} answers of at most 45 words, in order")
    if session.get("interrupt_at"):
        ia = _clean(raw.get("interruption_answer"), 400)
        if 4 <= _words(ia) <= 50:
            ok["interruption_answer"] = ia
        else:
            errors.append("interruption_answer must answer the interruption in at most 45 words")
    if case.is_story(session):
        bf = _clean(raw.get("best_for"), 200)
        if 3 <= _words(bf) <= 20:
            ok["best_for"] = bf
        else:
            errors.append("best_for must be 3-20 words")
        probes = raw.get("probes")
        if isinstance(probes, list) and probes and all(type(p) is int and p in cc.COVERAGE_CLASSICS for p in probes):
            ok["probes"] = sorted(set(probes))
        else:
            errors.append("probes must list the interview classics this story can answer, from 1, 2, 5, 6, 7 and 9")
    op = session.get("opener") or {}
    if op.get("classic"):
        good_opener, opener_errors = validate_opener(raw.get("opener"), op, transcript, evidence)
        if good_opener:
            ok["opener"] = good_opener
        errors += opener_errors
    if session.get("question_back"):
        asks = raw.get("questions_for_us")
        keys = ("their_problem", "how_they_decide", "open_objection")
        if isinstance(asks, dict) and all(4 <= _words(asks.get(k)) <= 30 and str(asks.get(k)).strip().endswith("?")
                                          for k in keys):
            ok["questions_for_us"] = {k: _clean(asks[k], 240) for k in keys}
        else:
            errors.append("questions_for_us needs their_problem, how_they_decide and open_objection: one question each, "
                          "at most 30 words")
        if transcript:
            if raw.get("question_back_kind") in cc.QUESTION_BACK_KINDS:
                ok["question_back_kind"] = raw["question_back_kind"]
            else:
                errors.append("question_back_kind must be their_problem, how_they_decide, open_objection or none")
    return ok, errors


def required_sections(session: Dict[str, Any], transcript: Optional[Dict[str, Any]]) -> List[str]:
    req = ["model_answer", "follow_up_answers"]
    if transcript:
        req = ["scores", "fix", "fix_dimension", "moves"] + req
        if _has_prior_fix(session):
            req.append("fix_check")
    if session.get("interrupt_at"):
        req.append("interruption_answer")
    if case.is_story(session):
        req += ["best_for", "probes"]
    if (session.get("opener") or {}).get("classic"):
        req.append("opener")
    if session.get("question_back"):
        req.append("questions_for_us")
        if transcript:
            req.append("question_back_kind")
    return req


def self_evidence_for(ctx, session: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """The learner's own growth data, for an opener that asks about strengths and weaknesses or pressure
    (classics 2 and 9): blind-cleared sessions before this one, labels and numbers only."""
    if (session.get("opener") or {}).get("classic") not in cc.SELF_CLASSICS:
        return None
    try:
        from .case_growth import growth_report
        day = dt.date.fromisoformat(session["date"])
        return growth_report(ctx, day - dt.timedelta(days=1))["self_evidence"]
    except Exception as exc:  # noqa: BLE001 - the opener is still scored, without calibrated_self
        log.warning("self-evidence for the opener failed: %s", exc)
        return None


def run_coach(ctx, session: Dict[str, Any], transcript: Optional[Dict[str, Any]], mets: Optional[Dict[str, Any]],
              have: Dict[str, Any], evidence: Optional[Dict[str, Any]] = None) -> Tuple[Dict[str, Any], List[str]]:
    """Up to two Claude calls; the second names what was rejected. Sections already accepted are kept."""
    from .questions import _wait_for_network, call_claude, extract_json_object
    got = dict(have)
    errors: List[str] = []
    if os.environ.get("FDE_COACH_SKIP_NETWORK_WAIT") != "1" and not _wait_for_network(timeout=60):
        return got, ["network unavailable"]
    try:
        from .case_review import calibration_anchors
        anchors = calibration_anchors(ctx)
    except ImportError:
        anchors = []
    for attempt in (1, 2):
        missing = [k for k in required_sections(session, transcript) if k not in got]
        if not missing:
            break
        try:
            raw = extract_json_object(call_claude(build_coach_prompt(session, transcript, mets, ctx.cfg, anchors, errors,
                                                                     evidence), ctx.cfg, ctx.paths))
        except Exception as exc:  # noqa: BLE001 - offline, usage limit, garbage: retried by the tick
            log.warning("case coach attempt %d failed: %s", attempt, exc)
            errors = [f"attempt {attempt}: {exc}"]
            if isinstance(exc, FileNotFoundError) or "TimeoutExpired" in type(exc).__name__:
                break
            continue
        try:
            accepted, errors = validate_coach(raw, session, transcript, evidence)
        except Exception as exc:  # noqa: BLE001 - a malformed reply is a rejected attempt, never a crash
            accepted, errors = {}, [f"attempt {attempt}: the reply did not follow the schema ({exc})"]
        got.update({k: v for k, v in accepted.items() if k in missing})
        if errors:
            log.info("case coach attempt %d rejected: %s", attempt, "; ".join(errors))
    return got, errors


# --------------------------------------------------------------------------- the analysis flow

def start(ctx, date: dt.date) -> None:
    """Right after a case is marked recorded: transcribe and score it in the background. Every
    recording starts fresh (a --force re-record is scored on its own, blind again)."""
    for stale in (transcript_path(ctx.paths, date), coach_path(ctx.paths, date)):
        if stale.exists():
            stale.unlink()

    def fresh(s: Dict[str, Any]) -> None:
        for key in ("self", "opener_self", "coach", "fix", "headline_at", "human_scores"):
            s.pop(key, None)
        s["analysis"] = {"status": "pending", "requested_at": now().isoformat(timespec="seconds")}

    update_session(ctx, date, fresh)
    if macos.dry_run():
        analyze(ctx, date)
    else:
        from .app import spawn_detached
        spawn_detached(["case", "analyze", "--date", date.isoformat()])


def analyze(ctx, date: dt.date, force: bool = False) -> Dict[str, Any]:
    try:
        with file_lock(ctx.paths, "case-analysis"):
            try:
                return _analyze_locked(ctx, date, force)
            except Exception as exc:  # noqa: BLE001 - never leave it "running": the tick retries, bounded
                log.exception("case analysis failed for %s", date)
                update_session(ctx, date, lambda x: x.setdefault("analysis", {}).update(
                    status="retry", last_error=str(exc)[:300],
                    attempts=int((x.get("analysis") or {}).get("attempts", 0)) + 1))
                return {"status": "error", "error": str(exc)}
    except LockBusy:
        return {"status": "busy"}


def _analyze_locked(ctx, date: dt.date, force: bool) -> Dict[str, Any]:
    s = _history(ctx).get(date)
    if not s or not s.get("recorded"):
        return {"status": "not-recorded"}
    update_session(ctx, date, lambda x: x.setdefault("analysis", {}).update(status="running"))
    tpath = transcript_path(ctx.paths, date)
    transcript = None if force else transcribe.load(tpath)
    note = ""
    tstate = "ready" if transcript else "missing"
    if transcript is None and s.get("video_path") and Path(s["video_path"]).exists():
        try:
            transcript = transcribe.transcribe(Path(s["video_path"]), ctx.cfg)
            transcribe.save(tpath, transcript)
            tstate = "ready"
        except transcribe.TranscriberMissing as exc:
            tstate, note = "no-transcriber", str(exc)
        except Exception as exc:  # noqa: BLE001 - the scorecard still opens with self-scores only
            log.warning("case transcription failed for %s: %s", date, exc)
            tstate, note = "failed", str(exc)[:300]
    elif transcript is None:
        tstate, note = "no-video", "no recording file to transcribe"
    mets = metrics(transcript["words"], s, ctx.cfg, s.get("chapter_offset")) if transcript else None
    if mets is not None and (s.get("opener") or {}).get("classic"):
        mets["self_readback"] = readback_against_last(ctx, s, opener_window_words(s, transcript, ctx.cfg))
    cpath = coach_path(ctx.paths, date)
    store = {} if force else _read_json(cpath, {})
    have = {k: v for k, v in store.items() if k in ("scores", "fix", "fix_dimension", "moves", "fix_check",
                                                     "model_answer", "follow_up_answers", "interruption_answer",
                                                     "best_for", "probes", "opener", "questions_for_us",
                                                     "question_back_kind")}
    if transcript is None:
        have.pop("scores", None)
        have.pop("fix", None)
        have.pop("fix_dimension", None)
        have.pop("moves", None)
        have.pop("fix_check", None)
        have.pop("question_back_kind", None)
        if isinstance(have.get("opener"), dict) and "score" in have["opener"]:
            have["opener"] = {"model_answer": have["opener"].get("model_answer")}
    evidence = self_evidence_for(ctx, s) if transcript else None
    got, errors = run_coach(ctx, s, transcript, mets, have, evidence)
    missing = [k for k in required_sections(s, transcript) if k not in got]
    cstate = "ready" if not missing else ("partial" if got else "pending")
    if not transcript and not missing:
        cstate = "model-only"
    extra = {"self_evidence": evidence} if evidence is not None else {}
    _write_json(cpath, dict(got, date=date.isoformat(), updated_at=now().isoformat(timespec="seconds"),
                            transcript=bool(transcript), **extra))
    after: Dict[str, Any] = {}

    def mark(x: Dict[str, Any]) -> None:
        a = x.setdefault("analysis", {})
        retry = cstate not in ("ready", "model-only") or tstate == "failed"   # a failed transcript is retried
        a.update(status="retry" if retry else "done", transcript=tstate,
                 engine=(transcript or {}).get("engine", ""), metrics=mets, coach=cstate, missing=missing,
                 attempts=int(a.get("attempts", 0)) + (1 if retry else 0),
                 updated_at=now().isoformat(timespec="seconds"))
        if note:
            a["transcript_note"] = note
        else:
            a.pop("transcript_note", None)
        if errors and missing:
            a["last_error"] = "; ".join(errors)[:300]
        else:
            a.pop("last_error", None)
        if got.get("scores"):
            coach_summary = {"scores": {k: v["score"] for k, v in got["scores"].items()},
                             "fix": got.get("fix", "")}
            if got.get("fix_dimension"):
                coach_summary["fix_dimension"] = got["fix_dimension"]
            if "fix_check" in got:
                check = got.get("fix_check")
                coach_summary["fix_check"] = ({"applied": check.get("applied"), "at": check.get("at")}
                                              if isinstance(check, dict) else None)
            if isinstance(got.get("moves"), dict):
                coach_summary["moves"] = {key: (got["moves"].get(key) or {}).get("hit") for key in MOVE_KEYS}
            opener = got.get("opener") if isinstance(got.get("opener"), dict) else {}
            if opener.get("score") is not None:
                # Kept apart from the six dimensions: no trend, gate or quadrant reads it as a case score.
                coach_summary["opener"] = {
                    "classic": (x.get("opener") or {}).get("classic"), "score": opener["score"],
                    "moves": {k: (v or {}).get("hit") for k, v in (opener.get("moves") or {}).items()},
                    "trap_avoided": (opener.get("trap") or {}).get("avoided"),
                    "positioning_agrees": (opener.get("positioning") or {}).get("agrees"),
                    "self_match": (opener.get("self_check") or {}).get("match")}
            if got.get("question_back_kind"):
                coach_summary["question_back_kind"] = got["question_back_kind"]
            x["coach"] = coach_summary
        after["self"] = self_done(x)
        after["open"] = bool(a.pop("open_when_ready", False))

    s = update_session(ctx, date, mark) or s
    if after.get("self"):
        page = write_scorecard(ctx, date)
        if after.get("open"):
            macos.open_path(page)
        elif cstate == "ready":
            macos.notify("Case scorecard ready", f"Day {s.get('day_number')}: your scores beside the coach's.",
                         subtitle=page.name)
    elif cstate in ("ready", "partial", "model-only"):
        macos.notify("Case Drill: score yourself first",
                     "Six scores, blind, then the coach's: /case score (or fde-coach case score --self ...)")
    log.info("case analysis %s: transcript %s, coach %s", date, tstate, cstate)
    return {"status": cstate, "transcript": tstate, "note": note, "missing": missing, "errors": errors,
            "metrics": mets}


def tick(ctx) -> None:
    """15-minute tick: retry what Claude or the transcriber could not do (last 3 days)."""
    hist = _history(ctx)
    for back in range(0, 3):
        date = today() - dt.timedelta(days=back)
        s = hist.get(date)
        if not s or not s.get("recorded"):
            continue
        a = s.get("analysis") or {}
        stale = a.get("status") in ("pending", "running") and a.get("requested_at") and \
            now() - dt.datetime.fromisoformat(a["requested_at"]) > dt.timedelta(minutes=60)
        if (a.get("status") == "retry" or stale or not a) and int(a.get("attempts", 0)) < MAX_ATTEMPTS:
            if macos.dry_run():
                analyze(ctx, date)
            else:
                from .app import spawn_detached
                spawn_detached(["case", "analyze", "--date", date.isoformat()])


# --------------------------------------------------------------------------- views

def summary(ctx, date: dt.date) -> Dict[str, Any]:
    """What `case score` prints: the learner's scores, and the coach's only once theirs are saved."""
    s = recorded_session(ctx, date)
    a = s.get("analysis") or {}
    out: Dict[str, Any] = {"date": date.isoformat(), "day": s.get("day_number"), "analysis": a.get("status", "pending"),
                           "transcript": a.get("transcript", "pending"), "fix": s.get("fix", "")}
    if a.get("transcript_note"):
        out["transcript_note"] = a["transcript_note"]
    out["name_check"] = name_flags(ctx, s, transcribe.load(transcript_path(ctx.paths, date)))
    op = s.get("opener") or {}
    if op.get("classic"):
        mine_opener = (s.get("opener_self") or {}).get("score")
        out["opener"] = {"classic": op["classic"], "question": op.get("question"), "asked_as": op.get("text"),
                         "self": mine_opener}
        if self_done(s):
            theirs = ((s.get("coach") or {}).get("opener") or {}).get("score")
            out["opener"]["coach"] = theirs if theirs is not None else f"not scored yet ({a.get('coach', 'pending')})"
            if isinstance(mine_opener, int) and isinstance(theirs, int):
                out["opener"]["gap"] = mine_opener - theirs
    if not self_done(s):
        out["self"] = None
        out["coach"] = "hidden until you score yourself (blind): fde-coach case score --self 3,4,2,3,3,4 --fix \"...\"" \
            + (" --opener 3" if op.get("classic") else "")
        out["order"] = [label for _, label in DIMENSIONS]
        return out
    mine = (s.get("self") or {}).get("scores") or {}
    out["self"] = mine or "skipped"
    coach = (s.get("coach") or {}).get("scores") or {}
    out["coach"] = coach or f"not scored yet ({a.get('coach', 'pending')})"
    if mine and coach:
        out["gap"] = {k: mine[k] - coach[k] for k in DIM_KEYS}
    if (s.get("coach") or {}).get("fix"):
        out["coach_fix"] = s["coach"]["fix"]
    out["metrics"] = a.get("metrics")
    out["scorecard"] = str(scorecard_path(ctx.paths, date))
    return out


def scores_of(s: Dict[str, Any]) -> Dict[str, int]:
    """The scores a trend, the redo, the gate and the export use: the coach's once the learner has
    scored blind (or skipped it), else the learner's own. Never the coach's before that."""
    coach = (s.get("coach") or {}).get("scores") if self_done(s) else None
    return dict(coach or (s.get("self") or {}).get("scores") or {})


def _e(text: Any) -> str:
    return html.escape(str(text if text is not None else ""), quote=True)


def _fmt(value: Any, pattern: str) -> str:
    return "-" if value is None else pattern.format(value)


EXTRA_CSS = """
.grid{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:12px;
overflow:hidden;margin:0 0 22px;font-size:15px}
.grid th,.grid td{padding:9px 12px;border-top:1px solid var(--line);text-align:left;vertical-align:top}
.grid th{background:var(--blue-tint);font-size:13px;letter-spacing:.04em}
.num{font-weight:700;text-align:center!important;white-space:nowrap}
.up{color:var(--teal)}.down{color:var(--red)}
.ev{color:var(--muted);font-size:14px}.ev b{color:var(--ink)}
.flag{background:var(--red-soft);color:var(--red);border-radius:12px;padding:12px 16px;margin:0 0 16px;font-size:15px}
.fixbox{background:var(--blue-soft);border-radius:12px;padding:14px 18px;margin:0 0 22px;font-size:18px}
.fu{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 18px;margin:0 0 12px}
.fu .q{color:var(--muted);margin:2px 0 8px}.fu .a{font-size:17px;margin:0}
.move-badges{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 22px}
.move-badge{border-radius:999px;padding:4px 12px;font-size:14px;background:var(--card);border:1px solid var(--line);
color:var(--muted)}
.move-badge b{font-weight:600;color:var(--ink)}
.move-badge.hit{background:var(--teal-soft);border-color:transparent;color:var(--teal)}.move-badge.hit b{color:var(--teal)}
.move-badge.missed{background:var(--amber-soft);border-color:transparent;color:var(--amber)}
.move-badge.missed b{color:var(--amber)}
"""


def _badges(items: Sequence[Tuple[str, Dict[str, Any], str]]) -> str:
    out = []
    for label, item, criterion in items:
        hit = (item or {}).get("hit")
        state = "hit" if hit is True else "missed" if hit is False else "unknown"
        word = "Hit" if hit is True else "Missed" if hit is False else "Not counted"
        tooltip = criterion + (f'\n{item.get("at", "")}: "{item.get("quote", "")}"' if hit is True else "")
        out.append(f'<span class="move-badge {state}" title="{_e(tooltip)}"><b>{_e(label)}</b> · {_e(word)}</span>')
    return '<div class="move-badges">' + "".join(out) + "</div>"


def _evidence_line(evidence: Optional[Dict[str, Any]]) -> str:
    """What the learner's own data said when the coach checked a strengths or pressure answer."""
    ev = evidence or {}
    if not ev.get("ready"):
        return ('<span class="ev">Your data: not enough blind-scored sessions yet '
                f'({_e(ev.get("paired") or 0)} of 4 paired).</span>')
    parts = []
    weakness = ev.get("weakness")
    if weakness:
        parts.append(f'Top growth area {_e(weakness["label"])} (watch {_e(weakness["watch_label"])} = '
                     f'{_e(weakness["watch_value"])}), trend {_e(weakness["trend"])}')
    strength = ev.get("strength")
    if strength:
        parts.append(f'strength with proof {_e(strength["label"])} (coach average '
                     f'{_e(_fmt(strength.get("coach_average"), "{:.1f}"))})')
    pressure = ev.get("pressure") or {}
    parts.append(f'{_e(int(pressure.get("freezes") or 0))} freezes in the last {_e(int(pressure.get("sessions") or 0))} '
                 f'sessions, trend {_e(pressure.get("freezes_trend", "steady"))}')
    return '<span class="ev"><b>Your data:</b> ' + "; ".join(parts) + ".</span>"


def _opener_section(s: Dict[str, Any], visible: Dict[str, Any], coach: Dict[str, Any], mets: Dict[str, Any]) -> str:
    """The opener, scored beside the case and never inside the six dimensions."""
    op = s.get("opener") or {}
    if not op.get("classic"):
        return ""
    card = cc.classic(int(op["classic"]))
    rec = op.get("receiver") or {}
    role = f' · the role: {_e(op["target"])}' if op.get("target") else ""
    head = (f'<h2>The opener: {_e(card["question"])}</h2><p class="sub">Interview classic {_e(op["classic"])}, asked as '
            f'“{_e(op.get("text"))}” by the {_e(rec.get("role"))} ({_e(rec.get("cares"))}){role}. Shape: '
            f'{_e(card["shape"])}</p>')
    if not self_done(s):
        return head + '<div class="pending">Score yourself first, blind.</div>'
    ob = visible.get("opener") if isinstance(visible.get("opener"), dict) else {}
    mine = (s.get("opener_self") or {}).get("score")
    theirs = ob.get("score")
    gap = f"{mine - theirs:+d}" if isinstance(mine, int) and isinstance(theirs, int) else ""
    evidence = (f'<span class="ev"><b>[{_e(ob.get("at"))}]</b> “{_e(ob.get("quote"))}”<br>'
                f'{_e(ob.get("feedback"))}</span>') if ob.get("quote") else '<span class="ev">-</span>'
    parts = [head, '<table class="grid"><tr><th>Opener</th><th>You</th><th>Coach</th><th>Gap</th>'
                   '<th>Evidence and how to move it up</th></tr>'
                   f'<tr><td><b>{_e(card["label"].capitalize())}</b></td><td class="num">{_e(mine if mine is not None else "-")}</td>'
                   f'<td class="num">{_e(theirs if theirs is not None else "-")}</td><td class="num">{_e(gap)}</td>'
                   f'<td>{evidence}</td></tr></table>']
    moves = ob.get("moves") or {}
    if moves:
        parts.append(_badges([(cc.move_info(k)["label"], moves.get(k) or {}, cc.move_info(k)["criterion"])
                              for k in cc.opener_move_keys(int(op["classic"]))]))
    lines = []
    trap = ob.get("trap") or {}
    trap_text = card["trap"][:1].lower() + card["trap"][1:]      # read on from the bold lead-in
    if trap.get("avoided") is True:
        lines.append(f'<b>Trap avoided:</b> {_e(trap_text)}')
    elif trap.get("avoided") is False:
        quote = f' <span class="ev"><b>[{_e(trap.get("at"))}]</b> “{_e(trap.get("quote"))}”</span>' \
            if trap.get("quote") else ""
        lines.append(f'<b>Fell into the trap:</b> {_e(trap_text)}{quote}')
    pos = ob.get("positioning")
    if isinstance(pos, dict) and pos.get("agrees") is not None:
        verdict = "the answer agrees with it" if pos["agrees"] else "the answer strays from it"
        note = f' <span class="ev">{_e(pos.get("note"))}</span>' if pos.get("note") else ""
        lines.append(f'<b>Positioning line:</b> {verdict}.{note}')
    if int(op["classic"]) in cc.SELF_CLASSICS:
        check = ob.get("self_check")
        if isinstance(check, dict):
            lines.append(f'<b>Self-check:</b> You named {_e(check["named"])}. Your data shows {_e(check["data"])}.'
                         if not check.get("match") else
                         f'<b>Self-check:</b> what you named matches your data: {_e(check["data"])}.')
        lines.append(_evidence_line(coach.get("self_evidence")))
    claim, hedged, readback = mets.get("opener_first_claim"), mets.get("opener_hedged"), mets.get("self_readback")
    if any(v is not None for v in (claim, hedged, readback)):
        lines.append(f'<span class="ev">Time to first claim {_e(_fmt(claim, "{:.0f} s"))} (target '
                     f'{cc.FIRST_CLAIM_TARGET:.0f} s or less) · hedged opening {_e("-" if hedged is None else "yes" if hedged else "no")}'
                     + (f' · self read-back {readback:.0f}% (under {cc.READBACK_FLAG:.0f}%)' if readback is not None
                        else " · self read-back: no earlier answer to this classic") + "</span>")
    if lines:
        parts.append('<div class="fu">' + "<br>".join(lines) + "</div>")
    ma = ob.get("model_answer") or (coach.get("opener") or {}).get("model_answer") or {}
    if ma:
        steps = "".join(f'<li><span class="chip m-headline">{_e(name.capitalize())}</span><span class="speak">'
                        f'{_e(ma.get(name))}</span></li>' for name in ("headline", "proof", "bridge"))
        parts.append(f'<section class="card" data-slot="opener" data-seconds="20"><p class="label">A top answer to the '
                     f'opener: its headline</p><p class="breath">{_e(ma.get("headline"))}</p><p class="label">Headline, '
                     f'proof, bridge</p><ul class="moves">{steps}</ul>'
                     '<div class="drill"><button class="say" type="button">Say it back</button>'
                     '<div class="timer" role="progressbar" aria-label="20 second timer"><i></i></div>'
                     '<span class="done">✓ Said back</span></div></section>')
    return "".join(parts)


def _questions_for_us_section(s: Dict[str, Any], visible: Dict[str, Any], coach: Dict[str, Any]) -> str:
    """Friday's close: the kind of question the learner asked, and one good question of each kind."""
    if not s.get("question_back"):
        return ""
    kind = visible.get("question_back_kind")
    asks = visible.get("questions_for_us") or coach.get("questions_for_us") or {}
    said = {"their_problem": "Your question was about <b>their problem</b>.",
            "how_they_decide": "Your question was about <b>how they decide</b>.",
            "open_objection": "Your question invited <b>the open objection</b>.",
            "none": "You asked <b>no real question</b>. Take one of these next time."}
    out = [f'<h2>Questions for us</h2><p class="sub">The interviewer asked “{_e(s["question_back"])}”'
           + (f' {said[kind]}' if kind in said else "") + "</p>"]
    if asks:
        out.append('<div class="fu">' + "<br>".join(
            f'<b>{_e(cc.QUESTION_BACK_KINDS[k])}:</b> {_e(asks.get(k))}'
            for k in ("their_problem", "how_they_decide", "open_objection") if asks.get(k)) + "</div>")
    return "".join(out)


def render_scorecard(ctx, s: Dict[str, Any], coach: Dict[str, Any], recent: List[Dict[str, Any]],
                     original: Optional[Dict[str, Any]] = None, flags: Sequence[str] = ()) -> str:
    from .answers import CSS, JS
    date = dt.date.fromisoformat(s["date"])
    c = s.get("case") or {}
    a = s.get("analysis") or {}
    mine = (s.get("self") or {}).get("scores") or {}
    visible_coach = coach if self_done(s) else {}
    cs = visible_coach.get("scores") or {}
    rows = []
    for k, label in DIMENSIONS:
        m, ch = mine.get(k), (cs.get(k) or {}).get("score")
        gap = "" if m is None or ch is None else f"{m - ch:+d}"
        ev = cs.get(k) or {}
        evidence = (f'<span class="ev"><b>[{_e(ev.get("at"))}]</b> \u201c{_e(ev.get("quote"))}\u201d<br>'
                    f'{_e(ev.get("feedback"))}</span>') if ev else '<span class="ev">-</span>'
        rows.append(f'<tr><td><b>{_e(label)}</b></td><td class="num">{_e(m if m is not None else "-")}</td>'
                    f'<td class="num">{_e(ch if ch is not None else "-")}</td><td class="num">{_e(gap)}</td>'
                    f'<td>{evidence}</td></tr>')
    redo = ""
    if original:
        before, after = scores_of(original), scores_of(s)
        cells = "".join(
            f'<tr><td>{_e(label)}</td><td class="num">{_e(before.get(k, "-"))}</td><td class="num">{_e(after.get(k, "-"))}</td>'
            f'<td class="num {"up" if after.get(k, 0) > before.get(k, 0) else "down" if after.get(k, 0) < before.get(k, 0) else ""}">'
            f'{(after.get(k, 0) - before.get(k, 0)):+d}</td></tr>' if k in before and k in after else
            f'<tr><td>{_e(label)}</td><td class="num">{_e(before.get(k, "-"))}</td><td class="num">{_e(after.get(k, "-"))}</td><td class="num">-</td></tr>'
            for k, label in DIMENSIONS)
        redo = (f'<h2>The redo: change per dimension since {_e(original["date"])}</h2><table class="grid"><tr><th>Dimension</th>'
                f'<th>Then</th><th>Now</th><th>Change</th></tr>{cells}</table>')
    mets = a.get("metrics") or {}
    if mets:
        heads = "".join(f"<th>{_e(r['date'][5:])}</th>" for r in recent)
        mrows = []
        for key, label, pattern in METRIC_ROWS:
            past = "".join(f'<td class="num">{_e(_fmt(((r.get("analysis") or {}).get("metrics") or {}).get(key), pattern))}</td>'
                           for r in recent)
            mrows.append(f'<tr><td>{_e(label)}</td><td class="num">{_e(_fmt(mets.get(key), pattern))}</td>{past}</tr>')
        fu = ", ".join(f"{x} s" + (" (cut off)" if over else "") for x, over in
                       zip(mets.get("follow_up_seconds") or [], mets.get("follow_up_ran_over") or []))
        metrics_html = (f'<table class="grid"><tr><th>Measured, not scored</th><th>Today</th>{heads}</tr>{"".join(mrows)}'
                        f'</table><p class="sub">Seconds per follow-up answer: {_e(fu)}. Longest pause in '
                        f'{_e(mets.get("longest_pause_in"))}. Watch the trend; don\'t chase the numbers.'
                        + (" Timing is approximate (the show and the recording didn't start together)." if mets.get("approximate") else "")
                        + "</p>")
    else:
        metrics_html = (f'<div class="pending">No transcript: {_e(a.get("transcript_note") or a.get("transcript") or "pending")}. '
                        'Self-scoring works without one; for the coach\'s scores and the metrics install a local '
                        f'transcriber ({_e(transcribe.INSTALL_HINT)}), then run fde-coach case analyze.</div>')
    fix = s.get("fix") or visible_coach.get("fix") or ""
    fix_lines = [f'<b>The one fix for tomorrow:</b> {_e(fix)}'] if fix else []
    coach_dimension = visible_coach.get("fix_dimension")
    if coach_dimension in DIM_LABELS:
        fix_lines.append(f'<span class="ev">Coach target: {_e(DIM_LABELS[coach_dimension])}</span>')
    prior_fix = str(s.get("carry_fix") or "").strip()
    if prior_fix and prior_fix != DEFAULT_CARRY_FIX:
        check = visible_coach.get("fix_check")
        status = check.get("applied", "not verified") if isinstance(check, dict) else "not verified"
        line = f'<b>Last fix:</b> {_e(prior_fix)} <span class="ev">({_e(status)})</span>'
        if isinstance(check, dict) and check.get("quote"):
            line += (f'<br><span class="ev"><b>[{_e(check.get("at"))}]</b> '
                     f'\u201c{_e(check.get("quote"))}\u201d</span>')
        fix_lines.append(line)
    fix_html = f'<div class="fixbox">{"<br>".join(fix_lines)}</div>' if fix_lines else ""
    move_html = ""
    moves = visible_coach.get("moves") or {}
    if moves:
        badges = []
        for key in MOVE_KEYS:
            item = moves.get(key) or {}
            hit = item.get("hit")
            state = "hit" if hit is True else "missed" if hit is False else "unknown"
            label = "Hit" if hit is True else "Missed" if hit is False else "Not counted"
            tooltip = MOVES[key]["criterion"]
            if hit is True:
                tooltip += f'\n{item.get("at", "")}: "{item.get("quote", "")}"'
            badges.append(f'<span class="move-badge {state}" title="{_e(tooltip)}">'
                          f'<b>{_e(MOVES[key]["label"])}</b> · {_e(label)}</span>')
        move_html = '<h2>Observable top-1% moves</h2><div class="move-badges">' + "".join(badges) + "</div>"
    ma = visible_coach.get("model_answer") or coach.get("model_answer") or {}
    if ma:
        beats = "".join(f'<li><span class="chip m-headline">{_e(name)}</span><span class="speak">{_e(ma.get(k))}</span></li>'
                        for k, name, _, _ in BEATS)
        model = (f'<section class="card" data-slot="model" data-seconds="20"><p class="label">The top-1% answer: its headline</p>'
                 f'<p class="breath">{_e(ma.get("headline"))}</p><p class="label">All seven beats</p>'
                 f'<ul class="moves">{beats}</ul><div class="drill"><button class="say" type="button">Say it back</button>'
                 '<div class="timer" role="progressbar" aria-label="20 second timer"><i></i></div>'
                 '<span class="done">✓ Said back</span></div></section>')
    else:
        model = '<div class="pending">The model answer fills in when Claude is reachable (fde-coach case analyze).</div>'
    answers = visible_coach.get("follow_up_answers") or coach.get("follow_up_answers") or []
    fus = []
    def fu_card(label: str, question: str, ans: str) -> str:
        return (f'<div class="fu"><p class="label">{_e(label)}</p><p class="q">\u201c{_e(question)}\u201d</p>'
                f'<p class="a">{_e(ans)}</p></div>')

    if s.get("interruption"):
        fus.append(fu_card("The interruption", s["interruption"], coach.get("interruption_answer", "pending")))
    for i, q in enumerate(s.get("follow_ups") or []):
        fus.append(fu_card(f"Follow-up {i + 1} · {SEAT_LABELS.get(q.get('seat'), '')}", q.get("text", ""),
                           answers[i] if i < len(answers) else "pending"))
    flags = list(flags)
    readback = mets.get("self_readback")
    if readback is not None and readback > cc.READBACK_FLAG:
        flags.append(f"Self read-back {readback:.0f}%: this opener repeats most of your last answer to the same "
                     "question. Keep your first sentence, then prove it with a different story.")
    flag_html = "".join(f'<div class="flag">{_e(f)}</div>' for f in flags)
    opener_html = _opener_section(s, visible_coach, coach, mets)
    close_html = _questions_for_us_section(s, visible_coach, coach)
    what = "Your story" if case.is_story(s) else f"{c.get('company', '')} · to the {(c.get('listener') or {}).get('role', '')}"
    best_for = visible_coach.get("best_for") or coach.get("best_for")
    probes = [p for p in visible_coach.get("probes") or coach.get("probes") or [] if p in cc.COVERAGE_CLASSICS]
    answers = (f' · <b>answers the classics:</b> {_e(", ".join(cc.label(p) for p in probes))}'
               f' (keep it with fde-coach case promote {_e(s["date"])})' if probes else "")
    best = f'<p class="sub"><b>Best for:</b> {_e(best_for)}{answers}</p>' if best_for else ""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Case scorecard · Day {_e(s.get('day_number'))}</title><style>{CSS}{EXTRA_CSS}</style></head>
<body data-date="{_e(s['date'])}"><main>
<div class="kicker">Case Drill · scorecard · phase {_e(s.get('phase'))} {_e(s.get('phase_name'))}</div>
<h1>Day {_e(s.get('day_number'))}: {_e(s.get('domain_label'))}</h1>
<p class="sub">{_e(date.strftime('%A %d %B %Y'))} · {_e(what)}</p>
{flag_html}{fix_html}
{move_html}
<table class="grid"><tr><th>Dimension</th><th>You</th><th>Coach</th><th>Gap</th><th>Evidence and how to move it up</th></tr>
{''.join(rows)}</table>
{opener_html}
{redo}
{metrics_html}
<h2>What winning the room sounds like</h2>
{model}
<h2>The follow-ups, answered headline first</h2>
{''.join(fus)}
{close_html}
{best}
<footer>Your scores were saved blind, before the coach's. Rubric: references/case_rubric.md. A model answer is one good way to
say it, not the only one: keep your words, borrow the shape.</footer>
</main><script>{JS}</script></body></html>
"""


def name_flags(ctx, s: Dict[str, Any], transcript: Optional[Dict[str, Any]]) -> List[str]:
    try:
        from .case_review import name_check
    except ImportError:
        return []
    return name_check(s, transcript, ctx.cfg)


def write_scorecard(ctx, date: dt.date) -> Path:
    hist = _history(ctx)
    s = hist.get(date)
    coach = _read_json(coach_path(ctx.paths, date), {})
    recent = [hist.sessions[k] for k in sorted(hist.sessions) if k < date.isoformat()
              and (hist.sessions[k].get("analysis") or {}).get("metrics")][-4:]
    original = hist.get(dt.date.fromisoformat(s["redo_of"])) if s.get("redo_of") else None
    flags = name_flags(ctx, s, transcribe.load(transcript_path(ctx.paths, date)))
    page = scorecard_path(ctx.paths, date)
    page.parent.mkdir(parents=True, exist_ok=True)
    tmp = page.with_name("." + page.name + ".tmp")
    tmp.write_text(render_scorecard(ctx, s, coach, recent, original, flags), encoding="utf-8")
    os.replace(tmp, page)
    return page
