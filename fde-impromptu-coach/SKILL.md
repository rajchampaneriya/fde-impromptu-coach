---
name: fde-impromptu-coach
description: FDE Impromptu Coach for macOS, the umbrella skill for three daily speaking practices - impromptu (05:30, five surprise on-camera questions with exec slots and an exec answer key), pronunciation (05:45, pen method) and legato (06:00, connected speech), both reading verbatim public-domain passages, never AI-written text, plus a weekly Weekend Stage (a famous TED talk, three takes on camera) and a weekday Case Drill (a case story on camera, then follow-ups). Each keeps a streak guarded by reminders and calendar alerts. Use for installing, configuring, scheduling or troubleshooting the routine; streaks, missed practice, reminders, calendar alerts and YouTube uploads; the passage library and adding a book; exec mode and answer key settings; making practice harder or easier; or any FDE communication or speaking-practice request, even if the user does not name the skill. The impromptu, pronunciation, legato, stage and case skills are shorter entry points to one practice each; fde-learn is the learning track.
compatibility: macOS 12+ with Microsoft PowerPoint, QuickTime Player, Python 3.9+, GitHub Copilot or Claude Code, and optional Claude Code CLI for fresh question generation. YouTube upload needs a Google Cloud OAuth desktop client.
---

# FDE Impromptu Coach

A daily, 5-minute, on-camera impromptu speaking routine that trains the
communication and leadership moments of a Forward Deployed Engineer: executive
updates, bad news, pushback, discovery, trade-offs, ethics, influence. Every
question names its **listener**; exec slots (an executive or an account leader)
train the headline-first answer, and after recording an **exec answer key**
shows a model answer for every question (see *Exec mode and the answer key*). Two
5-minute audio practices follow it, both reading **verbatim paragraphs from
free public-domain books** (Thoreau, Twain, Tagore, Franklin, Gibran, Marcus
Aurelius, *The Art of Public Speaking* and more; `assets/passages.json`):

* **Pronunciation (pen method), 05:45**: the learner's due hard words plus the
  passage's own hard words, read three times (Round 2 with a pen between the teeth),
  ending with a passage-tailored closing question on the Session Complete slide.
* **Legato, 06:00**: breath and hum warm-up, a linking drill built from the
  passage ("turn it off" → tur-ni-toff), three reads (phrase map with breath
  marks and underlined joins, intoned, spoken clean), a 45-second
  impromptu response to the author, and a passage-tailored closing question on
  the Session Complete slide.

Everything is driven by one CLI. After installation it is at
`~/FDE-Impromptu/bin/fde-coach` (also linked as `~/.local/bin/fde-coach`).
Below, `fde-coach` means that path. If it does not exist, the skill is not
installed yet: see **Install** below.

**One skill per practice.** The repo ships seven skills, all linked into both
`~/.copilot/skills/` and `~/.claude/skills/` by the installer: this umbrella skill, `impromptu`,
`pronunciation`, `legato`, `stage`, `case` (short entry points for one practice each; the
user can type `/impromptu`, `/pronunciation`, `/legato`, `/stage`, `/case`, optionally with
`growth`, `real`, `status`, `history` and so on) and `fde-learn` (`/fde-learn`). Starting or checking one
practice belongs to its own skill; everything else (install, settings, Google,
the library, troubleshooting) stays here. `AGENTS.md` at the repo root has the
full intent map for GitHub Copilot and Claude Code.

## Ground rules (follow every time)

1. **Keep the surprise.** Never print or read out today's question texts before
   today is recorded, unless the user explicitly asks to see them. `status`,
   `generate` and `history` hide them on purpose; do not work around that (no
   `--reveal`, no opening the JSON or the deck text) unless asked.
2. **The streak comes first.** If automation fails, help the user record some
   other way today, then mark it with `fde-coach complete`. A day counts once it
   is marked recorded.
3. **Long commands run detached.** A session takes about 5.5 minutes plus saving,
   longer than a tool call should block. Always start it with
   `fde-coach session --detach`, then check `fde-coach status` afterwards.
4. **Videos stay private.** Never change `youtube.privacy_status` unless the user
   explicitly asks.
5. Today's questions can be replaced only **before** today is recorded.
6. **Never write or rewrite reading passages.** Pronunciation and legato text
   comes only from the passage library (built-in, verified against its source
   editions, or imported by the learner from a free book). Claude's only job
   there is coach notes for hard words. Don't paraphrase, shorten or "improve"
   a passage, and don't offer AI-written paragraphs unless the user explicitly
   asks for the legacy mode (`pronunciation.paragraph_source=claude`).
