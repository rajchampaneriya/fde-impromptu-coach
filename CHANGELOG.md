---
description: "Release history for FDE Impromptu Coach"
---

# Changelog

## Unreleased: GitHub Copilot Agent Skills support

Links and checks all seven practice skills for GitHub Copilot alongside Claude Code, and adapts skill
routing instructions so every slash command works across workspaces in both agents.

**Added**

* `fde-impromptu-coach/link_skills.sh` now links, checks and removes all seven skills in both
  `~/.copilot/skills` and `~/.claude/skills`. `COPILOT_SKILLS_DIR` overrides the GitHub Copilot skills
  folder for tests.
* `fde-coach doctor` reports a separate *GitHub Copilot skills* check line alongside *Claude Code
  skills*, using `config.copilot_skills_dir()` and `config.missing_copilot_skills()`.
* BDD scenario in `scripts/tests/features/skill_routing.feature` and matching test in
  `test_skill_routing.py` covering personal skill linking, `--check`, `fde-coach doctor` and `--remove`
  for GitHub Copilot.

**Changed**

* Adapted `SKILL.md` files, `AGENTS.md`, `README.md`, `install.sh`, `uninstall.sh` and
  `references/troubleshooting.md` for GitHub Copilot and Claude Code, including cross-workspace
  reference paths under `~/FDE-Impromptu/src/` and slash-command argument handling when `$ARGUMENTS` is
  not expanded.

## Unreleased: Interview classics in Case Drill

Practises the ten questions every interview loop asks inside Case Drill, with no practice or streak of
its own. Each answer reads from four assets the layer keeps current: a positioning line, an index of
stories with numbers, evidence of how the learner grows, and a reason for the target company.

**Added**

* `assets/opener_bank.json` holds the ten probe cards: wordings, the shape of a top answer, the trap and
  the assets each reads from. `case_classics.validate_opener_bank()` refuses a missing field, a wrong
  slot or text that fails Unslop. New module `case_classics.py`: the bank, rotation, coverage, self
  read-back and time to first claim.
* Monday to Thursday one classic opens the case on its own slide after the intro, hidden until it
  appears, asked by a receiver who gets more senior with the phase (recruiter, hiring manager, VP and
  Chief Architect) in 90, 75 or 60 seconds. The first opener of a week is classic 1; the others rotate
  by the export's next-drill dates in new wordings. A Saturday redo repeats the day's classic in a new
  wording. `case.opener.enabled`, `case.opener.days` and `case.opener.seconds` set it.
* `fde-coach case generate --classic N` swaps today's opener, or reframes Friday's story with 6 or 7,
  and keeps the case. Classic 10 is refused: it is the Friday question back.
* Friday's story is told as the answer to classic 6 or 7, whichever the story library covers less, and
  its question back is the interviewer's "Do you have any questions for us?".
* `fde-coach case score --opener N` saves a blind opener score, apart from the six dimensions, and is
  refused once the coach's scores are visible. The coach returns an `opener` block (a score with a
  verbatim quote, four moves, the trap check, a model answer of at most 60 words), `calibrated_self`
  and `self_check` on classics 2 and 9 against the learner's own growth data (null, with no self-check,
  until four sessions are blind-scored, whatever the reply says), and a positioning check
  against `case.positioning` on classics 1, 4, 5 and 8. A move quote not in the transcript is kept as
  missing, never a retry.
* A Friday story also returns `probes` (the classics it can answer), kept by `fde-coach case promote`,
  plus `questions_for_us` and `question_back_kind`.
* The growth report and the Sunday review show story coverage, the rotation and seven opener measures;
  readiness adds the 14-day opener average before each real interview. Scorecards gain the opener
  section, the self read-back flag (over 40% of four-word phrases repeated from the last answer to the
  same classic) and the questions for us. The export writes each opener as a Motivation & fit row and
  adds the classics a story answers to `Best for`.
* `scripts/tests/features/case_classics.feature` with one test per scenario in `test_case_classics.py`.

**Changed**

* The opener comes from the session, never from today's settings, so sessions recorded before this
  release keep their slides, windows, metrics and chapters.
* `references/case_rubric.md` says its times count from the start of the story, and documents the
  opener and Friday blocks. `references/case_design.md` gains an *Interview classics* section.

## Unreleased: Ennico mode for impromptu

Adds an opt-in Ennico slot to the daily impromptu set. It trains persuasion without pressure in Cliff
Ennico's shape, Ask → Fear or passion → Fix → After → Verdict, for listeners who can say no but are
not executives or account leaders.

**Added**

* `fde-coach config --set ennico_mode.enabled=true` turns it on. `ennico_mode.focus_slots`, default 1,
  sets how many of the five slots ask for the new `ennico` format. Ennico slots never take a slot that
  holds an exec listener, and they prefer a competency with an unused Ennico question in the bank.
