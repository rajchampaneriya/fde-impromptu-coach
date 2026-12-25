---
description: "Release history for FDE Impromptu Coach"
---

# Changelog

Each heading has the date of the change. A heading with a version number starts a release, and the release holds every
change from there down to the next version heading. GitHub has releases from v10.0.0 on.

## 2026-12-25: a draw.io diagram in place of Mermaid

**Changed**

- The README shows how Claude writes and code checks each item with `claude-writes-code-checks.png`, exported from
  `claude-writes-code-checks.drawio`. It replaces a Mermaid block and matches the style of the architecture diagram.

## v10.0.0, 2026-12-24: releases and packages

This is the first release on GitHub. It holds every change since v9.

**Added**

- **Releases.** Pushing a tag such as `v10.0.0` runs `.github/workflows/release.yml`. It runs the tests on Linux with
  Python 3.9, then publishes `fde-impromptu-coach-10.0.0.tar.gz`, `SHA256SUMS` and the notes from this file on the
  releases page. The bundle holds the whole repo, so `install.sh` works from the unpacked folder.
- **A package.** The same two files go to GitHub Packages as `ghcr.io/rajchampaneriya/fde-impromptu-coach`, tagged
  with the version and `latest`. It is not a container image. `oras pull` downloads it.
- **A check before anything is published.** `scripts/tools/release.py check` refuses a tag that differs from the version
  in the code, or a change in this file above the version heading. The workflow also refuses a tag that is not on
  `main`. `releases.feature` has the scenarios.
- `make bundle` builds the same files in `dist/` from the last commit.

**Changed**

- `fde-coach --help` and the installer print version 10.0.0. They printed 1.0.0 in every version until now.

## 2026-12-24: plain text, 168 more passages and safer state files

This change applies the Unslop rules to the repo's own text. It also brings in pull request #8 from 2026-11-05, which
was merged into another branch and never reached `main`.

**Added**

- **How it is built.** The README explains what Claude writes and what the code checks, how the passages are copied,
  and how the tests, the evals and the state files work.
- **A code map for agents.** `AGENTS.md` has *Where to find X*, which names every module by its job, and *Runtime
  prompts*, which lists the `references/` files that Claude gets. It also has checklists for adding a skill and a
  practice.
- **One-command checks.** `make test` runs the suite once and keeps the full output in `.test-output.log`.
  `make test-one T=stage` runs one module, `make py39` uses Python 3.9, and `make sandbox ARGS='stage status --json'`
  runs one command in a temporary dry-run home (`scripts/tools/sandbox.sh`).
- **Docs that match the data.** `agent_navigation.feature` fails when the map misses a module, when a doc counts
  skills or agents, when a size in a doc differs from the data, or when `uninstall.sh` misses an agent.
- **168 more reading passages.** The library has 224 passages from 155 works by 108 writers. Two reads a day bring the
  first repeat on day 113. Before, 56 passages lasted 28 days. The new ones come from Gandhi, the *Kural*, Epictetus,
  Darwin, George Eliot, Tolstoy and others. Each has five target words, focus sounds, an intonation label and a
  closing question. Every passage is verbatim, and `build_passage_library.py verify` checks all 224 against their
  sources.
- `fde-coach library show ID` also prints the focus sounds, the intonation, a level for long words and the practices
  that a passage is for.
- **A private background for FDE Learn.** `fde-coach learn today --json` returns `learner_context` from your local
  config, so the agent can choose the examples and the level of the maths. The public learning repo never gets it.

**Changed**

- **State files.** The coach reads a JSON file up to four times before it reports a problem. It used to rename a
  history after one failed read and start an empty one without telling you. Now an unreadable file stops the command
  and stays where it is. A file counts as damaged only when two reads in a row return the same broken content. The
  coach then keeps it as `history.json.corrupt-<date>-<time>`, sends a notification and starts a new file.
  `fde-coach doctor` lists these files, and troubleshooting explains how to restore one.
- **Settings and imported passages.** `fde-coach library import-gutenberg` no longer saves over a library file that it
  cannot read. When `config.json` has a typing mistake, `fde-coach config --set` names the file and the line.
- The tests that draw video frames skip when macOS's Apple Symbols font is missing. Before, they failed on Linux.
- Eleven passages are for pronunciation only, because their words link too rarely for legato. Eight of them were in
  the library before.
- The four evals that waited for a bigger library now pass, so the suite no longer skips them. The `@pending` marker
  and the `FDE_EVALS_STRICT` switch are gone.
- Troubleshooting lists every `FDE_COACH_*` switch.
- The READMEs, `AGENTS.md`, the skills, the references, this file, the specs, the test scenarios, the learning
  starters and the text in the assets, slides, pages, dialogs and prompts use plain sentences. Our own text has no em
  dashes, curly quotes or emojis, and no arrows between words. Verbatim book passages, TED titles, code and legato's
  pitch marks are unchanged.
- `references/unslop.md` uses the stable rule ids 3 to 33. The earlier copy had renumbered the rules from 1 to 28. The
  test now accepts the gap that a removed rule leaves.
- `architecture.drawio` and `architecture.png` show the four steps of a practice, FDE Learn and the online services,
  in black ink on white as ground rule 11 asks.
- **Regression baseline.** The question bank now has straight quotes, so the impromptu part was recorded again. The
  questions are the same. One pinned passage, *douglass-twelve*, has a third focus sound.

**Removed**

- The learner's background is no longer in `fde-learn/SKILL.md`. It belongs in `learner_context` in your local config.
- The PDF copy of the Case Drill plan. `spec/case/` keeps the Markdown version.