7. **Cold read.** Today's passage stays hidden until recorded (`generate` and
   `history` hide it); show it only when asked (`--reveal`).
8. **Model answers come after the attempt.** `fde-coach answers` refuses before
   today is recorded; never pass `--reveal` unless the user explicitly asks to
   see model answers first. Never write model answers into the chat for an
   unrecorded day.
9. **Stage talks are links, not text.** Weekend Stage uses TED talks (CC BY-NC-ND
   4.0): never download TED video or audio, never paste or summarise a
   transcript, never put TED's words into a deck or an upload. Take C's twist
   stays hidden until the weekend is recorded.
10. **Case Drill: follow-ups hidden, scores blind, companies fictional.** The
   follow-ups stay hidden until the day is recorded; the learner scores
   themselves before seeing the coach's scores; cases name fictional companies
   only, and Friday briefs and `case.private_names` stay in local config.
11. **Unslop before presenting.** Before any text written for the learner reaches them (deck
   slides, model answers, coach notes, case cards, scorecards, learn pages, chat replies), run
   the pass in `references/unslop.md`: scan for each numbered pattern, rewrite the violations,
   preserve meaning and tone. Verbatim passages, the learner's own words and literal strings
   are exempt. The headless generation prompts embed the same rules, so hidden deck or state
   text is never opened just to run the pass.

## What the user says → what to run