* `references/ennico_design.md` holds the shape, the six-check rubric (Ask, Fear or passion, After,
  Story, Verdict, Wry line, 0 to 2 each) and the drills outside the coach. `question_design.md` and
  `answer_design.md` gain *Ennico slots* sections for the prompts.
* `assets/question_bank.json` gains the `ennico` framework, four Ennico constraints and 13 Ennico
  questions with coach notes, covering every competency except executive communication.
* Ennico slides show the shape at every level, a "Land the verdict" cue at 0:45 and the six checks in
  the speaker notes. The answer key keeps the exec ladder and adds the Ennico answer, validated to open
  with a question and end on a short verdict, plus the six checks to score the take.
* `scripts/tests/features/ennico_mode.feature` with one test per scenario in `test_ennico_mode.py`.

## Unreleased: Tailored closing question for Pronunciation and Legato

Ends the untimed Session Complete slide, video closing frame and YouTube description for both
reading practices with a passage-specific question that reinforces recall and prompts behaviour
change when applicable.

**Added**

* `assets/passage_questions.json`, `assets/passages.json` and `assets/pronunciation_bank.json`
  carry a tailored Unslop-clean `closing_question` for every built-in passage and fallback
  paragraph, with offline passage-aware fallbacks for user-imported books.
* `pronounce_deck.py` and `legato_deck.py` render a `CLOSING QUESTION` card at the bottom of the
  untimed Session Complete `.pptx` slide and 1920x1080 closing PNG frame, and include the question
  in YouTube metadata while keeping it hidden from `status` and `history` until recorded.

## Unreleased: Case Drill growth layer

Adds blind-spot reporting, coach move checks, delivery measures and local tracking for real
interview outcomes.

**Added**

* `fde-coach case growth` reports calibration quadrants, growth drills, scoreboard trends and
  interview readiness. `--open` writes and opens the HTML report.
* `fde-coach case real DATE --outcome advanced` and `fde-coach case real DATE --outcome declined`
  record interview outcomes in local state. Stage and note values stay out of reports.
* The Sunday review uses the top growth drill as next week's default focus and excludes Saturday
  redos from score and delivery trends.
* The scorecard records 15 transcript-backed moves, carried-fix checks and four new displayed
  delivery measures.

## Unreleased — the Unslop pass before text reaches the learner

Every skill now reviews and fixes text written for the learner before it is presented, removing
AI patterns while preserving meaning and tone. The numbered rules live in one file with stable
ids; verbatim passages, the learner's own words and literal strings are exempt, and hidden deck
or state text is never opened just to run the pass.

**Added**

- `references/unslop.md`: the 28 numbered rules, the pass procedure and the exemptions.
- `call_claude` (`scripts/fdecoach/questions.py`) embeds the rules in every headless generation
  prompt, so deck questions, exec answer-key answers, case cards, `.drawio` problem maps, coach
  scorecard feedback, pronunciation word notes and legacy paragraphs are all unslopped where they
  are written.
- Ground rule 12 in `AGENTS.md`, ground rule 11 in the umbrella `fde-impromptu-coach/SKILL.md`,
  ground rule 9 in `fde-learn/SKILL.md`, and one rule in each of the five one-practice skills
  (`skills/impromptu|pronunciation|legato|stage|case/SKILL.md`), each citing the rules file.
  Scenarios in `scripts/tests/features/unslop.feature`, tests in `scripts/tests/test_unslop.py`.
- Weekend Stage applies the pass to its authored catalogue, prep page, deck and upload text.
  Catalogue validation catches deterministic violations while exempting TED titles and credits.

## Unreleased — Case Drill, one case story a weekday

Interviews for Forward Deployed Engineer, architect and AI engineer roles judge the back-and-forth, not the
monologue. Case Drill is a new practice on the shared engine: every weekday one analytics or applied-AI case
told on camera with the story spine, defended against three hidden follow-ups. Design note:
`references/case_design.md`; scenarios in `scripts/tests/features/case.feature`.

**Added**

- `fde-coach case prep | session | daily | generate | status | history | upload`, the `/case` skill
  (`skills/case/SKILL.md`), the launchd agent `com.fdecoach.case` (weekdays at `case.time` 06:30, the redo and
  review days at `case.weekend_time` 10:00), state in `~/FDE-Impromptu/state/case.json`, pages in
  `~/FDE-Impromptu/case/`, videos in `~/Movies/FDE-Impromptu/case/`, calendar ids `fdecaseYYYYMMDD`,
  `youtube.case_playlist_id`.