**Fixed**

- `link_skills.sh --remove` works when it runs through a linked skill folder. The guide told you to run
  `~/.claude/skills/fde-impromptu-coach/uninstall.sh`, which left 12 of the 14 skill links behind.
- When the last recording attempt fails, the dialog no longer offers **Try again**. That button did nothing.
- The Case Drill problem map no longer cuts off the box with today's fix and the week's focus.
- The phrase-map slides of pronunciation and legato printed the timer label over the legend. The legend now has that
  place to itself.
- The growth report and the Sunday review printed code names such as `insufficient_human_data` and a target of 80.0
  beside a rate of 0.0%. They now say "not enough human scores" and 80.0%.
- **Marked passages on slides and video frames.** Legato's phrase-map frame cut off linked words at the right edge and
  showed an empty box for every tie. A marked passage could cover the legend on its slide, and a long credit ran past
  the margin of the closing frame. Now each line fits, ties and arrows come from Apple Symbols, and a breath mark
  stays on the line of its word. `video_frames.feature` has the scenarios.
- The linking drill cuts a run of more than five linked words, so the last phrase no longer prints over the line below
  it.
- The closing slide said "public domain" for every imported file. It now says "provided by you" when the text is
  yours.
- Legato marked a breath after "Mrs." and the other titles that end in a full stop, so the learner paused before the
  name. The mark is gone.
- One growth drill told the learner to name "the resistor". It now says "the skeptic".
- The FDE Learn starters and `learning_path.json` point to the right projects and steps after the November reorder.
  The skill's budget rule matches the curriculum: one capped cloud budget per project from project 3. The generated
  track README no longer names a time zone.
- The docs match the code. The question bank has 253 questions, `install.sh` installs seven launchd agents and a Case
  Drill recording takes about 12 minutes. The privacy section says that the Case Drill scorecard sends your transcript
  and your positioning line to Claude. The docs also said that audio never leaves the Mac, but the recordings go to
  YouTube as private videos.

## 2026-12-14: QuickTime audio recording only

- Pronunciation and legato record through QuickTime Player and no longer fall back to FFmpeg. Select the microphone in
  QuickTime Player. The old recorder and device settings (`recording.audio_recorder`, `audio_device`) no longer apply.
  FFmpeg still builds the videos from saved recordings.

## 2026-12-09: GitHub Copilot support

All seven skills now work in GitHub Copilot as well as Claude Code.

**Added**

- `fde-impromptu-coach/link_skills.sh` links, checks and removes all seven skills in both `~/.copilot/skills` and
  `~/.claude/skills`. `COPILOT_SKILLS_DIR` overrides the GitHub Copilot folder for tests.
- `fde-coach doctor` has a *GitHub Copilot skills* line beside *Claude Code skills*. It uses
  `config.copilot_skills_dir()` and `config.missing_copilot_skills()`.
- A scenario in `skill_routing.feature` covers linking, `--check`, the doctor and `--remove` for GitHub Copilot.

**Changed**

- The `SKILL.md` files, `AGENTS.md`, `README.md`, `install.sh`, `uninstall.sh` and `references/troubleshooting.md` cover
  both agents. Skills point to the installed copy of the references under `~/FDE-Impromptu/src/`, and they still work when
  an agent does not fill in `$ARGUMENTS`.

## 2026-12-09: interview classics in Case Drill

Case Drill now practises ten common interview questions, with no practice or streak of their own. Each answer reads from
four assets: a positioning line, an index of stories with numbers, evidence of how the learner grows, and a reason for the
target company.

**Added**

- `assets/opener_bank.json` has the ten probe cards, each with wordings, the shape of a top answer, the trap and the
  assets it reads from. `case_classics.validate_opener_bank()` refuses a missing field, a wrong slot or text that fails
  Unslop. The new module `case_classics.py` has the bank, rotation, coverage, self read-back and time to first claim.
- From Monday to Thursday one classic opens the case on its own slide after the intro. It stays hidden until then. The
  receiver gets more senior with the phase (a recruiter, a hiring manager, then a VP and a Chief Architect), and the time
  is 90, 75 or 60 seconds. The first opener of a week is classic 1. The others rotate by the export's next-drill dates, in
  new wordings. A Saturday redo repeats the day's classic in a new wording. The settings are `case.opener.enabled`,
  `case.opener.days` and `case.opener.seconds`.
- `fde-coach case generate --classic N` swaps today's opener, or reframes Friday's story with 6 or 7, and keeps the case.
  It refuses classic 10, which is the Friday question back.
- Friday's story answers classic 6 or 7, whichever the story library covers less. Its question back is the interviewer's
  "Do you have any questions for us?".
- `fde-coach case score --opener N` saves a blind opener score, apart from the six dimensions. It refuses once the coach's
  scores are visible. The coach returns an `opener` block with a score, a verbatim quote, four moves, the trap check and a
  model answer of at most 60 words.
- On classics 2 and 9 the coach compares the answer with the learner's own growth data (`calibrated_self`, `self_check`).
  Both stay empty until four sessions have blind scores. On classics 1, 4, 5 and 8 it checks the answer against
  `case.positioning`. A move quote that is not in the transcript counts as missing and never causes a second attempt.
- A Friday story also returns `probes` (the classics it can answer), `questions_for_us` and `question_back_kind`.
  `fde-coach case promote` keeps the probes.
