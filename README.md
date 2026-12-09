# FDE Impromptu Coach

An Agent Skill set for GitHub Copilot and Claude Code that trains you to speak clearly, on camera, without a script. Five minutes every morning. Forever.

Plus two short voice drills that read **real passages by human writers from free, public-domain books** (never AI-written text): **pronunciation** with the pen method, and **legato**, smooth connected speech.

![Architecture](architecture.png)

## The Problem

Customer meetings throw surprise questions at you. Interviews demand instant, structured answers. Bad news needs a calm voice.

Most engineers never practice unscripted speaking. The skill rusts.

## Why This Skill Exists

Great communicators practice daily. Daily practice needs discipline nobody has.

This skill removes the discipline tax. It builds the deck, runs the timer, records the video, tracks the streak, and nags you when you skip — all by itself.

## How to Use It

1. **Install** — clone this repo outside `~/.copilot/skills` and `~/.claude/skills` (e.g. `~/Code/fde-impromptu-coach`),
   then run `bash fde-impromptu-coach/install.sh`. It links every skill into `~/.copilot/skills` and `~/.claude/skills`, so
   the slash commands below work in any GitHub Copilot or Claude Code session
2. **Every morning at 05:30** — a deck with 5 surprise questions opens itself
3. **Click Start** — QuickTime records you; each question gets 60 seconds; everything stops and saves automatically
4. **Your video uploads privately** to YouTube, with chapter marks
5. **Talk to GitHub Copilot or Claude Code any time** — "start my practice", "what's my streak?", "make today harder", or type a slash command:

| Command | Practice |
|---|---|
| `/impromptu` (`status`, `answers`, `harder`, `brief <topic>` …) | 5 surprise on-camera questions, then the exec answer key |
| `/pronunciation` (`status`, `words`, `add <word>` …) | the pen method |
| `/legato` (`status`, `history`, `passage <id>` …) | smooth, connected speech |
| `/stage` (`prep`, `status`, `segment <M:SS> <M:SS>`, `talks` …) | Weekend Stage: a famous TED talk, three takes on camera |
| `/case` (`prep`, `score`, `scorecard`, `redo`, `review`, `classic <n>`, `export` …) | Case Drill: one case story a weekday on camera, an interview classic first, three hidden follow-ups, scored |
| `/fde-learn` (`today`, `hint`, `ship <link>` …) | the daily learning track |
| `/fde-impromptu-coach` | set-up, settings, Google, the passage library, troubleshooting |

A command missing? `fde-coach doctor` checks the skills, and `bash fde-impromptu-coach/link_skills.sh` links them.
[`AGENTS.md`](AGENTS.md) maps what you say to the skill and command, for GitHub Copilot, Claude Code and other coding agents.

Then, if you want, keep going:

6. **Pronunciation (05:45)**: your hard words plus a passage from Thoreau, Twain, Tagore, Franklin… read three times, once with a pen between your teeth
7. **Legato (06:00)**: breath and hum, a linking drill from the passage (*turn it off → tur-ni-toff*), three reads with breath marks, then a 45-second impromptu response to the author
8. **Add any free book**: `fde-coach library import-gutenberg <number>`
9. **Weekend Stage (Saturday 08:00)**: one famous TED talk a weekend, studied, then three takes on camera
10. **Case Drill (weekdays 06:30)**: one analytics or applied-AI case, told on camera, defended against three follow-ups,
    opened Monday to Thursday by one of the ten classic interview questions

Miss a day? Reminders escalate on your Mac, iPhone, and calendar until you record.

## New: Case Drill, one case story a weekday

Interviews for Forward Deployed Engineer, architect and AI engineer roles judge the back-and-forth, not the
monologue. Every weekday at 06:30 a case card opens: a fictional company, the domain and its metrics, the
situation, the messy data, one hard constraint and the listener. Ten minutes to prepare, then about eleven on camera:

- The story, with the seven-beat spine on screen: Hook, Headline, then CARE (Clarity, Alignment, Reality,
  Execution), then an Open loop that invites the listener in. Six minutes in phase 1, five with an interruption in
  phase 2, a cold boardroom in phase 3.