- The case card and `.drawio` problem-space map (off camera): `YYYY-MM-DD_Case_card.html` and a companion
  `YYYY-MM-DD_Case_problem.drawio` (linked from the card, opened directly via `fde-coach case prep --diagram`,
  rebuilt via `--refresh` or opened automatically via `case.open_diagram_when_ready=true`). Styled in a clean
  light theme (`background="#FFFFFF"`, `grid="0"`, `page="0"`, minimal black `#111111`/`#555555` ink for high
  readability). Claude writes the diagram from the diagram rubric in `references/case_design.md`
  (`case.diagram_source`, with a verified monochrome fallback in `case_card.py` for offline runs and Friday
  stories), and `inspect_diagram_xml()` checks palette, hidden grid, bounding-box overlaps, text fit, edge
  routing and spoiler rules (with a refinement retry before presentation). The follow-ups and the interruption
  never appear on either file; phase 3 keeps the whole brief cold until recorded, and `references/case_rubric.md`
  caps reciting brief/diagram facts at 2-3 unless reframed into decisions, guardrails and trade-offs.
- The deck: intro, the story (six minutes with the seven beats in phase 1; five with the cue words and an
  interruption 90-150 s in from phase 2; three or ten minutes, cold, in phase 3), reset, three 75-second
  follow-ups (the listener's seat, a technical skeptic, people or the domain), a 30-second question back.
  YouTube chapters: Intro, Story, Follow-up 1-3, Question back.
- The cases: Claude writes each weekday case from the rubric in `case_design.md`, checked for novelty and for real
  company names; `assets/case_bank.json` (46 fictional cases in ten domains, two follow-up sets each) is the
  offline fallback. Domains follow the month (financial services, telecom, healthcare, retail; then insurance,
  manufacturing, energy, public sector; then `case.target_roles`). Friday is your story, from `case.stories` in
  local config, never sent to Claude and kept off YouTube. `--brief` targets an interview before recording.
- Weekdays only: `case.days` uses the engine's days filter, so a weekend never breaks the streak and calendar
  alerts wait on practice days only.
- `--replace` never brings the same case straight back (the engine's `content_id`, generalising the passage rule).
- The scorecard. `transcribe.py` turns the recording into words with timestamps on the Mac (mlx-whisper first,
  whisper.cpp as the fallback, `transcription.engine`; a filler-laden initial prompt keeps "um" and "uh"); Weekend
  Stage can reuse it. Metrics computed in code inside the deck's speaking windows: words per minute, fillers per
  minute, time to headline (`--headline-at M:SS` corrects a miss), longest pause, seconds per follow-up (and one
  still running when its slide ends). `fde-coach case score --self 3,4,2,3,3,4 --fix "..."` saves the blind
  self-score once; the coach's scores stay hidden until then (or `--skip-self`). The coach scores through headless
  Claude against `references/case_rubric.md` as strict JSON: per dimension a score, a quote that must be in the
  transcript, its timestamp and one sentence of feedback; the one fix; a seven-beat model answer; answers to the
  follow-ups and the interruption. `fde-coach case scorecard --open` shows it all with the metrics beside the
  last four sessions and Say it back. No transcriber: self-scores and the model answer still work, and
  `fde-coach doctor` says how to install one. The 15-minute tick retries what failed (`fde-coach case analyze`).
- The week (`case_review.py`). Saturday (`case.redo_day`): `fde-coach case redo` brings back the week's
  lowest-scoring case with its unused follow-up set, and its scorecard shows the change per dimension; the
  scheduled run offers it as a bonus. Sunday (`case.review_day`): `fde-coach case review --open` writes the review
  page (8-week trends per dimension and for the metrics in inline SVG, the recurring weak spot, your scores minus
  the coach's, the week's best story) and sets next week's single focus, shown on every intro slide (`--focus`
  sets it by hand). `fde-coach case promote DATE` keeps a story in the local library
  (`~/FDE-Impromptu/case/library.json`). Phases: `fde-coach case phase` shows the gate and what is missing
  (`--set N` overrides); the Sunday review moves a phase up when its gate is met and `case.min_weeks_per_phase`
  (4) weeks have passed.
- Calibration, safety and export. `fde-coach case human-score DATE --scores ... --by NAME [--hire yes|no]` logs a
  human's scores; the review shows agreement between you, the coach and humans (exact and within 1), and when the
  coach averages more than 0.75 above humans over 4 human-scored videos it says so and feeds them to the scoring
  prompt as calibration anchors. `case.private_names` (local config, empty by default): the scorecard flags them
  and any company-like name the brief did not contain, and they are redacted before a transcript reaches Claude.
  `fde-coach case export --since DATE` prints CSV in the Questions tab's columns (a redone case counts as asked
  twice; the next drill date follows the rating), `--stories` the Friday stories for the Stories tab; `--out FILE`
  writes it to a file instead.
- Hardening from review: the coach's scores and fix stay hidden everywhere (status, review, trends, export, the
  redo pick, the gate) until the blind self-score is saved or skipped; Friday briefs never reach Claude, a
  Saturday redo of a story included; private names are redacted from the case writer's prompt too (learner
  context, `--brief`, target role); a reply that breaks the JSON schema is a rejected attempt, never a crash or a
  stuck analysis; a failed transcription is retried; `case session --force` is scored afresh, blind again; a phase
  3 cold case keeps its company out of the `generate` output; reviewing a past week leaves today's focus and phase
  alone; Friday stories are never cold; the listener's line reads "goal: ...".