| User intent | Command |
|---|---|
| "Start my practice", "record today" | `fde-coach session --detach` (tell them: QuickTime starts, slides run 10 s intro + 5 × 60 s, then everything stops and saves by itself) |
| "Did I practise today?", "what's my streak?" | `fde-coach status` |
| "Show past sessions / questions" | `fde-coach history` (add `--limit N`) |
| "New questions for today", "make today about healthcare / a CISO audience" | `fde-coach generate --replace --brief "…"` (questions stay hidden; report categories and difficulty only) |
| "Open today's deck" | `fde-coach open` |
| "Too easy" / "too hard" | `fde-coach level --up` / `--down` (then `generate --replace` if today is not recorded yet) |
| "How should I have answered?", "model answers", "exec answer key" | `fde-coach answers --open` (today; `--date YYYY-MM-DD` for another day). Report the status; `pending`/`partial` fill in by themselves when Claude is reachable |
| "All my one-breath lines", "revise my headlines" | `fde-coach answers --index --open` |
| "Better model answers", "redo the answer key" | `fde-coach answers --regenerate --open` |
| "More exec practice" / "fewer exec slides" | `fde-coach config --set exec_mode.focus_slots=3` (0–5; then `generate --replace` if today is not recorded yet) |
| "Only executives, no account leaders" | `fde-coach config --set 'exec_mode.focus_audiences=["exec"]'` |
| "Longer / shorter headline window" | `fde-coach config --set exec_mode.headline_seconds=30` |
| "Turn exec mode off" / "no answer key" | `fde-coach config --set exec_mode.enabled=false` / `--set answer_key.enabled=false` |
| "Ennico mode", "speak like Cliff Ennico", "persuade without pressure" | `fde-coach config --set ennico_mode.enabled=true` (one Ennico slot a day; then `generate --replace` if today is not recorded yet). `ennico_mode.focus_slots=2` for two, `ennico_mode.enabled=false` to stop |
| "Remind me at another time", "run at 6:15" | `fde-coach config --set daily_time=06:15` (reinstalls the schedule) or `--set 'reminders.times=["07:00","12:00","20:00"]'` |
| "Only impromptu when I need it", "stop the daily impromptu" | `fde-coach config --set daily_enabled=false` (no 05:30 run, reminders or calendar alerts for impromptu; `fde-coach session --detach` still records on demand; `daily_enabled=true` brings the routine back) |
| "I recorded it myself / on my phone" | `fde-coach complete --video /path/to/file` (or `--no-video` if no usable file) |
| "Pronunciation practice", "pen method", "start pronunciation" | `fde-coach pronounce session --detach` (audio only, ~5 min: warm-up words, 3 rounds with the pen in Round 2, words again; auto-stops and saves) |
| "Add a hard word" (pronunciation) | `fde-coach pronounce words --add WORD` (repeat per word; `--remove WORD`, bare `words` lists the pool and what's due) |
| "Pronunciation streak / status / history" | `fde-coach pronounce status` / `pronounce history` |
| "Legato practice", "connected speech", "linking practice", "start legato" | `fde-coach legato session --detach` (audio only, ~5 min: breath & hum, linking drill, 3 reads, 45 s response; auto-stops and saves) |
| "Legato streak / status / history" | `fde-coach legato status` / `legato history` (add `--reveal` to show today's passage before recording) |
| "Use a specific passage", "read Walden today" | `fde-coach library list` (filter `--theme speaking\|story\|reflection\|india\|nature`, `--level 1-3`), then `fde-coach legato generate --replace --passage ID` (or `pronounce generate --replace --passage ID`) before recording |
| "Only speeches / Indian authors" | `fde-coach config --set 'legato.themes=["speaking"]'` (same key under `pronunciation`) |
| "Add a book", "use passages from <free book>" | Project Gutenberg: `fde-coach library import-gutenberg <ebook number>` (from gutenberg.org/ebooks/N; `--max 20 --theme speaking --year 1903`). Any text the user has the right to use: `fde-coach library import-file PATH --author A --title T [--url U]` |
| "Show a passage / where is it from" | `fde-coach library show ID` (credit, source link, text, target words) |
| "Flow felt choppy / too easy" (legato) | the after-session tap does it; it moves the flow level (1 short sentences … 3 long, winding ones) |
| "I've read this passage before", "same passage again" (legato or pronunciation) | `fde-coach legato passage --flag repeated` (or `pronounce passage …`), then `generate --replace` for that practice if today is not recorded; the passage stays away from both practices for 120 days |
| "This passage was too easy / too hard / useless" | `fde-coach legato passage --flag too-easy` (`too-hard`, `unhelpful`; or `pronounce passage …`). Too easy / hard sends it to the back of the queue; unhelpful keeps it away for a year. Not `fde-coach level`, which is impromptu's difficulty |
| "Upgrade my data" after an update | `fde-coach migrate` (install.sh runs it too; safe to repeat; backs up to `state.backup-*`) |
| "TED talk practice", "this weekend's talk", "weekend practice" | Use the **stage** skill: `fde-coach stage prep` (study page with TED's player), then `fde-coach stage session --detach` (three takes on camera, ~10 min) |
| "Weekend streak / which talks are coming" | `fde-coach stage status` / `fde-coach stage talks` |
| "Case practice", "mock case", "system design story", "today's case" | Use the **case** skill: `fde-coach case prep` (the case card), then `fde-coach case session --detach` (an interview classic first from Monday to Thursday, then the story, three follow-ups, question back, ~11 min) |
| "Interview classics", "practise tell me about yourself", "story coverage" | Use the **case** skill: `fde-coach case generate --classic 1` (the classic's number; the case stays), `fde-coach case growth --json` (opener measures, story coverage, self-evidence) |
| "Case blind spots", "growth report", "what should I work on?" | Use the **case** skill: `fde-coach case growth --json` (`--open` writes and opens the report page) |
| "I advanced after a real interview" | Use the **case** skill: ask for the date if needed, then `fde-coach case real <YYYY-MM-DD> --outcome advanced` |
| "I was declined after a real interview" | Use the **case** skill: ask for the date if needed, then `fde-coach case real <YYYY-MM-DD> --outcome declined` |
| "Move or stop Case Drill" | `fde-coach config --set case.time=07:00` or `--set 'case.days=["Mon","Wed","Fri"]'` (reinstalls the schedule), or `--set case.enabled=false` |
| "Move or stop Weekend Stage" | `fde-coach config --set stage.time=09:00` or `--set 'stage.days=["Sun"]'` (reinstalls the schedule), or `--set stage.enabled=false` |
| "Turn legato off / move it" | `fde-coach config --set legato.enabled=false` or `--set legato.daily_time=06:15` |
| "Legato (or pronunciation) only some days", "alternate days" | `fde-coach config --set 'legato.days=["Mon","Wed","Fri"]'` (same key under `pronunciation`): the run skips the other days, which never break the streak or raise an alert |
| "No camera on this Mac", "practise without video" | `fde-coach config --set recording.mode=none` — session runs the deck show only, still counts for the streak, no QuickTime/YouTube |
| "Upload didn't happen" | `fde-coach upload` |
| "Connect YouTube" | walk them through README.md → *Google setup*, then `fde-coach youtube-auth` |
| "Upload legato / pronunciation" | `fde-coach legato upload` / `fde-coach pronounce upload` |
| "Connect Google Calendar", "alert me if I miss" | README.md → *Google setup* (enable Google Calendar API), then `fde-coach calendar-auth` |
| "Change / stop the calendar alerts" | `fde-coach config --set 'google_calendar.popup_times=[…]'` or `google_calendar.enabled=false`, then `fde-coach calendar-sync` |
| "Something's broken" | `fde-coach doctor`, then `references/troubleshooting.md` |
| "/legato (or /impromptu, /pronunciation, /fde-learn) does nothing", "Copilot or Claude doesn't know my practices" | `fde-coach doctor` (lines *GitHub Copilot skills* and *Claude Code skills*), then `bash <clone>/fde-impromptu-coach/link_skills.sh` and reload the window or start a new session |
| "Today's learning topic", "ship today's topic", learning streak | Use the **fde-learn** skill (`fde-coach learn …`) |
| "Tell the coach about me" | `fde-coach config --set 'learner_context=…'` (background, target companies, weak spots; used for every future set) |

Settings live in `~/FDE-Impromptu/config.json`; `fde-coach config` prints them.

## How today's questions are made

- **Automatic (default, surprise preserved):** at 05:30 the scheduler runs
  `claude -p` headless with the rubric in `references/question_design.md`, the
  day's plan (5 competencies, least-practised first; difficulty ramp; a listener
  for each exec-focus slot) and the full question history. Every candidate is
  novelty-checked against all past questions and the built-in bank, and checked
  for the slot's listener; rejects are retried once, then backfilled from the
  144-question curated bank (`assets/question_bank.json`, every question
  annotated with its listener). A deck is always produced, even offline.
- **Difficulty:** level 1–5, starting at 2 and rising one level every 6 recorded
  sessions; each day ramps L, L, L+1, L+1, L+2; constraint twists from level 3;
  framework hints disappear after level 2; the after-session "too easy / too
  hard" tap and `fde-coach level` shift the level.
- **Hand-authored (only when the user wants to write or see the questions):**
  1. `fde-coach plan` → JSON with today's slots, level, rubric path, recent past
     questions and the file path to write.
  2. Read `references/question_design.md`, then write
     `{"questions": [{slot, category, difficulty, format, text, constraint, coach_note}, …]}`
     to `write_json_to`, matching every slot's category and difficulty.
  3. Run the `then_run` command (`fde-coach build --questions … --replace`).
     It prints any rejected items (too similar to the past, wrong length); those
     slots are filled from the bank. Rewrite and rebuild if the user wants their
     own text in every slot.

## Exec mode and the answer key

The learner's growth area (feedback from a senior architect): pitching the
message for the receiver. Technical peers value deep, well-reasoned answers;
executives and account leaders want **what has to happen (or has happened), and
an offer to go into detail**.

- **Listener on every slide:** "TO CFO · cares about return on the money spent".
- **Exec slots** (`exec_mode`): `focus_slots` (default 2) of the five slots get a
  listener from `focus_audiences` (`exec`, `account_leader`). Any question whose
  listener is in `exec_mode.audiences` becomes an exec slide: a 25-second
  **headline window** (`headline_seconds`), the shape *Headline → So what → What
  I need → Offer detail* on the slide at every level, an "Offer, then stop" cue
  at 20 s, then a **reply slide**: "Thanks, that's all I needed." (10 s, trains
  stopping), "What's the biggest risk?" (20 s) or "What do you need from me?"
  (15 s), weighted by `reply_weights`. The recorder, chapters and prompts use the
  real timeline (`deck.timeline`).
- **Exec answer key** (`answer_key`, `fdecoach/answers.py`): when a session is
  marked recorded, a background `claude -p` call writes a model answer for every
  question from `references/answer_design.md`: one-breath headline, the
  20–70-word exec answer tagged by move, the detail to hold back and offer, the
  trap (what the technical-peer answer does wrong here) and, for exec replies,
  the next 20 seconds. Answers are validated (word limits, move order) and
  rejects retried once. The page (`~/FDE-Impromptu/answers/DATE_Exec-Answer-Key.html`)
  opens when the practice chain (FDE → pronunciation → legato) ends, so it never
  interrupts a slide show. Each card has a **Say it back** drill (answer blurs,
  25-second bar, then compare). Offline, the page still opens with the coach
  note and a fill-in exec shape; the 15-minute tick fills in the model answers
  later. `answers/index.html` collects every day's one-breath lines.

## Ennico mode

Off by default (`ennico_mode.enabled`). It trains persuasion without pressure in
Cliff Ennico's shape, *Ask → Fear or passion → Fix → After → Verdict*, for
listeners who can say no but are not executives or account leaders: frontline
leads, managers, procurement, legal, the learner's own team, a peer team's tech
lead or an interviewer. Rubric and design: `references/ennico_design.md`.

- **Ennico slots:** `focus_slots` (default 1) of the five slots ask for the
  format `ennico`, never a slot holding an exec listener. Claude writes them from
  the *Ennico slots* section of `references/question_design.md`; a question in
  another format is rejected and the slot is filled from the 13 Ennico questions
  in the bank (one or more per competency except executive communication).
- **On the slide:** the Ennico shape at every level (`show_shape_hint`), a
  "Land the verdict" cue at 0:45 (`wrap_up_cue`) and the six checks in the
  speaker notes.
- **In the answer key:** the exec ladder stays, and the card adds the Ennico
  answer (5 or 6 tagged sentences, 45 to 130 words, opening with a question and
  ending on a verdict of 12 words at most) and the six checks to score the take,
  0 to 2 each.

## How the reading passages are chosen

- **Library** (`fdecoach/library.py`): 56 built-in passages (50–130 words, pre-1929
  works whose authors and translators died before 1956), each with author,
  work, year, section, source link (Standard Ebooks or Project Gutenberg),
  theme, level and five hand-written pronunciation notes. Learners add more with
  `library import-gutenberg` / `import-file` (stored in `~/FDE-Impromptu/library/`).
  `scripts/tools/build_passage_library.py verify` re-downloads the source
  editions and checks every built-in passage is verbatim.
- **One reading history for both practices** (`library.choose`): a passage read
  in pronunciation counts as read in legato, and the other way round. Never-read
  passages come first; then none within 30 days of its last read in either
  practice or within 60 sessions of the same practice; each practice serves
  every passage equally often; a replaced passage never comes straight back.
  The after-session list (or `passage --flag`) flags a passage: read it recently
  keeps it away for 120 days, not useful for a year, too easy / too hard sends
  it to the back of the queue. Each session records its `selection.tier`.
- **Legato**: the passage nearest the learner's flow level (starts at 1; Choppy
  steps down, Smooth steps up, +1 after 7 sessions at a level, never up while a
  Choppy is among the last 3 taps). The 45-second response prompt comes from
  42 (`assets/legato_prompts.json`), none repeated within 14 sessions. Breath
  marks and linking chains are computed from the text (`fdecoach/legato.py`),
  not generated. No audio clean-up for legato or pronunciation.
- **Pronunciation** (default `paragraph_source=library`): prefers a passage that
  contains the learner's due words; up to 3 due words lead the warm-up list,
  then the passage's own hard words (6 words total). Coach notes come from the
  library; Claude is called only to mark up words that have none
  (`references/pronunciation_annotation.md`). Offline it still works (plain words).

## The daily flow (for explaining it to the user)

1. **05:30** launchd runs `fde-coach daily`: builds the deck
   (`~/FDE-Impromptu/decks/YYYY-MM-DD_FDE-Impromptu.pptx`), opens it in
   PowerPoint with the thumbnail pane collapsed (so the questions are not
   spoiled), posts a notification, adds an Apple Reminders item, makes sure the
   Google Calendar missed-practice events exist for today and the next two days,
   and asks **Start now / Snooze / Later**.
2. **Start** (dialog button, double-click `~/FDE-Impromptu/Start Practice.command`,
   or ask GitHub Copilot or Claude Code): QuickTime starts a camera recording, the slide show starts,
   each slide's bar runs and auto-advances (60 s; exec slides 25 s, then the
   reply slide), the recording stops and is
   saved to `~/Movies/FDE-Impromptu/`, the streak updates, the Reminders item is
   completed, today's Google Calendar event is deleted (so its alerts never
   fire), the exec answer key starts writing in the background and the video
   uploads privately to YouTube with the questions and chapter marks in the
   description.