- Three follow-ups you see only on their slides, 75 seconds each: the listener's seat (money, risk), a technical
  skeptic (evals, failure modes, cost), and people or the domain (adoption, regulation). Then one question back.
- Friday is your own story, anonymized, from your local config. Weekends never break the weekday streak.
- Saturday: the week's weakest case again, against three new follow-ups. Sunday: a review page with 8-week trends,
  your weak spot and next week's one focus, no camera. Phases move up only when their gate is met.
- Calibration and safety: log a mentor's scores (`fde-coach case human-score`) and the review shows how often you,
  the coach and humans agree; names in `case.private_names` are flagged and never reach Claude.
  `fde-coach case export --since <date> --out questions.csv` writes CSV for your job-hunt tracker's Questions and
  Stories (`--stories`) tabs.
- Then the scorecard: a transcript made on your Mac (mlx-whisper or whisper.cpp; audio never leaves it), words per
  minute, fillers, time to headline, longest pause and seconds per follow-up, your six blind scores, then the
  coach's with a quote from your transcript as evidence, the one fix for tomorrow's intro and a top-1% model answer.

Claude writes each case from the rubric in `references/case_design.md` and checks it against your history; offline,
46 fictional cases in ten domains take over.

```bash
fde-coach case prep                                           # today's case card
fde-coach case session --detach                               # on camera, about 11 minutes
fde-coach case generate --replace --brief "Databricks FDE"    # target an interview before recording
fde-coach case score --self 3,4,2,3,3,4 --fix "Headline first"  # blind, then the coach's scores
fde-coach case scorecard --open                               # evidence, metrics, the model answer
```

## New: interview classics inside Case Drill

Every interview loop asks the same ten questions: tell us about yourself, strengths and weaknesses, why here, five
years out, why you, a challenge, your best achievement, why you're leaving, stress, and "any questions for us?". A
script per question breaks on a new wording or a follow-up. So Case Drill practises what every good answer reads
from: your positioning line, stories with numbers, honest evidence of how you grow, and a reason for the company.

- Monday to Thursday, one classic opens the case on its own slide, hidden until it appears: 90 seconds to a
  recruiter in phase 1, 75 to a hiring manager in phase 2, 60 to a VP and a Chief Architect in phase 3. The first of
  the week is always "Tell us about yourself"; the others come back on a spaced schedule, each time in new words.
- Friday's story is told as the answer to "a challenge" or "your best achievement", whichever your stories cover
  less, and its question back is the interviewer's "Do you have any questions for us?".
- You score the opener blind (`--opener 3`), apart from the six case scores. The coach adds a quote as evidence,
  four moves (answer first, proof with a number, fits the receiver, bridge), the classic's trap and a model answer
  of at most 60 words built from your own facts. A strengths or stress answer is checked against your growth data
  ("You named X. Your data shows Y."), and an answer recited from last time is flagged.
- `fde-coach case growth` shows story coverage (which classics have a strong story and which have none) and when
  each classic comes back. The export adds every opener to the tracker's Motivation & fit rows.

```bash
fde-coach config --set 'case.positioning=I turn messy legacy rules into working AI systems.'  # stays on your Mac
fde-coach case generate --classic 5          # make today's opener "Why should we hire you?"
fde-coach case score --self 3,4,2,3,3,4 --opener 3 --fix "Headline first"
fde-coach case growth                        # story coverage and the rotation
fde-coach config --set case.opener.enabled=false   # no openers
```

## New: Weekend Stage, one famous TED talk a weekend

Reciting a talk trains memory. Stealing **one delivery move a week** and using it on your own material trains
delivery. Ten talks on ten subjects, easiest to hardest: Matt Cutts, Rebecca Okamoto, Julian Treasure, Simon Sinek,
Dan Pink, Hans Rosling, Sir Ken Robinson, Brené Brown, Chimamanda Ngozi Adichie and Bryan Stevenson.

- **Study, off camera (about 25 minutes).** At 08:00 on Saturday a prep page opens with TED's own player, the
  segment to learn and three passes over it: normal, muted (watch the body), eyes closed (hear the voice). Write a
  beat sheet of 5–7 keywords, then shadow the segment twice with headphones.