- Case card & spine refinements: unified the timing contract (`HEADLINE_BY_SECONDS = 30`, top-1% pace `0:20`)
  and scaled the seven story-spine beat budgets in `case.story_beats()` so every card and phase-1 slide sums
  exactly to `story_seconds` (6:00, 5:00, 3:00 or 10:00); scoped Execution's first decision-ready milestone to
  any timeline deadline (`case.deadline_horizon()`) instead of a hardcoded 6-week slice; replaced broad domain
  metric dumps with 3-4 case-fit metrics (1 primary outcome + 2-3 guardrails) across `assets/case_bank.json`,
  `case.py`, `case_card.py` and `case_design.md`; clarified unit denominators in bank situations and encouraged
  flagging missing data over inventing numbers; and surfaced an explicit prep-focus order (decision + 1 metric ->
  2-3 unknowns -> deadline milestone -> defer detailed architecture).

## Unreleased — practices that fit the week

A weekday case drill on top of five practices can break every streak at once. Two levers keep the
week honest. Scenarios in `scripts/tests/features/capacity.feature`.

**Added**

- `daily_enabled` (default `true`): set it to `false` and the impromptu practice runs on demand only.
  The 05:30 run builds nothing, the reminder tick never asks, and no missed-practice alert is created;
  `fde-coach session --detach` still records a day whenever you want one. The other practices keep
  their own schedules.
- A `days` setting for any daily practice in the shared engine (`practice.py`), for example
  `fde-coach config --set 'legato.days=["Mon","Wed","Fri"]'` (a range such as `"Mon-Fri"` works too).
  On other days its scheduled run builds nothing and asks nothing, the chain never offers it, and its
  calendar alerts skip them. Its streak counts practice days only (`state.practice_day_streaks`), so
  an off day never breaks it and a missed practice day still does. Without `days` nothing changes.

## Unreleased — installer deploys evals

**Fixed**

- `install.sh` now deploys `evals/` to `~/FDE-Impromptu/src`; the installed self-tests failed on
  `test_skill_evals_1_to_8_are_unchanged` because the file was missing.

## Unreleased — FDE Learn curriculum aligned with the November 2026 review

The learning track follows the *FDE curriculum review — November 2026*: keep the measurement spine, move the
hours from training models from scratch to what U.S. FDE and full-stack AI roles hire for. 66 topics and about
128 hours become 53 topics and about 114 hours (3 to 4 months at 8 hours a week). Project 1 keeps its ids and
days, so open progress carries over.

**Changed**

- **Project 1**: day 10 attributes every gain to one cause (model, grader or design) and checks the held-out
  cases for leakage; day 11's ADR cites the attribution and adds rollback triggers.
- **Project 2 · Grounding**: vectors and cosine merge into one topic; retrieval goes into versions B and C; a
  new ontology vs. vectors vs. hybrid ablation (`data/acme/ontology.json`).
- **Project 3 · Evals that run without you** (new): a calibrated LLM judge (kappa), paired comparisons
  (`lab/stats.py`), simulated customers, fault injection, OpenTelemetry traces with run provenance
  (`lab/tracing.py`), a pytest-bdd CI gate, drift alerts and a vendor eval comparison.
- **Project 4 · A production-shaped full-stack agent** (new): an MCP server with idempotent refunds, an Agent
  Skill and `AGENTS.md`, a managed runtime port, a Next.js approval console, Cedar policy and agent identity,
  a 10-attack red-team, and the capped frontier run.
- **Project 5 · Inside the model**: six decision-driving topics with executive diagrams, a one-notebook training
  overview and a build vs. tune vs. retrieve calculator.
- **Project 6 · The 6-week enterprise engagement**: discovery, a security review pack, the final ADR, a
  headline-first readout, a handover kit and a recorded 45-minute live rehearsal.
- **Rules**: quarterly platform re-checks replace "skip cloud deployment"; one capped cloud budget per project
  from project 3; provenance on every run; lab depth as its own step; a market radar at each project boundary.
- micrograd, makemore and the tiny GPT move to an unscheduled optional track at the end of `curriculum.md`.

## Unreleased — QuickTime audio recording for the audio practices

Pronunciation and legato captured straight from the AVFoundation device: no macOS audio processing, so
a quiet desk mic recorded a weak signal with the full noise floor, and any level lift brought the hiss
up with it. The learner's manual screen recordings proved the same mic sounds fine through QuickTime,
whose chain applies the system mic mode, AGC and noise suppression before the file is written.

**Added**

- `recording.audio_recorder` (default `ffmpeg`): set to `quicktime` to record the audio practices
  through QuickTime's processed chain first (the one the impromptu videos and manual screen
  recordings already use), with the raw ffmpeg capture kept as the fallback when QuickTime
  automation fails. Scenarios in `scripts/tests/features/recording.feature`.

## Unreleased — 96 new impromptu questions (house voice)