- The growth report and the Sunday review show story coverage, the rotation and seven opener measures. Readiness adds the
  14-day opener average before each real interview. Scorecards show the opener, the questions for us, and a flag when more
  than 40% of the four-word phrases repeat the last answer to the same classic. The export writes each opener as a
  Motivation & fit row and adds the classics that a story answers to `Best for`.
- `case_classics.feature` has one test per scenario in `test_case_classics.py`.

**Changed**

- The opener comes from the session, never from today's settings. Sessions recorded before this change keep their slides,
  windows, metrics and chapters.
- `references/case_rubric.md` says that its times count from the start of the story, and documents the opener and Friday
  blocks. `references/case_design.md` has an *Interview classics* section.

## 2026-12-09: Ennico mode for impromptu

Ennico mode adds an optional slot to the daily impromptu set. It trains persuasion without pressure in Cliff Ennico's
order: Ask, Fear or passion, Fix, After, Verdict. Its listeners can say no but are not executives or account leaders.

**Added**

- `fde-coach config --set ennico_mode.enabled=true` turns it on. `ennico_mode.focus_slots` (default 1) sets how many of the
  five slots ask for the new `ennico` format. An Ennico slot never takes a slot with an exec listener, and it prefers a
  competency with an unused Ennico question in the bank.
- `references/ennico_design.md` has the shape, the six-check rubric (Ask, Fear or passion, After, Story, Verdict, Wry
  line, 0 to 2 each) and the drills outside the coach. `question_design.md` and `answer_design.md` have *Ennico slots*
  sections for the prompts.
- `assets/question_bank.json` has the `ennico` framework, four Ennico constraints and 13 Ennico questions with coach
  notes. They cover every competency except executive communication.
- Ennico slides show the shape at every level, a "Land the verdict" cue at 0:45 and the six checks in the speaker notes.
  The answer key keeps the exec answer and adds the Ennico answer. A validator checks that it opens with a question and
  ends on a short verdict.
- `ennico_mode.feature` has one test per scenario in `test_ennico_mode.py`.

## 2026-12-05: a closing question for pronunciation and legato

Both reading practices now end on a question about the passage. It appears on the untimed Session Complete slide, in the
last video frame and in the YouTube description. It helps the learner remember the passage and, where it fits, asks what
they will do differently.

**Added**

- `assets/passage_questions.json`, `assets/passages.json` and `assets/pronunciation_bank.json` have a `closing_question`
  for every built-in passage and fallback paragraph. Each one passes the Unslop checks. Imported books get a question
  built from the passage's author and work, which also works offline.
- `pronounce_deck.py` and `legato_deck.py` draw a `CLOSING QUESTION` card at the bottom of the Session Complete slide and
  of the 1920×1080 closing frame. `status` and `history` hide the question until the session is recorded.

## 2026-12-05: Case Drill growth reports

Case Drill now reports blind spots, checks the coach's moves, measures delivery and tracks real interview outcomes.

**Added**

- `fde-coach case growth` reports calibration quadrants, growth drills, scoreboard trends and interview readiness.
  `--open` writes and opens the HTML report.
- `fde-coach case real DATE --outcome advanced` and `--outcome declined` record interview outcomes in local state. Stage
  and note values stay out of reports.
- The Sunday review uses the top growth drill as next week's default focus. It leaves Saturday redos out of score and
  delivery trends.
- The scorecard records 15 moves with transcript quotes, checks the carried fix and shows four new delivery measures.

## 2026-12-03: the Unslop pass

Every skill now reviews the text it writes for the learner before showing it, and removes AI writing patterns. The rules
live in one file. Verbatim passages, the learner's own words and literal strings are exempt. A skill never opens hidden
deck or state text to run the pass.

**Added**

- `references/unslop.md` has the 28 rules, the pass procedure and the exemptions.
- `call_claude` in `scripts/fdecoach/questions.py` embeds the rules in every headless prompt. That covers deck questions,
  answer-key answers, case cards, `.drawio` problem maps, scorecard feedback, pronunciation word notes and the legacy
  paragraphs.
- `AGENTS.md`, the umbrella skill, `fde-learn` and the five one-practice skills each have a rule that cites the file. The
  scenarios are in `unslop.feature` and the tests in `test_unslop.py`.
- Weekend Stage applies the pass to its catalogue, prep page, deck and upload text. The catalogue validator catches the
  violations that code can detect, and exempts TED titles and credits.

## 2026-12-03: Case Drill

Case Drill is a new practice on the shared engine. Every weekday the learner tells one analytics or applied-AI case on
camera with the story spine and defends it against three hidden follow-ups. The design note is
`references/case_design.md`, and the scenarios are in `case.feature`.

**The practice**

- The commands are `fde-coach case prep`, `session`, `daily`, `generate`, `status`, `history` and `upload`. The `/case`
  skill is in `skills/case/SKILL.md`. The launchd agent `com.fdecoach.case` runs on weekdays at `case.time` 06:30, and on
  the redo and review days at `case.weekend_time` 10:00. State is in `~/FDE-Impromptu/state/case.json`, pages are in
  `~/FDE-Impromptu/case/` and videos are in `~/Movies/FDE-Impromptu/case/`. Calendar ids are `fdecaseYYYYMMDD`.
- The case card (`YYYY-MM-DD_Case_card.html`) links to a problem map (`YYYY-MM-DD_Case_problem.drawio`). `--diagram` opens
  the map and `--refresh` rebuilds it. `case.open_diagram_when_ready=true` opens it at the daily run. The map uses a light
  theme with no grid and black ink. Claude draws it from the diagram rubric (`case.diagram_source`), and `case_card.py` has
  a built-in version for offline runs and Friday stories. `inspect_diagram_xml()` checks the palette, the hidden grid,
  overlaps, text fit, edge routing and spoilers, and asks for one correction. The follow-ups and the interruption never
  appear on the card or the map. In phase 3 the whole brief stays hidden until it is recorded.
