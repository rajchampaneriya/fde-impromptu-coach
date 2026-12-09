---
description: "Repository instructions and skill routing for FDE Impromptu Coach"
---

# AGENTS.md: FDE Impromptu Coach

Daily practice for a Forward Deployed Engineer on macOS: three daily speaking practices (impromptu,
pronunciation, legato), a weekday case drill (Case Drill: one analytics or applied-AI case on camera,
three hidden follow-ups, a scorecard), a weekend one (Weekend Stage: a famous TED talk, three takes on
camera) and a first-principles learning track (FDE Learn). Two layers:

- **The runtime** is one CLI, `~/FDE-Impromptu/bin/fde-coach` (also `~/.local/bin/fde-coach`), installed by
  `fde-impromptu-coach/install.sh`. launchd runs it every morning (and on weekend mornings for Weekend Stage);
  the learner's data lives in `~/FDE-Impromptu/`.
  If the CLI is missing, nothing is installed yet: see *Install* in `fde-impromptu-coach/SKILL.md`.
- **The skills** turn what the learner says into the right `fde-coach` command. Each is linked into
  `~/.copilot/skills/<name>/` and `~/.claude/skills/<name>/` by `fde-impromptu-coach/link_skills.sh`, so they work in
  every GitHub Copilot and Claude Code session, not only in this repo.

## Skills and slash commands

| Skill | Slash command | For | First command |
|---|---|---|---|
| `impromptu` | `/impromptu [start\|status\|answers\|headlines\|harder\|easier\|brief <topic>\|history]` | 5 surprise on-camera questions (exec slots, an optional Ennico slot), then the exec answer key | `fde-coach session --detach` |
| `pronunciation` | `/pronunciation [start\|status\|history\|words\|add <word>\|passage <id>]` | Pen method on hard words and a public-domain passage | `fde-coach pronounce session --detach` |
| `legato` | `/legato [start\|status\|history\|passage <id>\|themes <theme>]` | Smooth, connected speech, then a 45-second impromptu response | `fde-coach legato session --detach` |
| `stage` | `/stage [start\|prep\|status\|history\|segment <M:SS> <M:SS>\|talks\|upload]` | Weekend Stage: one TED talk a weekend, studied, then three takes on camera | `fde-coach stage session --detach` |
| `case` | `/case [start\|prep\|score\|scorecard\|redo\|review\|phase\|growth\|classic <n>\|real <date> --outcome <advanced\|declined>\|brief <topic>\|status\|history\|export]` | Case Drill: one case story a weekday on camera, an interview classic first (Monday to Thursday), three hidden follow-ups, scored blind | `fde-coach case session --detach` |
| `fde-learn` | `/fde-learn [today\|hint\|check\|ship <link>\|next\|status]` | The 53-topic learning track, shipped in public | `fde-coach learn today --json` |
| `fde-impromptu-coach` | `/fde-impromptu-coach` | Install, settings, Google, the passage library, troubleshooting, anything else | `fde-coach doctor` |