The offline question bank grows from 144 to 240: 8 new questions per competency (`-13` to `-20`), written
so the fallback stops feeling like the same few scenarios with new job titles. The 144 existing questions
are unchanged, so history ids still resolve. Daily questions are still written by Claude from the rubric;
these improve the fallback and set the house style.

**Changed**

- **A new scenario every time**: 96 different trigger → listener → tension → ask shapes, none matching an
  existing question with only the nouns changed, and none flagged by `is_duplicate` against the bank or
  each other.
- **Checked against the learner's history**: all 96 pass `is_duplicate` against the 220 questions in
  `history.json`, but a scenario-level review (grouping the history by trigger → listener → tension → ask)
  found 21 that re-skinned a past scenario. Those were rewritten; a second review against the full
  41-family catalogue of the history then caught 6 rewrites that still matched (4 history families, 2 twins
  of other new items) plus 2 close calls (DIS-20, OWN-19), and those 8 were rewritten again. Every rewrite
  keeps its id, competency, difficulty, format and audience.
- **Named settings**: 89 of 96 name an industry and a moment, across 21 industries (none in more than 8):
  ports, hospitals, schools, public agencies, utilities, airlines, factories, pharmacy chains, banks,
  newsrooms, NGOs, farms, hotels, sports clubs, law firms and more. Fictional organisations only.
- **Fewer tired motifs**: no renewal, go-live, pilot or demo; no "your account executive" listener (account
  directors, partner managers, a regional sales VP, a bid director instead); no "The customer…" openers.
- **Balanced listeners and formats**: 28 exec, 14 account leader, 18 technical peer, 23 business,
  13 interviewer; roleplay 45 of 96 (47%), with every competency getting an opinion, an explain and a
  story or pitch. Difficulty per competency 1, 2, 2, 3, 3, 4, 4, 5. Exec and account-leader items fit the
  25-second headline window.
- **Smart humour in about 1 in 4** (27): jargon taken literally, an outsider noticing an unwritten rule,
  gentle exaggeration of a familiar work moment. Never about identity, never where people were harmed;
  `crisis` and `trust_ethics` stay straight at difficulty 4–5.
- **Regression baseline re-recorded (intended)**: the E9 scenario *Impromptu questions are chosen as
  before* pins 7 days of bank picks, which change with a bigger bank. Only `impromptu` was re-recorded;
  the pinned passages and the evals digest are byte-identical (see `scripts/tests/fixtures/regression/README.md`).

## Unreleased — one reading history, passage feedback, 42 legato prompts

Pronunciation and legato no longer serve the passage you read in the other practice a few days
ago. 12 of the 16 passage-rotation evals turn green; the 4 left wait for the bigger passage bank.

**Changed**

- **One reading history** (`library.read_log`, `library.choose`): both practices read both state
  files. Never-read passages first; none within 30 days across practices or 60 sessions of the same
  practice while anything else is left; fair rotation; author variety across both practices.
  Sessions record `selection.tier`. Settings: `passages.cooldown_days`, `recent_sessions`.
- **Replace moves on**: `generate --replace` lists the old passage in `replaced` and never returns it.
- **Passage feedback**: after legato's flow tap an optional list (Too easy, Too hard, Read it
  recently, Not useful); in pronunciation the same four ride in the hard-words list as
  "Passage: …" lines. Or later: `fde-coach legato|pronounce passage --flag too-easy|too-hard|repeated|unhelpful`.
  Read recently keeps a passage out of both practices for 120 days, not useful for 365, too easy /
  too hard sends it to the back of the queue (`passages.exclude_days`, `ask_feedback`).
- **Legato flow level follows the taps**: Choppy steps down, Smooth steps up, 7 calm sessions step up,
  never up while a Choppy is among the last 3 taps (it used to climb with session count regardless).
- **42 legato response prompts** (`assets/legato_prompts.json`, 7 types × 3 levels), none repeated
  within 14 sessions (`legato.prompt_cooldown_sessions`); sessions store `response_prompt_id`.
- **No audio treatment for legato and pronunciation**: `audio_clean_preset` defaults to `none`.
- **`fde-coach migrate`** (also run by `setup`, so by install.sh): backs up the changed state files to
  `state.backup-<time>/`, names each past legato prompt, keeps the current flow level, sets the two
  audio presets to `none`. Only adds fields; safe to repeat.

## Unreleased — passage-rotation evals (test first)

Learners saw the same reading passage again and again. The logs showed why: legato and pronunciation each
remembered only their own reads, so a passage read in one practice was fresh to the other (12 of 60 reads
in the backup, 43% in the last week). These evals come first; the fix lands step by step against them.

**New**

- **`scripts/tests/features/passage_rotation.feature`** (21 scenarios) and **`test_passage_rotation.py`**:
  no near-term repeats, fair rotation, feedback honoured, state persists, bank size and coverage, content
  quality, schema validity, no audio treatment, regression. 16 are marked `@pending(<fix step>)`: red until
  that step lands, reported as a skip with the reason, and a failure once they pass so the marker comes off.
  `FDE_EVALS_STRICT=1` runs them as plain tests.