- The deck has an intro, the story, a reset, three 75-second follow-ups (the listener's seat, a technical skeptic, people
  or the domain) and a 30-second question back. The story lasts six minutes with the seven beats in phase 1. In phase 2 it
  lasts five minutes with the cue words, and an interruption comes 90 to 150 seconds in. In phase 3 it lasts three or ten
  minutes.
- Claude writes each weekday case from the rubric in `case_design.md`. The coach checks it for novelty and for real company
  names. `assets/case_bank.json` is the offline fallback, with 46 fictional cases in ten domains and two sets of
  follow-ups each. The domains follow the month: financial services, telecom, healthcare and retail, then insurance,
  manufacturing, energy and the public sector, then `case.target_roles`. Friday is the learner's own story from
  `case.stories` in local config. The brief is never sent to Claude and stays off YouTube. `--brief` targets an interview
  before recording.
- `case.days` uses the engine's days filter, so a weekend never breaks the streak, and calendar alerts come on practice
  days only. `--replace` never brings the same case straight back (the engine's `content_id`).

**The scorecard**

- `transcribe.py` turns the recording into words with timestamps on the Mac. It uses mlx-whisper first and whisper.cpp as
  the fallback (`transcription.engine`). A prompt full of fillers keeps "um" and "uh". Weekend Stage can reuse it.
- Code computes the metrics inside the deck's speaking windows: words per minute, fillers per minute, time to headline
  (`--headline-at M:SS` corrects a miss), longest pause, seconds per follow-up, and any answer still running when its
  slide ends.
- `fde-coach case score --self 3,4,2,3,3,4 --fix "..."` saves the blind self-score once. The coach's scores stay hidden
  until then, or until `--skip-self`. The coach scores through headless Claude against `references/case_rubric.md` as
  strict JSON. Each dimension has a score, a quote that must be in the transcript, its timestamp and one sentence of
  feedback. The reply also has one fix, a seven-beat model answer and answers to the follow-ups and the interruption.
- `fde-coach case scorecard --open` shows it all beside the last four sessions, with Say it back. Without a transcriber,
  self-scores and the model answer still work, and `fde-coach doctor` says how to install one. The 15-minute tick tries
  failed steps again (`fde-coach case analyze`).

**The week** (`case_review.py`)

- On Saturday (`case.redo_day`), `fde-coach case redo` brings back the week's lowest-scoring case with its unused set of
  follow-ups. The scorecard shows the change per dimension.
- On Sunday (`case.review_day`), `fde-coach case review --open` writes the review page. It has 8-week trends per dimension
  and per metric as inline SVG, the recurring weak spot, the learner's scores minus the coach's and the week's best story.
  It sets next week's focus, which shows on every intro slide, and `--focus` sets it by hand. `fde-coach case promote DATE`
  keeps a story in the local library (`~/FDE-Impromptu/case/library.json`).
- `fde-coach case phase` shows the gate and what is missing, and `--set N` overrides it. The Sunday review moves a phase up
  when its gate is met and `case.min_weeks_per_phase` (4) weeks have passed.

**Calibration, safety and export**

- `fde-coach case human-score DATE --scores ... --by NAME [--hire yes|no]` logs a human's scores. The review shows how often
  the learner, the coach and humans agree, exactly and within 1. When the coach averages more than 0.75 above humans over 4
  human-scored videos, the review says so and gives those videos to the scoring prompt as calibration anchors.
- `case.private_names` is in local config and empty by default. The scorecard flags these names, and any company-like name
  that the brief did not contain. The coach removes them before a transcript reaches Claude.
- `fde-coach case export --since DATE` prints CSV in the columns of the Questions tab. A redone case counts as asked twice,
  and the next drill date follows the rating. `--stories` prints the Friday stories for the Stories tab, and `--out FILE`
  writes a file.

**Fixes from the review**

- The coach's scores and fix stay hidden in the status, the review, the trends, the export, the redo pick and the gate until
  the blind self-score is saved or skipped.
- Friday briefs never reach Claude, including in a Saturday redo of a story. Private names are also removed from the case
  writer's prompt (learner context, `--brief`, target role).
- A reply that breaks the JSON schema is a rejected attempt and never a crash. A failed transcription is tried again.
  `case session --force` is scored again, and blind again. In phase 3, `generate` does not print the company.
- Reviewing a past week leaves today's focus and phase alone.
- The headline deadline has one constant (`HEADLINE_BY_SECONDS = 30`, with a top-1% pace of `0:20`). `case.story_beats()`
  scales the seven beats so every card and slide adds up to `story_seconds`. `case.deadline_horizon()` scopes the first
  milestone to the case's own deadline instead of a fixed 6 weeks. Each case has 3 or 4 metrics of its own (one primary
  outcome and 2 or 3 guardrails), and the bank states units and denominators.

## 2026-12-03: practice days

A weekday case drill on top of five practices can break every streak at once. Two settings reduce the load. The scenarios
are in `capacity.feature`.

**Added**

- `daily_enabled` (default `true`). When it is `false`, impromptu runs on demand only. The 05:30 run builds nothing, the
  reminder tick never asks, and no missed-practice alert is created. `fde-coach session --detach` still records a day. The
  other practices keep their schedules.