3. **05:45 / 06:00** the pronunciation and legato agents build their decks and
   ask to start. Finishing one practice offers the next (FDE → pronunciation →
   legato), so one "Start now" can run all three back to back. When the chain
   ends, the exec answer key opens in the browser.
4. **Every 15 minutes** a second agent catches up a missed 05:30 run (Mac was
   asleep), shows escalating reminders at the configured times until the day is
   recorded (last call at 22:00, quiet after 22:45), keeps every practice's
   calendar events rolling forward, retries failed uploads and fills in answer
   keys Claude could not write at the time. Google Calendar alerts
   (07:30, 12:30, 18:00, 21:30 + an email) reach the phone, browser or inbox
   only on unrecorded days, even when the Mac is closed.

## Install

From a clone of the whole repo, outside `~/.copilot/skills`, `~/.claude/skills`
and Documents/Desktop/Downloads (macOS blocks background jobs there):

```bash
git clone https://github.com/rajchampaneriya/fde-impromptu-coach ~/Code/fde-impromptu-coach
bash ~/Code/fde-impromptu-coach/fde-impromptu-coach/install.sh
```

It creates a Python virtual environment in `~/FDE-Impromptu/venv`, installs
`requirements.txt`, writes the launcher, installs the launchd agents, links all
seven skills into `~/.copilot/skills/` and `~/.claude/skills/` (`link_skills.sh`:
both agents look only at `<skills-dir>/<name>/SKILL.md`, so a clone *inside*
either folder is invisible to them) and triggers every macOS permission prompt (Automation for
QuickTime, PowerPoint and Reminders; camera and microphone for QuickTime;
notifications). Tell the user to click **OK / Allow** on each. Then `fde-coach doctor` should be all `[ok]`
except YouTube until it is connected. README.md has the full guide, including
YouTube setup and an optional `pmset` wake schedule.