- **`scripts/tests/passage_evals.py`**: text-only checkers and an in-process driver that runs a year of
  sessions through `practice.ensure_today` in about 15 seconds.
- **`TestEvalHarness`**: every checker is proven on the learner's real logs, on known-bad selectors and on a
  reference selector built to the fix plan before it is trusted.
- **Fixtures**: a sanitised copy of the learner's legato and pronunciation history (passage ids, dates, flow
  taps; no paths, links or notes) and a regression baseline recorded before any fix.
- **Skill evals 9 and 10** (`repeated-passage`, `passage-too-easy`).

## v9 — Weekend Stage: one famous TED talk a weekend, on camera

The daily practices build fluency; nothing trained delivery against a model speaker. Weekend Stage adds a
weekly practice: study one segment of a famous TED talk off camera, then perform three takes on camera.

**New**

- **Ten talks, ten subjects, easiest to hardest** (`assets/talks.json`): Cutts, Okamoto, Treasure, Sinek, Pink,
  Rosling, Robinson, Brown, Adichie, Stevenson. Each has the move to steal, three watch-for notes, a segment,
  a Take B prompt for your own FDE material (with its listener) and a Take C twist.
- **The prep page** (`fde-coach stage prep`): TED's embedded player, the segment, three watch passes (normal, muted,
  eyes closed), the beat-sheet rules, shadowing, and Take B's prompt. Take C stays hidden until its slide.
- **Three takes on camera** (`fde-coach stage session`): Take A · Mirror, Take B · Make it yours, Take C · Pressure,
  with resets between; QuickTime records, it stops and saves by itself, and the video uploads privately with
  chapters per take and a TED credit line.
- **A weekly streak**: sessions are filed under their weekend's Saturday; the schedule runs Saturday 08:00 and
  again Sunday 08:00 (same week, never a new one); one calendar alert on Sunday evening.
- **Saved segment times** (`fde-coach stage segment --start M:SS --end M:SS`): shown on the prep page and Take A.
- **`/stage`** skill, in `link_skills.sh`, `CLAUDE_SKILLS`, AGENTS.md (ground rule 9: stage talks are links, not
  text) and the umbrella skill.
- **BDD scenarios**: `scripts/tests/features/stage.feature` (9 scenarios, one test each in `test_stage.py`).

**Changed**

- `practice.py` serves video practices (`media="video"`, recorded by `recorder.record`, uploaded as recorded)
  and weekly ones (`cadence="weekly"`); `state.weekly_streaks` and `period_start`; the calendar sync files a
  weekly practice's alert on its Sunday. Pronunciation and legato behave as before.
- `recorder.record` takes the length, file and minimum from the caller (impromptu keeps its defaults).
- A sixth launchd agent, `com.fdecoach.stage`; `uninstall.sh` removes it. `fde-coach status` shows the week streak.
- TED talks are CC BY-NC-ND 4.0: nothing is downloaded, no transcript is stored, and nothing from TED reaches an
  upload (`references/stage_design.md`).

## v8 — One slash command per practice, and AGENTS.md

The practices could only be reached through the umbrella skill, and only when it happened to be linked into
`~/.claude/skills`: install.sh linked `fde-learn` but never `fde-impromptu-coach` itself, so a clone-based install left
Claude Code unable to find any practice, and there was no `/legato`, `/pronunciation` or `/impromptu` at all.

**New**

- **One skill per practice**: `skills/impromptu`, `skills/pronunciation`, `skills/legato`. Type `/legato` (or
  `/legato status`, `/pronunciation add <word>`, `/impromptu answers` …) or just say it, misspellings included
  ("lagato", "pronounciation", "impromptue"). Each is a short router to the `fde-coach` CLI with its practice's
  rules (surprise, cold read, never write passages, run detached). `/fde-learn` takes arguments too.
