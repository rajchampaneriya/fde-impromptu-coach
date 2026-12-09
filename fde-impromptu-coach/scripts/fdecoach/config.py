"""Paths and configuration for FDE Impromptu Coach.

Python 3.9 compatible (macOS system Python). All user data lives outside the
skill folder so the skill can be updated without losing history.
"""
from __future__ import annotations

import copy
import json
import logging
import os
import re
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any, Dict

SKILL_DIR = Path(__file__).resolve().parents[2]
ASSETS_DIR = SKILL_DIR / "assets"
REFERENCES_DIR = SKILL_DIR / "references"
SCRIPTS_DIR = SKILL_DIR / "scripts"
ENTRY_SCRIPT = SCRIPTS_DIR / "fde_coach.py"

APP_NAME = "FDE Impromptu Coach"
TAG = "[fde-impromptu-coach]"

# The repo's Agent Skills. Personal skills live at ~/.claude/skills/<name>/SKILL.md for Claude Code
# and ~/.copilot/skills/<name>/SKILL.md for GitHub Copilot; link_skills.sh links each of these into
# both folders. Keep this, link_skills.sh and AGENTS.md in sync (the tests check).
CLAUDE_SKILLS = ("fde-impromptu-coach", "fde-learn", "impromptu", "pronunciation", "legato", "stage", "case")
AGENT_SKILLS = CLAUDE_SKILLS


def claude_skills_dir() -> Path:
    """Where Claude Code looks for personal skills (CLAUDE_SKILLS_DIR overrides it, for tests)."""
    return Path(os.environ.get("CLAUDE_SKILLS_DIR") or Path.home() / ".claude" / "skills").expanduser()


def copilot_skills_dir() -> Path:
    """Where GitHub Copilot looks for personal skills (COPILOT_SKILLS_DIR overrides it, for tests)."""
    return Path(os.environ.get("COPILOT_SKILLS_DIR") or Path.home() / ".copilot" / "skills").expanduser()


def missing_skills(skills_dir: Path) -> list:
    """Names from AGENT_SKILLS that lack <skills_dir>/<name>/SKILL.md."""
    return [n for n in AGENT_SKILLS if not (skills_dir / n / "SKILL.md").is_file()]


def missing_claude_skills(skills_dir: "Path | None" = None) -> list:
    """Names from CLAUDE_SKILLS that Claude Code cannot find (no <dir>/<name>/SKILL.md)."""
    return missing_skills(skills_dir or claude_skills_dir())


def missing_copilot_skills(skills_dir: "Path | None" = None) -> list:
    """Names from AGENT_SKILLS that GitHub Copilot cannot find (no <dir>/<name>/SKILL.md)."""
    return missing_skills(skills_dir or copilot_skills_dir())


_UNSLOP_TEXT: "str | None" = None


def unslop_section() -> str:
    """The Unslop rules (references/unslop.md). Every prompt that writes text the learner will
    read embeds them, and every skill runs the same pass before presenting text it wrote."""
    global _UNSLOP_TEXT
    if _UNSLOP_TEXT is None:
        _UNSLOP_TEXT = (REFERENCES_DIR / "unslop.md").read_text(encoding="utf-8")
    return _UNSLOP_TEXT


def unslop_problems(text: str) -> list:
    """Return Unslop rule violations that can be checked without rewriting the text."""
    banned = (
        "additionally", "crucial", "delve", "enhance", "foster", "landscape",
        "pivotal", "showcase", "testament", "underscore", "vibrant",
        "substrate", "wedge", "vector", "nexus", "primitive", "harness",
        "surface", "scaffolding", "paradigm", "ratchet", "north star", "flywheel",
        "utilize", "leverage",
    )
    lowered = text.lower()
    problems = [f"word or phrase: {word}" for word in banned
                if re.search(r"\b" + re.escape(word) + r"\b", lowered)]
    if "—" in text:
        problems.append("em dash")
    if "–" in text:
        problems.append("en dash")
    if re.search(r"\s-\s", text):
        problems.append("hyphen used as a dash")
    if any(mark in text for mark in ("“", "”", "‘", "’")):
        problems.append("curly quote")
    return problems