## Files

- `../AGENTS.md` — intent map for every skill and the repo's working rules (`../CLAUDE.md` imports it)
- `../skills/{impromptu,pronunciation,legato,stage,case}/SKILL.md` — one-practice entry points; `link_skills.sh` links
  them, this skill and `fde-learn` into `~/.copilot/skills` and `~/.claude/skills` (`--check`, `--remove`)
- `scripts/fde_coach.py` — CLI (`--help` lists all commands)
- `scripts/fdecoach/` — modules: `app` (flows), `questions` (plan, listeners, exec mode), `deck`
  (incl. exec and reply slides, `timeline`), `answers` (exec answer key), `recorder`,
  `macos` (AppleScript), `youtube`, `gcal` (Google Calendar missed-practice alerts),
  `scheduler` (launchd), `state`, `config`; the audio practices share
  `practice` (build/record/video/upload/calendar engine) and `audio` (ffmpeg);
  pronunciation: `pronounce` (words + passage), `pronounce_deck`,
  `pronounce_session`; legato: `legato` (breath groups, links, choice),
  `legato_deck`, `legato_session`; `library` (public-domain passages, imports)
- `scripts/tools/build_passage_library.py` — builds and `verify`s `assets/passages.json`
  from `assets/passage_sources.json` + `assets/passage_annotations.json`
