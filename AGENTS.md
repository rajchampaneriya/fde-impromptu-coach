---
description: "Repository instructions and skill routing for FDE Impromptu Coach"
---

# AGENTS.md: FDE Impromptu Coach

FDE Impromptu Coach runs speaking practice for a Forward Deployed Engineer on macOS. There are three daily practices
(impromptu, pronunciation, legato), a weekday practice (Case Drill), a weekend practice (Weekend Stage) and a learning
track (FDE Learn). The repo has two layers:

- **The runtime.** It is one CLI, `~/FDE-Impromptu/bin/fde-coach`, also linked as `~/.local/bin/fde-coach`.
  `fde-impromptu-coach/install.sh` installs it and launchd runs it on schedule. The learner's data lives in
  `~/FDE-Impromptu/`. If the CLI is missing, nothing is installed yet. See *Install* in
  `fde-impromptu-coach/SKILL.md`.
- **The skills.** They turn what the learner says into the right `fde-coach` command.
  `fde-impromptu-coach/link_skills.sh` links each one into `~/.copilot/skills/<name>/` and
  `~/.claude/skills/<name>/`, so they work in every GitHub Copilot and Claude Code session.

To help the learner practise, read the next three sections. To change the code, start at
[Where to find X](#where-to-find-x), [Runtime prompts](#runtime-prompts) and
[Working on this repo](#working-on-this-repo).

## Skills and slash commands

| Skill | Slash command | What it is for | First command |
|---|---|---|---|
| `impromptu` | `/impromptu [start\|status\|answers\|headlines\|harder\|easier\|brief <topic>\|history]` | Five surprise questions on camera, with exec slots and an optional Ennico slot, then the exec answer key | `fde-coach session --detach` |
| `pronunciation` | `/pronunciation [start\|status\|history\|words\|add <word>\|passage <id>]` | The pen method on hard words and a public-domain passage | `fde-coach pronounce session --detach` |
| `legato` | `/legato [start\|status\|history\|passage <id>\|themes <theme>]` | Smooth, connected speech, then a 45-second impromptu response | `fde-coach legato session --detach` |
| `stage` | `/stage [start\|prep\|status\|history\|segment <M:SS> <M:SS>\|talks\|upload]` | Weekend Stage. One TED talk a weekend, studied and then performed in three takes on camera | `fde-coach stage session --detach` |
| `case` | `/case [start\|prep\|score\|scorecard\|redo\|review\|phase\|growth\|classic <n>\|real <date> --outcome <advanced\|declined>\|brief <topic>\|status\|history\|export]` | Case Drill. One case story a weekday on camera, an interview classic first (Monday to Thursday), three hidden follow-ups, a blind self-score | `fde-coach case session --detach` |
| `fde-learn` | `/fde-learn [today\|hint\|check\|ship <link>\|next\|status]` | The 53-topic learning track, shipped in public | `fde-coach learn today --json` |
| `fde-impromptu-coach` | `/fde-impromptu-coach` | Install, settings, Google, the passage library, troubleshooting and anything else | `fde-coach doctor` |

A slash command with no arguments means *start*. For `fde-learn` it means *today's topic*.

## What the learner says and what to run

Match on meaning, not spelling. The learner often types "lagato", "pronounciation", "impromptue" or "impromtu".

| The learner says | Skill | Run |
|---|---|---|
| "start my practice", "record today", "impromptu", "do all three" | `impromptu` | `fde-coach session --detach`. When it ends it offers pronunciation, then legato. |
| "how should I have answered?", "model answers", "impromptu response practice", "exec answer key" | `impromptu` | `fde-coach answers --open`, only after today is recorded |
| "say it back", "my one-breath lines" | `impromptu` | `fde-coach answers --index --open` |
| "too easy" or "too hard" | `impromptu` | `fde-coach level --up` or `fde-coach level --down`, then `fde-coach generate --replace` if today is not recorded |
| "make today about healthcare", "make it for a CISO" | `impromptu` | `fde-coach generate --replace --brief "healthcare, CISO audience"` |
| "Ennico mode", "speak like Cliff Ennico", "persuade without pressure" | `impromptu` | `fde-coach config --set ennico_mode.enabled=true`, then `fde-coach generate --replace` if today is not recorded |
| "pronunciation", "pen method", "clearer speech" | `pronunciation` | `fde-coach pronounce session --detach` |
| "add the hard word *entrepreneur*" | `pronunciation` | `fde-coach pronounce words --add entrepreneur` |
| "legato", "connected speech", "linking", "less choppy", "smoother" | `legato` | `fde-coach legato session --detach` |
| "TED talk practice", "this weekend's talk", "weekend practice", "shadow a speaker" | `stage` | `fde-coach stage prep` for the study, then `fde-coach stage session --detach` |
| "the segment starts at 2:05 and ends at 5:10" | `stage` | `fde-coach stage segment --start 2:05 --end 5:10` |
| "case practice", "mock case", "system design story", "today's case" | `case` | `fde-coach case prep` for the case card, then `fde-coach case session --detach` |
| "make today's case about Databricks" | `case` | `fde-coach case generate --replace --brief "Databricks FDE, lakehouse and agents"` |
| "score my case", "how did I do?" | `case` | Ask for six blind scores, one more for the opener if there was one, and one fix. Then run `fde-coach case score --self 3,4,2,3,3,4 --opener 3 --fix "one line"`. |
| "interview classics", "practise tell me about yourself", "make today's opener why should we hire you" | `case` | `fde-coach case generate --classic 1`, with the classic's number. Numbers 1 to 5, 8 and 9 change the opener. Numbers 6 and 7 reframe Friday's story. The case stays. |
| "my positioning line is ...", "story coverage", "which questions have no story?" | `case` | `fde-coach config --set 'case.positioning=...'` for the line, `fde-coach case growth --json` for the coverage |
| "my case scorecard", "the model answer for my case" | `case` | `fde-coach case scorecard --open`, only after recording and the self-score |
| "redo my weakest case" on a Saturday | `case` | `fde-coach case redo` |
| "how was my week?" | `case` | `fde-coach case review --open` |
| "can I move up a phase?" | `case` | `fde-coach case phase` |
| "my case blind spots", "what should I work on?" | `case` | `fde-coach case growth --json`. Add `--open` to write and open the HTML report. |
| "I advanced after a real interview" | `case` | Ask for the date if it is missing, then run `fde-coach case real <YYYY-MM-DD> --outcome advanced`. |
| "I was declined after a real interview" | `case` | Ask for the date if it is missing, then run `fde-coach case real <YYYY-MM-DD> --outcome declined`. |
| "export my cases to the tracker" | `case` | `fde-coach case export --since 2026-11-01 --out ~/FDE-Impromptu/case/questions.csv`. Add `--stories` for the Stories tab. |
| "my mentor scored my video" | `case` | `fde-coach case human-score 2026-11-11 --scores 3,3,4,2,3,3 --by "Mentor"` |
| "read Walden today" | `legato` or `pronunciation` | `fde-coach library list`, then `fde-coach legato generate --replace --passage <id>` |
| "I've read this passage before", "this passage was too easy" | `legato` or `pronunciation` | `fde-coach legato passage --flag repeated` (or `too-easy`, `too-hard`, `unhelpful`), then `fde-coach legato generate --replace` if today is not recorded |
| "what's my streak?" with no practice named | `fde-impromptu-coach` | `fde-coach status` shows every practice's streak. Each practice also has its own, such as `fde-coach case status` |
| "today's topic", "FDE learn", "what do I do today?" | `fde-learn` | `fde-coach learn today --json` |
| "I'm stuck", "hint" | `fde-learn` | Give the next step of the hint ladder in `fde-learn/references/coaching.md`. |
| "ship it" | `fde-learn` | Check the work, run the explain-back, then run `fde-coach learn done --video <link>`. |
| "add a book" | `fde-impromptu-coach` | `fde-coach library import-gutenberg <ebook number>` |
| "remind me at 6:15" | `fde-impromptu-coach` | `fde-coach config --set daily_time=06:15` |
| "only impromptu when I need it" | `fde-impromptu-coach` | `fde-coach config --set daily_enabled=false`. `fde-coach session --detach` still works. |
| "something's broken", "/legato does nothing" | `fde-impromptu-coach` | `fde-coach doctor`, then read the *GitHub Copilot skills* and *Claude Code skills* lines. If a skill is missing, run `bash <clone>/fde-impromptu-coach/link_skills.sh`. |

When the learner names no practice ("let's practise"), start impromptu. It runs first in the morning at 05:30, and it
offers pronunciation and legato when it ends. Their own scheduled times are 05:45 and 06:00. Weekend Stage runs on
Saturday at 08:00, with Sunday at 08:00 for a missed Saturday. Case Drill runs on weekdays at 06:30, with a Saturday
redo and a Sunday review at 10:00. Each skill's `SKILL.md` has its full table. Follow it.

## Ground rules for every skill

1. **Keep the surprise and the cold read.** Today's questions and passages stay hidden until today is recorded.
   Do not use `--reveal` and do not open the deck or the JSON unless the learner asks to see them.
2. **Model answers come after the attempt.** `fde-coach answers` refuses before recording. Never pass `--reveal`, and
   never write model answers into the chat for an unrecorded day unless the learner asks.
3. **Never write or rewrite reading passages.** Pronunciation and legato text comes only from the passage library,
   which holds verbatim public-domain books. Claude writes coach notes for hard words and nothing else.
4. **Long commands run detached.** A session takes at least 5 minutes. Always use `--detach`, then check the status.
5. **The streak comes first.** If the automation fails, help the learner practise another way. Then run
   `fde-coach complete --video <path>` or `fde-coach complete --no-video`.
6. **Videos stay private.** Never change `youtube.privacy_status` unless the learner asks.
7. **FDE Learn gives one task, hints and light corrections.** Never offer a choice of topics, and never reorder or
   skip one. Give hints, not answers. Never write a TODO cell or an article paragraph for the learner. The details are
   in `fde-learn/SKILL.md`.
8. **Keep the public repo safe.** Never put API keys, employer code or real customer data in the learning repo.
9. **Stage talks are links, not text.** TED talks are CC BY-NC-ND 4.0. Never download TED video or audio, never commit
   or display a transcript, and never put TED's words, audio or video into a deck, a note or an upload.
   `assets/talks.json` holds links, segment times and delivery notes in our own words. Take C's twist stays hidden
   until the weekend is recorded.
10. **Case Drill keeps follow-ups hidden and companies fictional.** The three follow-ups, the interruption and the
    opener stay hidden until the day is recorded. In phase 3 the whole brief stays hidden too. The learner scores blind
    before seeing the coach's scores. Cases name fictional companies only. Friday story briefs and
    `case.private_names` stay in local config, never in the repo. The Mac makes the transcript, so no transcription
    service gets the audio.
11. **Draw.io diagrams use a light theme and black ink.** Every `.drawio` diagram in this repo or generated for
    practice sets `background="#FFFFFF"`, `grid="0"` and `page="0"`. Its ink is `#111111` or `#555555` on `#FFFFFF` or
    `#FAFAFA`. Look at the rendered diagram and fix spacing, text fit and edge routing before you show it to the
    learner.
12. **Unslop before presenting.** Every skill runs the pass in `fde-impromptu-coach/references/unslop.md` on text
    written for the learner before showing it. That covers deck slides, model answers, coach notes, case cards,
    scorecards, learn pages and chat replies. Scan for each numbered pattern, rewrite the violations, and keep the
    meaning and tone. Verbatim passages, the learner's own words and literal strings are exempt. The generation
    prompts embed the same rules, so never open hidden deck or state text to run the pass.

## Where to find X

Paths start in `fde-impromptu-coach/`, unless they start with `skills/` or `fde-learn/` or name a file at the repo
root. `test_agent_navigation.py` fails when a file named here does not exist or a module is missing.

| To find | Look in |
|---|---|
| A CLI command and its flags | `scripts/fde_coach.py`. Start at `build_parser()`, then read the command's `cmd_*` function |
| The impromptu flow: plan, deck, session, upload, status | `scripts/fdecoach/app.py`, with `questions.py`, `deck.py` and `recorder.py`. `ennico.py` has the Ennico slots and `answers.py` the exec answer key |
| The session code that the other practices share | `scripts/fdecoach/practice.py`. It has the `Practice` spec and `_MODULES`, which registers each practice |
| Pronunciation | `pronounce.py`, `pronounce_deck.py` and `pronounce_session.py`. Each `*_session.py` file has the practice's `SPEC` |
| Legato | `legato.py`, `legato_deck.py` and `legato_session.py` |
| Weekend Stage | `stage.py`, `stage_deck.py`, `stage_prep.py` and `stage_session.py` |
| Case Drill | `case.py` for the bank, the phases and the new case. `case_classics.py`, `case_card.py`, `case_deck.py` and `case_session.py` for the session. `transcribe.py`, `case_score.py`, `case_review.py`, `case_growth.py` and `case_export.py` for what follows it |
| FDE Learn | `scripts/fdecoach/learn.py` and `learn_video.py`. The skill and the curriculum are in `fde-learn/`, and the starter files in `assets/learn_starters/` |
| The passage library | `scripts/fdecoach/library.py` and `assets/passages.json`. `scripts/tools/build_passage_library.py` builds the JSON file from `assets/passage_sources.json`, `assets/passage_annotations.json` and `assets/passage_questions.json` |
| Sessions, streaks and locks | `scripts/fdecoach/state.py`. The lock order is session, then generate, then history. `migrate.py` upgrades old state files |
| Reading and writing JSON files | `scripts/fdecoach/jsonfile.py`. Use `load_state()` for a file that only the coach writes, and `load()` for one that the learner edits |
| Defaults, data paths and the skill list | `scripts/fdecoach/config.py`: `DEFAULTS`, `Paths` and `CLAUDE_SKILLS` |
| The launchd schedule | `scripts/fdecoach/scheduler.py`: `ALL_LABELS` and `build_plists()` |
| macOS, Google Calendar, YouTube and FFmpeg | `macos.py`, `gcal.py`, `youtube.py` and `audio.py` |
| Content | `question_bank.json`, `case_bank.json`, `opener_bank.json`, `talks.json`, `legato_prompts.json`, `pronunciation_bank.json` and `learning_path.json`, all in `assets/`. The cases, openers and talks hold hidden follow-ups and twists, so never open those files while you help the learner |
| The test home and the fakes | `scripts/tests/test_coach.py` (class `Home`), `fake_claude.py` and `fake_whisper.py` |
| BDD scenarios | `scripts/tests/features/`, with one test per scenario in the matching `test_*.py` |
| The `FDE_COACH_*` switches | The table at the end of `references/troubleshooting.md`. `scripts/tools/sandbox.sh` sets the ones for testing |
| Why something was built that way | `references/plan.md`, `references/pronunciation_plan.md`, `references/legato_design.md`, `references/stage_design.md`, `references/case_design.md`, `references/ennico_design.md` and `CHANGELOG.md` |
| Releases and the package | `.github/workflows/release.yml` and `scripts/tools/release.py`. The steps are under *Releasing* in [Working on this repo](#working-on-this-repo) |
| The learner's manual and fixes | `fde-impromptu-coach/README.md` and `references/troubleshooting.md` |
| The learner's data, and the copy that launchd runs | `~/FDE-Impromptu/` has the state, logs and decks. `~/FDE-Impromptu/src/` has the code, which `install.sh` refreshes. Videos are in `~/Movies/FDE-Impromptu/` |

## Runtime prompts

The code reads these files and sends them to Claude, so an edit changes what Claude writes for the learner. Review it as
you review code. The tests use `fake_claude.py` and cannot judge a changed prompt, so say in the pull request that you
changed one. Claude never gets the other files in `references/`.

| File | Sent by | For |
|---|---|---|
| `references/question_design.md` | `scripts/fdecoach/questions.py` | The five daily questions, with their listeners, exec slots and Ennico slots |
| `references/answer_design.md` | `scripts/fdecoach/answers.py` | The exec answer key |
| `references/pronunciation_annotation.md` | `scripts/fdecoach/pronounce.py` | Coach notes for hard words |
| `references/pronunciation_design.md` | `scripts/fdecoach/pronounce.py` | The paragraph that Claude writes when `pronunciation.paragraph_source` is `claude` |
| `references/case_design.md` | `scripts/fdecoach/case.py` and `case_card.py` | The case of the day and its problem map. Only the parts between the `case-rubric` and `case-diagram-rubric` markers are sent |
| `references/case_rubric.md` | `scripts/fdecoach/case_score.py` | The coach's scores, evidence and model answers |
| `references/unslop.md` | `unslop_section()` in `scripts/fdecoach/config.py` | The writing rules, added to every prompt that writes text for the learner |

## Repo layout

```
AGENTS.md, CLAUDE.md            this file; CLAUDE.md imports it
Makefile                        make test, test-one, py39, sandbox and bundle
.github/workflows/release.yml   publishes a release and a package when a version tag is pushed
skills/                         one-practice skills that route to the CLI
  impromptu, pronunciation, legato, stage, case
fde-impromptu-coach/            the umbrella skill and the runtime
  SKILL.md                      full intent table, daily flow, install
  install.sh, uninstall.sh      install (venv, launchd, permissions, skill links) and remove
  link_skills.sh                links every skill into ~/.copilot/skills and ~/.claude/skills (--check, --remove)
  scripts/fde_coach.py          the CLI (build_parser() lists every command)
  scripts/fdecoach/             modules (app, questions, deck, answers, pronounce*, legato*, stage*, case*, library, learn)
  scripts/tests/                unittest suite and features/*.feature (BDD scenarios)
  scripts/tools/                build_curriculum.py, build_passage_library.py, release.py, sandbox.sh
  assets/                       question bank, passages, TED talk catalogue, case bank, learning path, learn starters
  references/                   rubrics and design notes that the skills load when they need them
fde-learn/                      the learning-track skill (SKILL.md, references/curriculum.md, coaching.md)
spec/case/                      the plans Case Drill was built from
```

## Working on this repo

- **Tests.** From the repo root, `make test` runs the whole suite, prints the failing tests and the summary, and keeps
  the full output with tracebacks in `.test-output.log`. Read that file instead of running the suite again.
  `make test-one T=stage` runs one module, and `make py39` runs the suite under Python 3.9 and needs uv. Without make,
  run `python3 -m unittest discover -s scripts/tests` from `fde-impromptu-coach/`. On the Mac, use
  `~/FDE-Impromptu/venv/bin/python`. Always use `discover`, because the test modules import `test_coach` by its short
  name. Every test runs in dry-run mode (`FDE_COACH_DRYRUN=1` in an isolated home), so the suite is safe on any machine.
- **A clean run ends in `OK`.** The tests that draw video frames skip when macOS's Apple Symbols font is missing
  (`pronounce_deck.SYMBOL_FONT`). The tests that need a clone skip in the copy that `install.sh` deploys. Any failure
  or error is new.
- **Trying a command.** `make sandbox ARGS='stage status --json' NOW=2026-11-07T08:00:00` runs one `fde-coach` command
  in a temporary dry-run home (`scripts/tools/sandbox.sh`). It uses no launchd, QuickTime, Google or YouTube, and
  `fake_claude.py` answers instead of Claude. `ANSWERS='Start now,Later'` answers the dialogs in order.
- **BDD first.** A behaviour change starts as a scenario in `scripts/tests/features/*.feature`. Each scenario has
  exactly one Given / When / Then test named after it, and a sync test fails when the two differ.
- **Skills.** The frontmatter must parse as YAML. A colon followed by a space inside an unquoted `description` breaks
  it, and GitHub Copilot or Claude Code then loads the skill without a description and never triggers it. Keep each
  description under 1024 characters, with the practice's name in the first sentence. Every `fde-coach` command that a
  skill names must parse. `test_skill_routing.py` checks all of this.
- **Adding a skill.** Create `skills/<name>/SKILL.md`. Then add the skill to `SKILLS` in `link_skills.sh`, to
  `CLAUDE_SKILLS` in `scripts/fdecoach/config.py`, to the tables above, and to `PRACTICES` (or `FOLDERS`) and `LEADS`
  in `scripts/tests/test_skill_routing.py`. The tests fail until they all agree.
- **Adding a practice.** Weekend Stage and Case Drill needed all of these steps:
  1. Write `<name>.py` for the content, `<name>_deck.py`, and `<name>_session.py` with its
     `SPEC = practice.Practice(...)`. Register it in `_MODULES` in `practice.py`.
  2. Add a `DEFAULTS` section and a `Paths` state file in `config.py`. Uploads read `youtube.<key>_playlist_id`.
  3. Add a label to `ALL_LABELS`, a plist to `build_plists()` in `scheduler.py`, and the label to the loop in
     `uninstall.sh`.
  4. Add `cmd_<name>` and its subparser in `fde_coach.py`, a line in `cmd_status`, an entry in `app.status()`, the slash
     command in the skill lines of `cmd_doctor`, and checks in `cmd_config` for its time and day settings.
  5. Follow *Adding a skill*. Add the practice to `START` and `HIDDEN_RULE` in `test_skill_routing.py`, and to the
     sentence about other skills in every practice skill's description.
  6. Write `features/<name>.feature` and `test_<name>.py` with one test per scenario, and add evals for the skill's rules
     to `evals/evals.json`.
  7. Update both READMEs, the umbrella `SKILL.md`, `references/troubleshooting.md` and `CHANGELOG.md`. Write
     `references/<name>_design.md`.
- **Docs.** Do not write how many skills or launchd agents there are. Write "every skill" or "every agent", because the
  number goes stale with the next practice. You may state the size of the question bank, the case bank, the passage
  library and the learning path. `test_agent_navigation.py` compares those numbers with the data. `architecture.png` and
  `claude-writes-code-checks.png` are exported from the `.drawio` files with the same names, so change each pair
  together. `CHANGELOG.md` and the design notes describe the past, and their numbers stay as they are.
- **Curriculum.** Edit `assets/learning_path.json`, then run `python3 scripts/tools/build_curriculum.py`.
- **Talks.** `assets/talks.json` is the Weekend Stage curriculum. It holds links, segment labels and times, delivery
  notes of at most 60 words a talk, Take B prompts and Take C twists. `stage.validate_catalogue()` refuses a transcript
  field, and `test_stage.py` runs it.
- **Cases.** `assets/case_bank.json` is the offline fallback. Its companies are fictional and each case has two sets of
  follow-ups. `case.validate_bank()` refuses real company names, out-of-order seats and repeated situations, and
  `test_case.py` runs it. Claude writes the daily case from the rubric in `references/case_design.md`.
- **Interview classics.** `assets/opener_bank.json` holds ten probe cards, each with wordings, a shape, a trap and the
  assets its answer reads from. `case_classics.validate_opener_bank()` refuses a missing field, a wrong slot or text
  that fails Unslop, and `test_case_classics.py` runs it. The opener slide comes from the session, never from today's
  settings, so sessions recorded before openers existed keep their timeline.
- **Passages.** Never edit passage text by hand. Change `assets/passage_sources.json` and run
  `python3 scripts/tools/build_passage_library.py build`. The `verify` command checks every passage against its source.
  Each passage needs five target words that no other passage uses, two focus sounds and an intonation label.
  A passage that is too choppy for legato gets `"practices": ["pronunciation"]` in the spec. The checks are in
  `scripts/tests/passage_evals.py`.
- **Shipping.** Keep Python compatible with 3.9 and shell scripts compatible with bash 3.2, which are the macOS
  defaults. Add a `CHANGELOG.md` entry. launchd runs the copy in `~/FDE-Impromptu/src`, so run `install.sh` on the Mac
  again after changing runtime code. In Claude's cloud sandbox `gh pr create` fails, because GitHub's GraphQL API is
  blocked there. Open the pull request with `gh api repos/<owner>/<repo>/pulls` and its `title`, `head`, `base` and
  `body` fields.
- **Releasing.** Release only when the user asks, because a pushed tag publishes to everyone.
  1. In a pull request, set `__version__` in `scripts/fdecoach/__init__.py`. Add `## v<version>, <date>: <title>` to
     `CHANGELOG.md`, above every dated change that the release holds. The release notes run from that heading down to
     the next version heading. Raise the first number when learners must change something by hand, the second for a new
     practice or feature, and the third for fixes.
  2. On a Mac, run `make test` on the merge commit. The workflow tests on Linux, where the tests that draw video frames
     skip. Then run `git tag v<version> <merge commit>` and `git push origin v<version>`.
  3. `release.yml` runs the tests, refuses a wrong tag, and publishes the bundle to the releases page and to
     `ghcr.io/rajchampaneriya/fde-impromptu-coach`. If a step fails, fix the cause and run the failed jobs again.
     Never move a tag that has a release. Publish the next version.