- **`link_skills.sh`** links all five skills into `~/.claude/skills` (`--check` reports, `--remove` unlinks only this
  clone's links). It never overwrites a real folder and explains a clone made *inside* `~/.claude/skills`, where Claude
  Code cannot see nested skills. install.sh and uninstall.sh use it.
- **`fde-coach doctor`** reports skills Claude Code cannot find and the exact command that links them.
- **`AGENTS.md`** at the repo root: the skills and slash commands, what the learner says → skill → command, the
  ground rules every skill shares, the repo layout and how to work on it. `CLAUDE.md` imports it.
- **BDD scenarios**: `scripts/tests/features/skill_routing.feature` (14 scenarios, one test each in
  `test_skill_routing.py`): frontmatter parses, descriptions fit the listing and lead with the practice, every
  `fde-coach` command a skill names is a real command, starts are detached, nothing reveals, the installer links and
  never overwrites, the doctor reports, and the installer, doctor and AGENTS.md agree on the skill list.

**Changed**

- The umbrella skill's description now names the three practices first and points to the one-practice skills.
- `PyYAML` joins `requirements.txt` (the frontmatter checks).

## v7 — Exec slots and the exec answer key

Feedback from a senior architect: technical answers land with technical peers, but executives and account leaders
need what has to happen (or has happened) and an offer to go into detail. This release trains exactly that, and shows
the correct response after every session.

**New**

- **Every question names its listener.** `audience` (`exec`, `account_leader`, `technical_peer`, `business`,
  `interviewer`), `listener` and `cares`, shown on the slide: *TO CFO · cares about return on the money spent*. The
  question bank is annotated (144 questions, 12 new ones where your own account leader is the listener).
- **Exec slots** (`exec_mode`). Two of the five slots each day (`focus_slots`) get an executive or account-leader
  listener (`focus_audiences`), in the Claude-written set and the offline bank alike; Claude's question for the wrong
  listener is rejected. Exec slides get a 25-second **headline window**, the exec shape on screen at every level, an
  "Offer, then stop" cue, and a **reply slide**: "Thanks, that's all I needed." (10 s), "What's the biggest risk?"
  (20 s) or "What do you need from me?" (15 s). Session length, chapters and prompts follow the real timeline.
- **Exec answer key** (`answer_key`, `fde-coach answers`). After recording, Claude writes a model answer for every
  question (`references/answer_design.md`): one-breath headline, the 25-second exec answer tagged by move, the detail
  to offer, the trap, and the answer to the listener's reply. Validated, retried once, rendered as one page per day
  that opens when the practice chain ends, with a **Say it back** drill. Offline it opens with a fill-in exec shape
  and the tick fills in the model answers later. `answers --index` collects every one-breath line.
- **BDD scenarios**: `scripts/tests/features/exec_mode.feature` and `answer_key.feature`, one Given/When/Then test
  per scenario in `test_exec_mode.py`, and a check that the two never drift apart.

**Changed**

- `deck.session_seconds` takes the session (an int still means plain 60-second questions); `deck.timeline` lists
  every slide's length. The YouTube description names exec slides and their reply.
- The closing slide points to the answer key. `status` shows exec slides and the answer key.

## v6 — Learning repo: tracking files move into .learn/

**Changed**

- The coach's tracking files (`TODAY.md`, `progress.json`, `later.md`) now live in `.learn/` inside the track
  folder instead of at its root, so the public repo shows only content: the README with its progress table, the
  topic folders, `data/` and the notebook scaffolding. The coach migrates the old root-level files into `.learn/`
  automatically on first touch after the upgrade; links inside `TODAY.md` now point one level up (`../`) to the
  topic folders. Nothing else changes: the files stay committed and pushed as the track's public memory.

## v5 — FDE Learn: articles as finish lines, a realistic pace, a stronger-model check

**New**

- **An article ends every project.** Six new topics, one at the end of each project: about 300 words written
  from memory first (no notes, no AI: the test of understanding), then 800 to 1,500 words with your real numbers,
  published on rajc.work from a Hugo-ready `article.md` starter. Ship with `fde-coach learn done --article <link>`;
  the link must be live on your site (`learn.article_site`, default `rajc.work`), and an article cannot ship
  partial. Each article topic teaches one Technical Writing One lesson.
- **Realistic pace.** Every topic now carries a time estimate calculated from its content (resource minutes × 1.5,
  minutes per build step by artifact, set-up, new maths, explaining) and gets the mornings it needs: one to three.
  80 minutes a morning, 6 mornings a week = 8 hours a week. The track is about 128 hours: 16 to 21 weeks, plan on
  4 to 5 months. A topic stays open across its mornings (TODAY.md shows "morning 2 of 2"), the evening nudge comes
  only on its last morning, a missed topic returns with half the mornings, and streaks count every morning of a
  shipped topic.
- **`fde-coach learn next`**: finished early? Drop the next topic now. The 15-minute tick never does this on its own.
- **Professional YouTube details for every topic video.** When you ship with `--video`, the coach writes the topic's
  `video/` folder and sets on your video: the title ("Day 7 · Why 30 test cases can lie: error bars | FDE First
  Principles"), a description built from what the video says (your three "In my words" answers, what surprised
  you, the maths, the free resources, your GitHub folder, the previous video, the open-source coach repo and
  rajc.work) and a 1280×720 thumbnail in the impromptu title card's minimalist blue look (topic title, project,
  streak card, track progress bar). Only the snippet and thumbnail change, never the privacy; offline or
  disconnected updates are retried by the tick and `learn sync`. `fde-coach learn video` prepares them before you
  upload, or refreshes a shipped video. The topic README shows the same card. Optional
  `youtube.learn_playlist_id`; `learn.youtube_update=false` turns it off.