A slash command with no arguments means *start* (for `fde-learn`: *today's topic*).

## What the learner says → skill → command

Match on meaning, not spelling: the learner often types "lagato", "pronounciation", "impromptue", "impromtu".

| The learner says | Skill | Run |
|---|---|---|
| "start my practice", "record today", "impromptu", "do all three" | `impromptu` | `fde-coach session --detach` (finishing it offers pronunciation, then legato) |
| "how should I have answered?", "model answers", "impromptu response practice", "exec answer key" | `impromptu` | `fde-coach answers --open` (only after today is recorded) |
| "say it back", "my one-breath lines" | `impromptu` | `fde-coach answers --index --open` |
| "too easy" / "too hard" | `impromptu` | `fde-coach level --up` / `fde-coach level --down`, then `fde-coach generate --replace` if not recorded |
| "make today about healthcare / a CISO" | `impromptu` | `fde-coach generate --replace --brief "healthcare, CISO audience"` |
| "Ennico mode", "speak like Cliff Ennico", "persuade without pressure" | `impromptu` | `fde-coach config --set ennico_mode.enabled=true`, then `fde-coach generate --replace` if not recorded |
| "pronunciation", "pen method", "clearer speech" | `pronunciation` | `fde-coach pronounce session --detach` |
| "add the hard word *entrepreneur*" | `pronunciation` | `fde-coach pronounce words --add entrepreneur` |
| "legato", "connected speech", "linking", "less choppy", "smoother" | `legato` | `fde-coach legato session --detach` |
| "TED talk practice", "this weekend's talk", "weekend practice", "shadow a speaker" | `stage` | `fde-coach stage prep` (study first), then `fde-coach stage session --detach` |
| "the segment starts at 2:05 and ends at 5:10" | `stage` | `fde-coach stage segment --start 2:05 --end 5:10` |
| "case practice", "mock case", "system design story", "today's case" | `case` | `fde-coach case prep` (study the card first), then `fde-coach case session --detach` |
| "make today's case about Databricks" | `case` | `fde-coach case generate --replace --brief "Databricks FDE, lakehouse and agents"` |
| "score my case", "how did I do?" | `case` | ask for six blind scores, one for the opener when there was one, and one fix, then `fde-coach case score --self 3,4,2,3,3,4 --opener 3 --fix "one line"` |
| "interview classics", "practise tell me about yourself", "make today's opener why should we hire you" | `case` | `fde-coach case generate --classic 1` (the classic's number: 1-5, 8, 9 on the opener; 6 or 7 reframes Friday's story; the case stays) |
| "my positioning line is …", "story coverage", "which questions have no story?" | `case` | `fde-coach config --set 'case.positioning=...'`, `fde-coach case growth --json` |
| "my case scorecard", "the model answer for my case" | `case` | `fde-coach case scorecard --open` (only after recording and the self-score) |
| "redo my weakest case" (Saturday), "how was my week?", "can I move up a phase?" | `case` | `fde-coach case redo`, `fde-coach case review --open`, `fde-coach case phase` |
| "my case blind spots", "what should I work on?" | `case` | `fde-coach case growth --json` (`--open` writes and opens the HTML report) |
| "I advanced after a real interview" | `case` | ask for the date if needed, then `fde-coach case real <YYYY-MM-DD> --outcome advanced` |
| "I was declined after a real interview" | `case` | ask for the date if needed, then `fde-coach case real <YYYY-MM-DD> --outcome declined` |
| "export my cases to the tracker", "my mentor scored my video" | `case` | `fde-coach case export --since 2026-11-01 --out ~/FDE-Impromptu/case/questions.csv` (`--stories`), `fde-coach case human-score 2026-11-11 --scores 3,3,4,2,3,3 --by "Mentor"` |
| "read Walden today" | `legato` or `pronunciation` | `fde-coach library list`, then `fde-coach legato generate --replace --passage <id>` |
| "I've read this passage before", "this passage was too easy" | `legato` or `pronunciation` | `fde-coach legato passage --flag repeated` (`too-easy`, `too-hard`, `unhelpful`), then `fde-coach legato generate --replace` if not recorded |
| "what's my streak?" (no practice named) | each practice | `fde-coach status`, `fde-coach pronounce status`, `fde-coach legato status`, `fde-coach stage status`, `fde-coach case status`, `fde-coach learn status` |
| "today's topic", "FDE learn", "what do I do today?" | `fde-learn` | `fde-coach learn today --json` |
| "I'm stuck", "hint" | `fde-learn` | next rung of the hint ladder in `fde-learn/references/coaching.md` |
| "ship it" | `fde-learn` | check, explain-back, then `fde-coach learn done --video <link>` |
| "add a book" | `fde-impromptu-coach` | `fde-coach library import-gutenberg <ebook number>` |
| "remind me at 6:15" | `fde-impromptu-coach` | `fde-coach config --set daily_time=06:15` |
| "only impromptu when I need it" | `fde-impromptu-coach` | `fde-coach config --set daily_enabled=false` (`fde-coach session --detach` still works) |
| "something's broken", "/legato does nothing" | `fde-impromptu-coach` | `fde-coach doctor` (the *GitHub Copilot skills* and *Claude Code skills* lines), then `bash <clone>/fde-impromptu-coach/link_skills.sh` |

When the learner names no practice ("let's practise"), start impromptu: it is first in the morning chain
(impromptu 05:30 → pronunciation 05:45 → legato 06:00) and offers the other two when it ends. Weekend Stage is
separate: Saturday 08:00, with Sunday 08:00 as the catch-up. Case Drill runs on weekdays at 06:30, with a Saturday
redo and a Sunday review at 10:00. Each skill's `SKILL.md` has its full table; follow it.

## Ground rules (every skill, every time)

1. **Keep the surprise and the cold read.** Today's questions and passages stay hidden until today is recorded:
   no `--reveal`, no opening the deck or the JSON, unless the learner explicitly asks.
2. **Model answers come after the attempt.** `fde-coach answers` refuses before recording; never pass
   `--reveal` and never write model answers into the chat for an unrecorded day unless asked.
3. **Never write or rewrite reading passages.** Pronunciation and legato text comes only from the passage
   library (verbatim public-domain books). Claude writes coach notes for hard words, nothing else.
4. **Long commands run detached.** Sessions take about 5 minutes: always `--detach`, then check the status.
5. **The streak comes first.** If automation fails, help them practise another way, then
   `fde-coach complete --video <path>` (or `--no-video`).
6. **Videos stay private.** Never change `youtube.privacy_status` unless asked.
7. **FDE Learn: one task, no menus; hints, not answers; their words, lightly corrected.** Never reorder or skip
   topics, never write a TODO cell or an article paragraph for them (details in `fde-learn/SKILL.md`).
8. **Public repo safety.** No API keys, employer code or real customer data in the learning repo.
9. **Stage talks are links, not text.** TED talks are CC BY-NC-ND 4.0. Never download TED video or audio,
   commit or display a transcript, or put TED's words, audio or video into a deck, a note or an upload.
   `assets/talks.json` holds links, segment times and delivery notes in our own words; Take C's twist stays
   hidden until the weekend is recorded.
10. **Case Drill: follow-ups hidden, companies fictional.** The three follow-ups, the interruption and the opener
   stay hidden until the day is recorded (phase 3 hides the whole brief). The learner scores blind before seeing the coach's
   scores. Cases name fictional companies only; Friday story briefs and `case.private_names` live in local config,
   never in the repo. Audio never leaves the Mac (local transcription).
11. **Draw.io diagrams: light theme, minimal black, no grid, visually inspected.** Any `.drawio` diagram in this
   repo or generated for practice uses `background="#FFFFFF"`, `grid="0"`, `page="0"` and high-contrast monochrome
   ink (`#111111` / `#555555` on `#FFFFFF` / `#FAFAFA`), and is visually inspected and refined for spacing, text
   fit and clean edge routing before it is shown to the learner.
12. **Unslop before presenting.** Every skill runs the pass in `fde-impromptu-coach/references/unslop.md` on
   text written for the learner before it is shown (deck slides, model answers, coach notes, case cards,
   scorecards, learn pages, chat replies): scan for each numbered pattern, rewrite the violations, preserve
   meaning and tone. Verbatim passages, the learner's own words and literal strings are exempt. The generation
   prompts embed the same rules, so hidden deck or state text is never opened just to run the pass.

## Repo layout

```
AGENTS.md, CLAUDE.md            this file; CLAUDE.md imports it
skills/impromptu|pronunciation|legato|stage|case/SKILL.md   one-practice entry points (thin routers to the CLI)
fde-impromptu-coach/            umbrella skill + the runtime
  SKILL.md                      full intent table, daily flow, install
  install.sh, uninstall.sh      install (venv, launchd, permissions, skill links) / remove
  link_skills.sh                links all seven skills into ~/.copilot/skills and ~/.claude/skills (--check, --remove)
  scripts/fde_coach.py          the CLI (build_parser() lists every command)
  scripts/fdecoach/             modules (app, questions, deck, answers, pronounce*, legato*, stage*, case*, library, learn, ...)
  scripts/tests/                unittest suite + features/*.feature (BDD scenarios)
  scripts/tools/                build_curriculum.py, build_passage_library.py
  assets/                       question bank, passages, TED talk catalogue (talks.json), case bank, learning path, learn starters
  references/                   rubrics and design notes the skills load on demand
fde-learn/                      the learning-track skill (SKILL.md, references/curriculum.md, coaching.md)
```

## Working on this repo

- **Tests.** From `fde-impromptu-coach/`: `python3 -m unittest discover -s scripts/tests` (on the Mac,
  `~/FDE-Impromptu/venv/bin/python`). Everything runs dry (`FDE_COACH_DRYRUN=1` in an isolated home), so it is
  safe anywhere; the two ffmpeg video-length tests need macOS fonts.
- **BDD first.** A behaviour change starts as a scenario in `scripts/tests/features/*.feature`, with exactly one
  Given / When / Then test named after it; the sync test fails when the two drift apart.
- **Skills.** Frontmatter must parse as YAML: a colon followed by a space inside an unquoted `description`
  breaks it, and GitHub Copilot or Claude Code then loads the skill with no description, so it never triggers. Keep each
  description under 1024 characters with the practice's name in the first sentence, and every `fde-coach`
  command a skill names must parse (`test_skill_routing.py` checks all of this).
- **Adding a skill.** Create `skills/<name>/SKILL.md`, then add it to `SKILLS` in `link_skills.sh`,
  `CLAUDE_SKILLS` in `scripts/fdecoach/config.py` and the tables above. The tests fail until all four agree.
- **Curriculum.** Edit `assets/learning_path.json`, then `python3 scripts/tools/build_curriculum.py`.
- **Talks.** `assets/talks.json` is the Weekend Stage curriculum: links, segment labels and times, delivery
  notes (60 words at most per talk), Take B prompts and Take C twists. `stage.validate_catalogue()` refuses a
  transcript field; `test_stage.py` runs it.
- **Cases.** `assets/case_bank.json` is the offline fallback (fictional companies, two follow-up sets each);
  `case.validate_bank()` refuses real company names, out-of-order seats and repeated situations; `test_case.py`
  runs it. Claude writes the daily case from the rubric in `references/case_design.md`.
- **Interview classics.** `assets/opener_bank.json` holds the ten probe cards (wordings, shape, trap, the assets
  each reads from); `case_classics.validate_opener_bank()` refuses a missing field, a wrong slot or text that fails
  Unslop, and `test_case_classics.py` runs it. The opener slide comes from the session, never from today's
  settings, so sessions recorded before it keep their timeline.
- **Passages.** Never hand-edit passage text; change `assets/passage_sources.json` and run
  `python3 scripts/tools/build_passage_library.py build` (`verify` re-checks every passage against its source).
- **Shipping.** Python stays 3.9-compatible and shell scripts bash 3.2-compatible (macOS defaults). Add a
  `CHANGELOG.md` entry. launchd runs the copy in `~/FDE-Impromptu/src`, so re-run `install.sh` on the Mac after
  changing runtime code.