- `days` for any daily practice in the shared engine (`practice.py`), for example
  `fde-coach config --set 'legato.days=["Mon","Wed","Fri"]'`. A range such as `"Mon-Fri"` works too. On other days the
  scheduled run builds and asks nothing, the previous practice does not offer it, and its calendar alerts skip the day. Its
  streak counts practice days only (`state.practice_day_streaks`). Without `days` nothing changes.

## 2026-11-15: the installer deploys the evals

- `install.sh` copies `evals/` to `~/FDE-Impromptu/src`. Without it, the installed self-tests failed on
  `test_skill_evals_1_to_8_are_unchanged`.

## 2026-11-14: FDE Learn curriculum after the November 2026 review

The track keeps the measurement projects and moves the hours from training models from scratch to the skills that U.S. FDE
and full-stack AI roles hire for. It goes from 66 topics and about 128 hours to 53 topics and about 114 hours, or 3 to 4
months at 8 hours a week. Project 1 keeps its ids and days, so open progress carries over.

**Changed**

- **Project 1.** Day 10 attributes every gain to one cause (model, grader or design) and checks the held-out cases for
  leakage. Day 11's ADR cites that and adds rollback triggers.
- **Project 2, Grounding.** Vectors and cosine merge into one topic. Retrieval goes into versions B and C. A new ablation
  compares the ontology, the vectors and both (`data/acme/ontology.json`).
- **Project 3, Evals that run without you.** This project is new. It has a calibrated LLM judge (kappa), paired comparisons
  (`lab/stats.py`), simulated customers, fault injection, OpenTelemetry traces with run provenance (`lab/tracing.py`), a
  pytest-bdd CI gate, drift alerts and a vendor eval comparison.
- **Project 4, A production-shaped full-stack agent.** This project is new. It has an MCP server with idempotent refunds, an
  Agent Skill and `AGENTS.md`, a managed runtime port, a Next.js approval console, Cedar policy and agent identity, a
  10-attack red-team and the capped frontier run.
- **Project 5, Inside the model.** Six topics that affect decisions come with executive diagrams, a one-notebook overview of
  training and a calculator for build, tune or retrieve.
- **Project 6, The 6-week enterprise engagement.** It has discovery, a security review pack, the final ADR, a
  headline-first readout, a handover kit and a recorded 45-minute live rehearsal.
- **Rules.** Quarterly platform checks replace "skip cloud deployment". Each project from project 3 has one capped cloud
  budget. Every run records its provenance. Lab work beyond a topic is its own step. Each project boundary has a market
  review.
- micrograd, makemore and the tiny GPT move to an unscheduled optional track at the end of `curriculum.md`.

## 2026-11-10: QuickTime as an option for the audio practices

Pronunciation and legato used to capture the raw AVFoundation device. A quiet desk microphone recorded a weak signal with
its full noise, and raising the level raised the hiss too. The same microphone sounded fine in QuickTime, which applies the
system mic mode, automatic gain and noise suppression first.

- `recording.audio_recorder` (default `ffmpeg`) could be set to `quicktime`. The FFmpeg capture stayed as the fallback. The
  change of 2026-12-14 removed this setting and made QuickTime the only recorder.

## 2026-11-08: 96 new impromptu questions

The offline question bank grew from 144 to 240 questions, with 8 new ones per competency (`-13` to `-20`). The fallback had
started to feel like a few scenarios with new job titles. The 144 existing questions did not change, so history ids still
work. Claude still writes the daily questions from the rubric.

**Changed**

- **Scenarios.** The 96 questions have different combinations of trigger, listener, tension and ask. `is_duplicate` flags
  none of them against the bank or each other.
- **The learner's history.** All 96 pass `is_duplicate` against the 220 questions in `history.json`. A review by scenario
  found 21 that repeated a past scenario in new words, and those were rewritten. A second review against all 41 scenario
  groups of the history found 6 rewrites that still matched and 2 close calls (DIS-20, OWN-19), and those were rewritten
  again. Every rewrite keeps its id, competency, difficulty, format and audience.
- **Settings.** 89 of the 96 name an industry and a moment. They cover 21 industries with none in more than 8, such as
  ports, hospitals, schools, utilities, airlines, factories, banks, newsrooms, farms and law firms. All organisations are
  fictional.
- **Overused ideas.** None is about a renewal, a go-live, a pilot or a demo. None opens with "The customer...". The
  account-leader listeners are account directors, partner managers, a regional sales VP and a bid director.
- **Balance.** There are 28 exec, 14 account leader, 18 technical peer, 23 business and 13 interviewer listeners. 45 of the
  96 are roleplays (47%), and every competency has an opinion, an explain and a story or pitch. The difficulties per
  competency are 1, 2, 2, 3, 3, 4, 4 and 5. Exec and account-leader questions fit the 25-second headline window.
- **Humour.** 27 questions use it: jargon taken literally, an outsider who notices an unwritten rule, or a mild
  exaggeration of a familiar moment at work. It is never about identity or about people who were harmed. `crisis` and
  `trust_ethics` stay serious at difficulty 4 and 5.
- **Regression baseline.** The scenario *Impromptu questions are chosen as before* pins 7 days of bank picks, which change
  with a bigger bank. Only `impromptu` was recorded again. The pinned passages and the evals digest are byte-identical (see
  `scripts/tests/fixtures/regression/README.md`).

## 2026-11-07: one reading history, passage feedback and 42 legato prompts

Pronunciation and legato no longer serve a passage that the learner read in the other practice a few days ago. 12 of the 16
pending passage-rotation evals now pass. The other 4 wait for a bigger passage bank.

**Changed**