- `scripts/tests/` — `~/FDE-Impromptu/venv/bin/python -m unittest discover -s scripts/tests` (dry-run, safe anywhere; needs the venv because the CLI imports `pptx`)
- `scripts/tests/features/*.feature` — Gherkin scenarios for exec mode, the answer key and Ennico mode;
  `test_exec_mode.py` and `test_ennico_mode.py` have one Given/When/Then test per scenario and fail if the two drift apart
- `references/unslop.md` — the Unslop pass: numbered rules every skill runs on text before it reaches the learner
- `references/question_design.md` — question rubric and JSON schema (incl. listeners and exec slots)
- `references/answer_design.md` — exec answer key rubric and JSON schema (incl. the Ennico answer)
- `references/ennico_design.md` — Ennico mode: the shape, the six-check rubric, where Ennico slots go
- `references/pronunciation_design.md` — legacy (AI-written) paragraph rubric and JSON schema
- `references/pronunciation_annotation.md` — coach-note rubric for library mode (Claude marks up words only)
- `references/legato_design.md` — legato practice design: drills, marks, levels, research basis
- `references/passage_sources.md` — passage library policy, sources, licences, verifying and importing
- `references/pronunciation_plan.md` — pronunciation practice design plan
- `references/case_design.md` — Case Drill design: spine, phases, deck, cases, scoring; holds the case-writing rubric
- `references/troubleshooting.md` — symptoms → fixes
- `references/plan.md` — design plan, risks found in validation, and fixes