- **Three takes, on camera (about 10 minutes).** *Take A · Mirror*: the segment, as the speaker would do it.
  *Take B · Make it yours*: the same move on your own FDE material, for the listener on the slide. *Take C ·
  Pressure*: a twist you see only on its slide. QuickTime records, everything stops and saves by itself, and the
  video uploads privately.
- **A weekly streak.** Sunday 08:00 catches a missed Saturday; a calendar alert waits on Sunday evening.

TED talks are licensed CC BY-NC-ND 4.0, so the coach keeps links, segment times and delivery notes in its own
words: it never downloads TED video, never copies a transcript, and your upload is your camera recording with a
credit line.

```bash
fde-coach stage prep                                  # this weekend's talk and its prep page
fde-coach stage segment --start 2:05 --end 5:10       # save the segment you found on the first watch
fde-coach stage session --detach                      # the three takes
```

## New: exec slots and the exec answer key

Deep, careful answers win technical peers. Executives and account leaders want something else: **what has to
happen (or has happened), and an offer to go into detail.** Two of each morning's five questions now train that:

- **The listener is on the slide**: *TO CFO · cares about return on the money spent*.
- **A 25-second headline window** with the shape on screen: *Headline → So what → What I need → Offer detail*.
- **Then they reply**, on a slide of its own: *"Thanks, that's all I needed."* (stop, and hold the silence),
  *"What's the biggest risk?"* or *"What do you need from me?"* (one level deeper, then stop).

After you record, **the exec answer key** opens in your browser: for every question, the one-breath headline, the
25-second answer with each sentence tagged by its move, the detail to hold back and offer if asked, and the trap (what
the technical-peer answer gets wrong for this listener). **Say it back** blurs the answer and runs the timer while you
say it in your own words. Every day's one-breath lines collect on one revision page.

```bash
fde-coach answers --open                          # today's answer key (after you record)
fde-coach config --set exec_mode.focus_slots=3    # more exec practice
```

## New: Ennico mode, persuasion without pressure

Some listeners can say no and are not executives: a shift lead, a procurement manager, a peer team's tech lead.
Turn on Ennico mode and one of the five questions trains persuading them in Cliff Ennico's shape:
*Ask → Fear or passion → Fix → After → Verdict*. Open with a question about their world, name the fear or passion
you can fix, show the fix and the better day after, then land a one-line verdict. The slide carries the shape and a
**Land the verdict** cue, and the answer key adds the Ennico answer and six checks to score your take
([rubric](fde-impromptu-coach/references/ennico_design.md)).

```bash
fde-coach config --set ennico_mode.enabled=true   # one Ennico slot a day
```

## New: FDE Learn, a daily first-principles learning track

A second skill in this repo, [`fde-learn`](fde-learn/README.md). At **05:50** a topic drops into your public
learning repo, and at **06:00** Google Calendar shows the whole task. You learn it, build it (a notebook, code or
an Excalidraw diagram) and explain it on a ≤5-minute YouTube video, then ship with
`fde-coach learn done --video <link>`. Each topic gets the mornings its estimate needs (one to three), and each
project ends with an article published on rajc.work. 53 topics in 6 projects take you from "measure your agent"
through grounding (embeddings and an ontology), evals that run in CI, a production-shaped agent (MCP, a managed
runtime, a React approval console, Cedar policy) and the model internals that change decisions, to a rehearsed
customer engagement: about 114 hours, or 3 to 4 months at 8 hours a week. Maths arrives only when a project needs
it. Ollama runs everything locally by default; from project 3, cloud runs get one hard, capped budget per project.

```bash
fde-coach learn init --repo ~/Code/continuous-learning
```

## Supported Tools

- Claude Code
- Microsoft PowerPoint (full automation) or Apple Keynote (manual advance)
- QuickTime Player (camera + microphone required)
- YouTube — private uploads only
- ffmpeg for the audio practices' videos (`brew install ffmpeg`)
- Standard Ebooks and Project Gutenberg for the reading passages (public domain)
- TED.com for Weekend Stage: TED's embedded player and links only (CC BY-NC-ND 4.0; nothing is downloaded)
- Apple Reminders + Google Calendar for streak protection
- For FDE Learn: git (a clone of your public learning repo), Ollama, uv, VS Code + Jupyter, Excalidraw
- **macOS only**