- **One reading history** (`library.read_log`, `library.choose`). Both practices read both state files. Passages the learner
  has never read come first. After that a passage waits 30 days across practices and 60 sessions of the same practice, while
  anything else is left. The rotation is fair and varies the authors across both practices. Sessions record
  `selection.tier`. The settings are `passages.cooldown_days` and `passages.recent_sessions`.
- **Replacing a passage.** `generate --replace` lists the old passage in `replaced` and never returns it.
- **Passage feedback.** After legato's flow buttons, an optional list offers Too easy, Too hard, Read it recently and Not
  useful. In pronunciation the same four are in the hard-words list as "Passage: ..." lines. `fde-coach legato passage
  --flag` and `fde-coach pronounce passage --flag` take `too-easy`, `too-hard`, `repeated` or `unhelpful` later. A passage
  read recently stays out of both practices for 120 days, and one that was not useful for 365. Too easy and too hard send it
  to the back of the queue. The settings are `passages.exclude_days` and `passages.ask_feedback`.
- **Legato's flow level follows the buttons.** Choppy steps it down, Smooth steps it up and 7 calm sessions step it up. It
  never rises while a Choppy is among the last 3 taps. Before, it rose with the session count.
- **42 legato response prompts** (`assets/legato_prompts.json`, 7 types and 3 levels). None repeats within 14 sessions
  (`legato.prompt_cooldown_sessions`). Sessions store `response_prompt_id`.
- **No audio treatment for legato and pronunciation.** `audio_clean_preset` is `none` by default.
- **`fde-coach migrate`.** `setup` runs it too, so `install.sh` does. It backs up the changed state files to
  `state.backup-<time>/`, names each past legato prompt, keeps the current flow level and sets the two audio presets to
  `none`. It only adds fields and is safe to repeat.

## 2026-11-07: passage-rotation evals, written first

Learners saw the same reading passage again and again. The logs showed why. Legato and pronunciation each remembered only
their own reads, so a passage read in one practice was new to the other. That was 12 of the 60 reads in the backup, and 43%
of the last week's. These evals came first, and the fix followed step by step.

**Added**

- **`passage_rotation.feature`** (21 scenarios) and **`test_passage_rotation.py`**. They cover near-term repeats, fair
  rotation, feedback, saved state, bank size and coverage, content quality, the schema, audio treatment and regression. 16
  are marked `@pending(<fix step>)`. Each is reported as a skip with its reason until that step lands. Once it passes, the
  marker itself fails, so somebody removes it. `FDE_EVALS_STRICT=1` runs them as plain tests.
- **`passage_evals.py`** has text-only checkers and a driver that runs a year of sessions through `practice.ensure_today` in
  about 15 seconds.
- **`TestEvalHarness`** tests every checker on the learner's real logs, on selectors that are known to be bad and on a
  reference selector.
- **Fixtures.** A sanitised copy of the learner's legato and pronunciation history has passage ids, dates and flow taps, and
  no paths, links or notes. A regression baseline was recorded before any fix.
- **Skill evals 9 and 10** (`repeated-passage`, `passage-too-easy`).

## v9, 2026-11-04: Weekend Stage

The daily practices build fluency, but none of them trained delivery against a model speaker. In Weekend Stage the learner
studies one segment of a famous TED talk off camera, then performs three takes on camera.

**Added**

- **Ten talks on ten subjects, easiest to hardest** (`assets/talks.json`): Cutts, Okamoto, Treasure, Sinek, Pink, Rosling,
  Robinson, Brown, Adichie, Stevenson. Each has a move to steal, three watch-for notes, a segment, a Take B prompt for the
  learner's own FDE material (with its listener) and a Take C twist.
- **The prep page** (`fde-coach stage prep`). It has TED's embedded player, the segment, three watch passes (normal, muted,
  eyes closed), the rules for the beat sheet, shadowing and Take B's prompt. Take C stays hidden until its slide.
- **Three takes on camera** (`fde-coach stage session`): Take A · Mirror, Take B · Make it yours and Take C · Pressure, with
  resets between them. QuickTime records, and the recording stops and saves by itself. The video uploads as private with a
  chapter per take and a TED credit line.
- **A weekly streak.** Sessions are filed under their weekend's Saturday. The schedule runs on Saturday at 08:00 and again
  on Sunday at 08:00 for the same week. One calendar alert comes on Sunday evening.
- **Saved segment times** (`fde-coach stage segment --start M:SS --end M:SS`) show on the prep page and Take A.
- **The `/stage` skill**, registered in `link_skills.sh`, `CLAUDE_SKILLS`, `AGENTS.md` and the umbrella skill.
- **`stage.feature`** with 9 scenarios and one test each in `test_stage.py`.

**Changed**

- `practice.py` supports video practices (`media="video"`, recorded by `recorder.record` and uploaded as recorded) and
  weekly ones (`cadence="weekly"`). `state.py` has `weekly_streaks` and `period_start`. The calendar sync puts a weekly
  practice's alert on its Sunday. Pronunciation and legato behave as before.
- `recorder.record` takes the length, the file and the minimum from the caller. Impromptu keeps its defaults.
- A sixth launchd agent, `com.fdecoach.stage`, runs the practice, and `uninstall.sh` removes it. `fde-coach status` shows
  the week streak.
- TED talks are CC BY-NC-ND 4.0. The coach downloads nothing, stores no transcript, and puts nothing from TED into an upload
  (`references/stage_design.md`).

## v8, 2026-10-23: one slash command per practice, and AGENTS.md