- The article starters link the coach's repository under "Explore the project".
- **Final run with a stronger model** (project 6, step 7): the same test set on a bigger local model (free) or a
  paid model behind any OpenAI-compatible API. Cap first, a cost estimate before the run, a free dry run against
  your own Ollama, cached answers, a call limit against runaway loops, and paired differences to decide whether the
  stronger model is really better. `lab/llm.py` gains `use()`, the API path (`.env`: `LLM_BASE_URL`,
  `LLM_API_KEY`) and `api_usage()`. The final ADR template has rows for both models.
- **A bigger test set.** Day 3 asks for 50+ reviewed cases (minimum 30): 10 hard ones by hand, 40 drafted by your
  local model and reviewed by hand (`"reviewed": false` until you do). Day 7 shows the ± range for 30, 50, 100 and
  your own set.
- **`scripts/tools/build_curriculum.py`** recalculates every estimate and renders `fde-learn/references/
  curriculum.md` (pace, method, rules, per-project hours); the tests fail if either file is out of date.

**Changed**

- Day 1 is now "One model call: tokens, time and randomness" (same folder, same work).
- 66 topics (59 + 6 articles + the final run); project 6's later topics moved one step (starter `p6-07` →
  `p6-08`). Notebook titles follow the new day numbers.
- Own-data reruns (your communication agent, your notes) are suggested as private parking items, never in the
  public repo.
- 8 new learn tests (multi-morning drops, the article finish line, `learn next`, streaks, article checks, video
  details before and after shipping, the YouTube switch, the description) and a stricter curriculum check.

## v4 — FDE Learn: a daily first-principles learning track

**New**

- **`fde-learn` skill** (new folder next to `fde-impromptu-coach/`; `install.sh` links it into
  `~/.claude/skills`). One topic a day, no menus, hints instead of answers, explain-back in your own words,
  two takes for the video, ideas parked in `later.md`.
- **`fde-coach learn`**: `init`, `drop`, `today`, `done`, `status`, `pause`, `resume`, `sync`. State lives in
  your public learning repo (`fde-first-principles/progress.json`, `TODAY.md`, one folder per topic with a
  journal README and the embedded YouTube video). Only the files the coach writes are committed at the drop;
  `done` commits the track folder after a secret and file-size check, then pushes (failed pushes are retried).
- **Schedule**: a 05:50 `com.fdecoach.learn` agent, catch-up by the 15-minute reminder agent, Sundays off.
  The deadline is the next drop; missed topics return at minimum scope (never skipped); partial work ships
  labelled partial.
- **Google Calendar**: a 06:00 event with the whole task, a 21:00 "not shipped yet" event (alerts 18:00 and
  21:00) deleted when you ship, and tomorrow's event created as soon as you ship. Same OAuth as before.
- **Curriculum**: 59 topics in 6 projects (`assets/learning_path.json`), 50 starter notebooks with TODO cells
  and self-checks, the fictional Acme Fibre dataset and small `lab/` helpers (`assets/learn_starters/`).
  Every starter notebook was run end to end with reference solutions against a simulated Ollama.
- 7 new tests (`scripts/tests/test_learn.py`): full drop → ship → miss → partial → rest-day cycle against a
  local git remote, secret scan, push retry, missed-drop catch-up, launchd agent, curriculum integrity.

## v3 — Legato practice and human-written passages

**New**

- **Legato practice** (06:00, own streak, about 5 minutes, audio only): breath & hum,
  a linking drill from the day's passage (*turn it off → tur-ni-toff*), three reads
  (phrase map with `/` breath marks and underlined joins, intoned, spoken clean), and a
  45-second impromptu response to the author. Flow level 1–3 adapts to a
  Choppy / Smooth tap. `fde-coach legato session|status|history|generate|upload`.
- **Passage library**: 56 verbatim paragraphs from 34 public-domain works by 29
  writers (Standard Ebooks / Project Gutenberg), each credited with a link on the
  slides and in the video description. `fde-coach library list|show|import-gutenberg|import-file|remove`.
  `scripts/tools/build_passage_library.py verify` re-checks every passage against its source.
- **Pronunciation uses real passages by default**: chosen to contain your due words,
  with hand-written coach notes; Claude only marks up words without notes and never
  writes text. The AI-written paragraph is still available:
  `config --set pronunciation.paragraph_source=claude`.
- One "Start now" can run all three: FDE → pronunciation → legato.

**Fixed**

- The "Pronunciation practice next?" prompt after the FDE session never appeared.
- `uninstall.sh` left the 05:45 pronunciation agent running.
- `calendar-sync --clear` (and turning alerts off) left pronunciation alerts behind.
- Pending pronunciation uploads were never shown or retried automatically.
- YouTube playlist adds always failed (NameError).
- `pronounce history` revealed today's paragraph before recording; `pronounce status` printed an empty date.
- The warm-up slide's instruction overlapped the timer label.

**Internals**

- `fdecoach/practice.py`: one engine for the audio practices (build, record, video,
  upload, calendar, status); `pronounce_session` keeps its public API.
- 84 tests (26 new), passing on Python 3.9 and 3.13.