DEFAULTS: Dict[str, Any] = {
    "role": "Forward Deployed Engineer",
    "learner_context": "",
    "questions_per_day": 5,
    "seconds_per_question": 60,
    "read_seconds": 0,
    "intro_seconds": 10,
    "wrap_up_cue_seconds": 45,
    "start_level": 2,
    "sessions_per_level": 6,
    "show_framework_hint_until_level": 2,
    "focus_categories": [],
    # Exec mode: slots whose listener is an executive or an account leader train
    # "say what has to happen, offer the detail, stop": a short headline window,
    # the exec answer shape on the slide, then the listener replies on a slide of its own.
    "exec_mode": {
        "enabled": True,
        "audiences": ["exec", "account_leader"],          # listeners that get the exec treatment
        "focus_audiences": ["exec", "account_leader"],    # listeners guaranteed in every daily set
        "focus_slots": 2,                                 # how many of the five slots get one
        "headline_seconds": 25,
        "wrap_up_cue_seconds": 20,                        # "Offer, then stop" cue
        "show_shape_hint": True,                          # exec shape on exec slides at every level
        "replies": True,
        "reply_weights": {"thanks": 0.4, "risk": 0.3, "need": 0.3},
    },
    # Exec answer key: after recording, a model answer for every question
    # (one-breath headline, 25-second exec answer, the detail to offer).
    "answer_key": {
        "enabled": True,
        "open_after_session": True,
        "min_words": 20,
        "max_words": 70,
        "words_per_minute": 150,
        "max_attempts": 6,
    },
    # Ennico mode (off until the learner turns it on): slots that train persuasion without
    # pressure in Cliff Ennico's shape, Ask -> Fear or passion -> Fix -> After -> Verdict.
    # Ennico slots go to listeners who can say no but are not executives or account leaders
    # (those keep the headline window). Rubric and design: references/ennico_design.md.
    "ennico_mode": {
        "enabled": False,
        "focus_slots": 1,                   # how many of the five slots become Ennico slots
        "show_shape_hint": True,            # the Ennico shape on Ennico slides at every level
        "wrap_up_cue": "Land the verdict",  # replaces "Wrap up" on Ennico slides
        "answer_min_words": 45,             # the Ennico answer in the answer key
        "answer_max_words": 130,
    },
    "daily_time": "05:30",
    # false: the impromptu practice runs on demand only (fde-coach session); the 05:30 run, its
    # reminders and its missed-practice alerts stop. The other practices keep their own schedules.
    "daily_enabled": True,
    "question_source": "auto",
    "claude_path": "",
    "claude_model": "",
    "claude_timeout_seconds": 240,
    "presentation_app": "Microsoft PowerPoint",
    "open_deck_when_ready": True,
    "prompt_to_start_at_daily_run": True,
    "ask_difficulty_feedback": True,
    "recordings_dir": "~/Movies/FDE-Impromptu",
    "keep_recordings_days": None,
    "recording": {
        "mode": "auto",
        "camera_warmup_seconds": 2,
        "stop_grace_seconds": 4,
        "min_video_seconds": 150,
        # "ffmpeg": raw AVFoundation capture (default); "quicktime": QuickTime's
        # processed chain first (mic mode, AGC, noise suppression), ffmpeg fallback
        "audio_recorder": "ffmpeg",
    },
    "pronunciation": {
        "daily_time": "05:45",
        "prompt_after_fde": True,
        "words": [],
        # "library": human-written public-domain passages (Claude only marks up
        # the hard words); "claude": the original AI-written work paragraphs
        "paragraph_source": "library",
        "themes": [],
        "audio_device": "Brio 100",
        "focus_sounds": [],
        "intro_seconds": 10,
        "warmup_seconds": 45,
        "round1_seconds": 60,
        "round2_seconds": 75,
        "round3_seconds": 60,
        "words_seconds": 30,
        "min_audio_seconds": 180,
        "audio_clean_preset": "none",
    },
    "legato": {
        "enabled": True,
        "daily_time": "06:00",
        "prompt_after_pronunciation": True,
        "audio_device": "",
        "themes": [],
        "include_user_passages": True,
        "start_level": 1,
        "sessions_per_level": 7,
        "intro_seconds": 10,
        "warmup_seconds": 30,
        "links_seconds": 45,
        "round1_seconds": 60,
        "round2_seconds": 60,
        "round3_seconds": 60,
        "respond_seconds": 45,
        "min_audio_seconds": 180,
        "audio_clean_preset": "none",   # legato and pronunciation take no audio treatment
        "prompt_cooldown_sessions": 14,  # a response prompt never returns within this many sessions
    },
    # Reading passages, shared by pronunciation and legato: one seen-history across both practices.
    "passages": {
        "cooldown_days": 30,      # no passage in either practice within this many days of its last read
        "recent_sessions": 60,    # nor within this many sessions of the same practice
        "exclude_days": {"repeated": 120, "unhelpful": 365},  # "Read it recently" / "Not useful" flags
        "ask_feedback": True,     # after-session "Anything about today's passage?" list
    },
    # Weekend Stage: one famous TED talk a weekend (assets/talks.json), studied off camera,
    # then three takes on camera. Weekly streak; the deck opens on the first of `days`.
    "stage": {
        "enabled": True,
        "days": ["Sat", "Sun"],             # the scheduled run fires on each; Sunday catches a missed Saturday
        "time": "08:00",
        "intro_seconds": 15,
        "reset_seconds": 20,
        "wrap_up_cue_seconds": 20,          # "Wrap up" appears this long before each take ends
        "min_video_seconds": 240,
        "open_prep_when_ready": True,       # the scheduled run opens the prep page with the deck
    },
    # Case Drill: every weekday one analytics or applied-AI case told on camera with the story spine,
    # three hidden follow-ups, a blind self-score, then the coach's scorecard. Weekday streak.
    "case": {
        "enabled": True,
        "days": ["Mon", "Tue", "Wed", "Thu", "Fri"],   # practice days; the others never break the streak
        "time": "06:30",
        "redo_day": "Sat",                  # the week's weakest case again, three new follow-ups (a bonus)
        "review_day": "Sun",                # no camera: the trend page and next week's focus
        "weekend_time": "10:00",            # when the redo offer and the review page come (after Weekend Stage)
        "source": "auto",                   # auto (Claude, then the bank) | claude | bank
        "diagram_source": "auto",           # auto (Claude prompt + inspection, then monochrome template) | claude | template
        "intro_seconds": 15,
        "cold_brief_seconds": 120,          # phase 3: the brief appears on camera with 2 minutes to prepare
        "interruption_seconds": 30,
        "reset_seconds": 15,
        "follow_up_seconds": 75,
        "question_back_seconds": 30,
        "wrap_up_cue_seconds": 30,          # "Wrap up" this long before the story ends
        "min_video_seconds": 300,
        "open_card_when_ready": True,       # the scheduled run opens the case card with the deck
        "open_diagram_when_ready": False,   # true: also open YYYY-MM-DD_Case_problem.drawio at the daily run
        "min_weeks_per_phase": 4,           # a phase moves up when its gate is met and this many weeks have passed
        "stories": [],                      # Friday briefs (local only, never in the repo)
        "target_roles": [],                 # month 3: e.g. "Databricks FDE, lakehouse and agents"
        "private_names": [],                # client or employer names: flagged in transcripts, redacted for Claude
        # Interview classics (assets/opener_bank.json): one hidden classic opens the case on these days,
        # before the story; seconds by phase 1, 2, 3. Friday's story and question back answer 6, 7 and 10.
        "opener": {"enabled": True, "days": ["Mon", "Tue", "Wed", "Thu"], "seconds": [90, 75, 60]},
        "positioning": "",                  # your one-sentence positioning line (local only); classics 1, 4, 5, 8 check it
    },
    # Local speech-to-text for Case Drill (and later Weekend Stage). Audio never leaves the Mac.
    "transcription": {
        "engine": "auto",                   # auto (mlx-whisper, then whisper.cpp) | mlx-whisper | whisper-cpp | none
        "mlx_whisper_path": "",
        "mlx_model": "mlx-community/whisper-large-v3-turbo",
        "whisper_cpp_path": "",
        "whisper_cpp_model": "~/FDE-Impromptu/models/ggml-large-v3-turbo.bin",
        "language": "en",
        "timeout_seconds": 1800,
    },
    "learn": {
        "enabled": True,
        "repo_path": "",                    # your local clone of the public learning repo (learn init sets it)
        "track_dir": "fde-first-principles",
        "repo_url": "",                     # default: the clone's origin remote
        "drop_time": "05:50",               # the topic drops; it is due at the drop after its last morning
        "article_site": "rajc.work",        # each project's article must be published here (done --article URL)
        "youtube_update": True,             # done --video sets your video's title, description and thumbnail
        "video_title_template": "Day {day} · {title} | FDE First Principles",
        "event_time": "06:00",              # Google Calendar event with the whole task
        "event_minutes": 15,
        "nudge_time": "21:00",              # "not shipped yet" event, deleted when you ship
        "nudge_popups": ["18:00", "21:00"],
        "rest_days": ["Sun"],
        "calendar": True,
        "push": True,
        "color_id": "9",
    },
    "reminders": {
        "times": ["06:30", "07:30", "09:00", "12:30", "17:30", "19:30", "21:00", "22:00"],
        "snooze_minutes": 20,
        "quiet_after": "22:45",
        "dialog_timeout_minutes": 15,
        "use_reminders_app": True,
        "reminders_list": "FDE Practice",
        "reminders_app_due_time": "07:00",
    },
    "google_calendar": {
        "enabled": True,
        "calendar_id": "primary",
        "event_time": "21:30",
        "event_minutes": 15,
        "popup_times": ["07:30", "12:30", "18:00", "21:30"],
        "email_times": ["12:30"],
        "days_ahead": 2,
        "color_id": "11",
    },
    "youtube": {
        "enabled": True,
        "privacy_status": "private",
        "category_id": "27",
        "title_template": "FDE Impromptu \u00b7 Day {day} \u00b7 {date}",
        "tags": ["impromptu speaking", "forward deployed engineer", "communication practice"],
        "max_attempts": 12,
        "pronunciation_playlist_id": "",
        "legato_playlist_id": "",
        "stage_playlist_id": "",
        "case_playlist_id": "",
        "learn_playlist_id": "",           # optional: learning-track videos are added here when you ship
    },
}


def deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    out = copy.deepcopy(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = deep_merge(out[key], value)
        else:
            out[key] = value
    return out


class Paths:
    """All runtime locations. FDE_COACH_HOME overrides the data root (used in tests)."""

    def __init__(self, root: "Path | None" = None):
        root = root or Path(os.environ.get("FDE_COACH_HOME", "~/FDE-Impromptu")).expanduser()
        self.root = root
        self.config = root / "config.json"
        self.state_dir = root / "state"
        self.history = self.state_dir / "history.json"
        self.pron_state = self.state_dir / "pronunciation.json"
        self.legato_state = self.state_dir / "legato.json"
        self.stage_state = self.state_dir / "stage.json"
        self.stage = root / "stage"                      # weekly prep pages
        self.case_state = self.state_dir / "case.json"
        self.case = root / "case"                        # case cards, transcripts, scorecards, reviews
        self.library = root / "library"
        self.runtime = self.state_dir / "runtime.json"
        self.incoming = self.state_dir / "incoming"
        self.locks = self.state_dir / "locks"
        self.decks = root / "decks"
        self.answers = root / "answers"
        self.logs = root / "logs"
        self.secrets = root / "secrets"
        self.client_secret = self.secrets / "client_secret.json"
        self.youtube_token = self.secrets / "youtube_token.json"
        self.bin_dir = root / "bin"
        self.start_command = root / "Start Practice.command"

    def ensure(self) -> None:
        for d in (self.root, self.state_dir, self.incoming, self.locks, self.decks, self.logs, self.secrets):
            d.mkdir(parents=True, exist_ok=True)
        try:
            os.chmod(self.secrets, 0o700)
        except OSError:
            pass

    def recordings_dir(self, cfg: Dict[str, Any], create: bool = True) -> Path:
        override = os.environ.get("FDE_COACH_RECORDINGS")
        path = Path(override or cfg.get("recordings_dir") or "~/Movies/FDE-Impromptu").expanduser()
        # Read-only commands (status/doctor) pass create=False so a bad
        # recordings path degrades to a report instead of crashing.
        if create:
            path.mkdir(parents=True, exist_ok=True)
        return path


def load_config(paths: Paths) -> Dict[str, Any]:
    user: Dict[str, Any] = {}
    if paths.config.exists():
        try:
            user = json.loads(paths.config.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            logging.getLogger("fdecoach").error("config.json unreadable (%s); using defaults", exc)
    return deep_merge(DEFAULTS, user)


def save_config(paths: Paths, cfg: Dict[str, Any]) -> None:
    paths.ensure()
    tmp = paths.config.with_suffix(".tmp")
    tmp.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, paths.config)


def setup_logging(paths: Paths, verbose: bool = False) -> logging.Logger:
    paths.ensure()
    logger = logging.getLogger("fdecoach")
    if logger.handlers:
        return logger
    logger.setLevel(logging.DEBUG)
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    fh = RotatingFileHandler(paths.logs / "fde_coach.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    fh.setFormatter(fmt)
    fh.setLevel(logging.DEBUG)
    sh = logging.StreamHandler()
    sh.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
    sh.setLevel(logging.DEBUG if verbose else logging.INFO)
    logger.addHandler(fh)
    logger.addHandler(sh)
    return logger


def parse_hhmm(value: str) -> "tuple[int, int]":
    hh, mm = value.strip().split(":")
    h, m = int(hh), int(mm)
    if not (0 <= h < 24 and 0 <= m < 60):
        raise ValueError(f"bad time {value!r}")
    return h, m