You could reach the practices only through the umbrella skill, and only if it happened to be linked into
`~/.claude/skills`. `install.sh` linked `fde-learn` but never `fde-impromptu-coach`, so an install from a clone left Claude
Code unable to find any practice. `/legato`, `/pronunciation` and `/impromptu` did not exist.

**Added**

- **One skill per practice**: `skills/impromptu`, `skills/pronunciation` and `skills/legato`. You can type `/legato`,
  `/legato status`, `/pronunciation add <word>` or `/impromptu answers`, or say it, with misspellings ("lagato",
  "pronounciation", "impromptue"). Each skill maps words to `fde-coach` commands and has its practice's rules. `/fde-learn`
  takes arguments too.
- **`link_skills.sh`** links all five skills into `~/.claude/skills`. `--check` reports, and `--remove` unlinks only this
  clone's links. It never overwrites a real folder. It explains why Claude Code cannot see a clone made *inside*
  `~/.claude/skills`. `install.sh` and `uninstall.sh` use it.
- **`fde-coach doctor`** reports skills that Claude Code cannot find, with the command that links them.
- **`AGENTS.md`** at the repo root has the skills and slash commands, what the learner says and which command to run, the
  ground rules, the repo layout and how to work on the repo. `CLAUDE.md` imports it.
- **`skill_routing.feature`** has 14 scenarios with one test each in `test_skill_routing.py`. They check the frontmatter and
  descriptions, that every `fde-coach` command in a skill is real, that sessions start detached, that nothing reveals hidden
  text, that the installer never overwrites a folder, and that the installer, the doctor and `AGENTS.md` list the same
  skills.

**Changed**

- The umbrella skill's description names the three practices first and points to the one-practice skills.
- `requirements.txt` adds `PyYAML` for the frontmatter checks.

## v7, 2026-10-17: exec slots and the exec answer key

Feedback from a senior architect said that technical answers work with technical peers, but executives and account leaders
need what has to happen, or has happened, and an offer to go into detail. This version trains that and shows a model answer
after every session.

**Added**

- **Every question names its listener.** The fields are `audience` (`exec`, `account_leader`, `technical_peer`, `business`,
  `interviewer`), `listener` and `cares`. The slide shows `TO CFO · cares about return on the money spent`. All 144
  questions in the bank have them, including 12 new ones where your own account leader is the listener.
- **Exec slots** (`exec_mode`). Two of the five slots each day (`focus_slots`) get an executive or account-leader listener
  (`focus_audiences`), both from Claude and from the bank. A question from Claude for the wrong listener is rejected. Exec
  slides have a 25-second **headline window**, the exec shape at every level and an "Offer, then stop" cue. A **reply
  slide** follows with "Thanks, that's all I needed." (10 seconds), "What's the biggest risk?" (20 seconds) or "What do you
  need from me?" (15 seconds). The session length, chapters and prompts follow the real timeline.
- **Exec answer key** (`answer_key`, `fde-coach answers`). After recording, Claude writes a model answer for every question
  (`references/answer_design.md`): a one-breath headline, a 25-second exec answer tagged by move, the detail to offer, the
  trap and the answer to the listener's reply. The coach validates it and asks once more for rejected answers. One page per
  day opens after the last practice of the morning, with a **Say it back** drill. Offline, the page opens with an empty exec
  shape, and the tick fills in the model answers later. `answers --index` collects every one-breath line.
- **`exec_mode.feature` and `answer_key.feature`** have one Given/When/Then test per scenario in `test_exec_mode.py`, and a
  check that the two match.

**Changed**

- `deck.session_seconds` takes the session. A number still means plain 60-second questions. `deck.timeline` lists the length
  of every slide. The YouTube description names exec slides and their reply.
- The closing slide points to the answer key. `status` shows exec slides and the answer key.

## v6, 2026-10-15: tracking files move into .learn/

- The coach's tracking files (`TODAY.md`, `progress.json`, `later.md`) are now in `.learn/` inside the track folder. The root
  of the public repo has only content: the README with its progress table, the topic folders and `data/`. The coach moves the
  old files into `.learn/` the first time it runs after the upgrade. Links inside `TODAY.md` point one level up (`../`). The
  files stay committed and pushed.

## v5, 2026-10-14: project articles, a realistic pace and a stronger model

**Added**

- **An article ends every project.** Six new topics, one per project, ask for about 300 words from memory first, with no
  notes and no AI. Then the learner writes 800 to 1,500 words with their real numbers and publishes them on rajc.work from a
  Hugo-ready `article.md` starter. `fde-coach learn done --article <link>` ships it. The link must be live on your site
  (`learn.article_site`, default `rajc.work`), and an article cannot ship partial. Each article topic teaches one Technical
  Writing One lesson.
- **A realistic pace.** Every topic has a time estimate from its content: resource minutes × 1.5, minutes per build step by
  artifact, set-up, new maths and explaining. It gets one to three mornings. At 80 minutes a morning and 6 mornings a week,
  that is 8 hours a week. The track was about 128 hours, or 16 to 21 weeks. A topic stays open across its mornings
  (TODAY.md shows "morning 2 of 2"). The evening reminder comes only on its last morning. A missed topic returns with half
  the mornings, and streaks count every morning of a shipped topic.
- **`fde-coach learn next`** drops the next topic when you finish early. The 15-minute tick never does this by itself.
- **YouTube details for every topic video.** When you ship with `--video`, the coach writes the topic's `video/` folder and
  sets the title ("Day 7 · Why 30 test cases can lie: error bars | FDE First Principles"), a description and a 1280×720
  thumbnail on your video. The description has your three "In my words" answers, what surprised you, the maths, the free
  resources, your GitHub folder, the previous video, the coach's repo and rajc.work. The coach changes only the snippet and
  the thumbnail, never the privacy. The tick and `learn sync` try failed updates again. `fde-coach learn video` prepares the
  details before you upload or refreshes a shipped video. `youtube.learn_playlist_id` is optional, and
  `learn.youtube_update=false` turns this off.
- **A final run with a stronger model** (project 6, step 7). The same test set runs on a bigger local model for free, or on a
  paid model behind any OpenAI-compatible API. The notebook asks for a spending cap first, then a cost estimate and a free
  dry run against your own Ollama. It caches answers, limits the number of calls and uses paired differences to decide
  whether the stronger model is better. `lab/llm.py` has `use()`, the API path (`.env` with `LLM_BASE_URL` and
  `LLM_API_KEY`) and `api_usage()`. The final ADR template has rows for both models.
- **A bigger test set.** Day 3 asks for 50 or more reviewed cases (at least 30). You write 10 hard ones by hand, and your
  local model drafts 40 that you review (`"reviewed": false` until you do). Day 7 shows the range for 30, 50, 100 and your
  own set.
- **`scripts/tools/build_curriculum.py`** recalculates every estimate and writes `fde-learn/references/curriculum.md`. The
  tests fail if either file is out of date.

**Changed**

- Day 1 is now "One model call: tokens, time and randomness", with the same folder and the same work.
- The track has 66 topics: 59, plus 6 articles and the final run. Project 6's later topics moved one step (starter `p6-07`
  became `p6-08`). Notebook titles follow the new day numbers.
- Reruns on your own data are suggested as private notes, never in the public repo.
- The article starters link the coach's repository under "Explore the project".
- 8 new tests cover mornings, articles, `learn next`, streaks, video details and the YouTube switch, and the curriculum check
  is stricter.

## v4, 2026-10-13: FDE Learn

**Added**

- **The `fde-learn` skill**, in a new folder beside `fde-impromptu-coach/`. It gives one topic a day, hints instead of
  answers, an explain-back in your own words and two takes for the video. Ideas go into `later.md`.
- **`fde-coach learn`** with `init`, `drop`, `today`, `done`, `status`, `pause`, `resume` and `sync`. State is in your public
  learning repo (`fde-first-principles/progress.json`, `TODAY.md` and one folder per topic with a journal README and the
  embedded video). The drop commits only the files that the coach writes. `done` checks for secrets and large files, then
  commits the track folder and pushes. Failed pushes are tried again.
- **A schedule.** The `com.fdecoach.learn` agent runs at 05:50, the 15-minute reminder agent catches up, and Sundays are off.
  The deadline is the next drop. Missed topics return at minimum scope and are never skipped. Partial work ships with the
  label partial.
- **Google Calendar events.** A 06:00 event has the whole task. A 21:00 "not shipped yet" event has alerts at 18:00 and 21:00
  and is deleted when you ship. Tomorrow's event is created as soon as you ship.
- **A curriculum** of 59 topics in 6 projects (`assets/learning_path.json`), 50 starter notebooks with TODO cells and
  self-checks, the fictional Acme Fibre dataset and small `lab/` helpers (`assets/learn_starters/`). Every starter notebook
  ran from end to end with reference solutions against a simulated Ollama.
- **7 new tests** (`test_learn.py`). They cover a full cycle of drop, ship, miss, partial and rest day against a local git
  remote, the secret scan, a failed push, a missed drop, the launchd agent and the curriculum's integrity.

## v3, 2026-10-08: legato and human-written passages

**Added**

- **Legato practice.** It runs at 06:00 with its own streak, takes about 5 minutes and is audio only. It has breath and hum, a
  linking drill from the day's passage ("turn it off" becomes "tur-ni-toff"), three reads (a phrase map with `/` breath marks
  and underlined joins, intoned, spoken clean) and a 45-second impromptu response to the author. The flow level from 1 to 3
  follows a Choppy or Smooth tap. The commands are `fde-coach legato session`, `status`, `history`, `generate` and `upload`.
- **The passage library.** It has 56 verbatim paragraphs from 34 public-domain works by 29 writers (Standard Ebooks and
  Project Gutenberg). The slides and the video description credit each one with a link. The commands are `fde-coach library
  list`, `show`, `import-gutenberg`, `import-file` and `remove`. `scripts/tools/build_passage_library.py verify` checks every
  passage against its source.
- **Pronunciation reads real passages by default.** The coach picks one that contains your due words, with hand-written coach
  notes. Claude marks up only the words without notes and never writes text. The AI-written paragraph is still available with
  `config --set pronunciation.paragraph_source=claude`.
- One **Start now** can run all three: impromptu, pronunciation and legato.

**Fixed**

- The "Pronunciation practice next?" prompt after the impromptu session never appeared.
- `uninstall.sh` left the 05:45 pronunciation agent running.
- `calendar-sync --clear`, and turning alerts off, left pronunciation alerts behind.
- Pending pronunciation uploads were never shown or tried again.
- YouTube playlist adds always failed with a NameError.
- `pronounce history` showed today's paragraph before recording, and `pronounce status` printed an empty date.
- The warm-up slide's instruction overlapped the timer label.

**Internals**

- `fdecoach/practice.py` is one engine for the audio practices (build, record, video, upload, calendar, status).
  `pronounce_session` keeps its public API.
- The suite has 84 tests, 26 of them new, and passes on Python 3.9 and 3.13.
