# FDE Impromptu Coach

FDE Impromptu Coach is a set of Agent Skills for GitHub Copilot and Claude Code. It trains a Forward Deployed
Engineer (FDE) to speak without a script. It runs on a Mac. At the scheduled time it builds a slide deck and asks if
you want to start. It records you while the slides run, saves the recording and counts your streak.

![Architecture diagram. launchd or a slash command starts the fde-coach CLI, which writes the content, builds a deck, records you with QuickTime, and then saves and scores the recording. Claude, YouTube, Google Calendar and GitHub are optional online services.](architecture.png)

## The practices

| Practice | When | What you do |
|---|---|---|
| Impromptu | Every day at 05:30 | You answer five questions you have never seen, on camera, in about five minutes. Then you read model answers. |
| Pronunciation | Every day at 05:45 | You read your hard words and a book passage aloud, once with a pen between your teeth. |
| Legato | Every day at 06:00 | You read a book passage as connected speech, then answer its author for 45 seconds. |
| Case Drill | Monday to Friday at 06:30 | You tell one analytics or applied-AI case on camera, answer three hidden follow-ups and score yourself. |
| Weekend Stage | Saturday at 08:00 | You study one famous TED talk, then record three takes. |
| FDE Learn | Monday to Saturday at 05:50 | You build one small AI topic, explain it on video and publish it to your own repo. |

Pronunciation and legato read verbatim passages from public-domain books. The coach never writes or edits a passage.

## Why it exists

Customers ask FDEs questions they have not prepared for, and interviewers do the same. Daily practice is hard to keep
up when every session needs new questions, a timer and a camera. The coach supplies them. It writes the questions,
builds the deck, runs the timer, records the video and counts the streak. If you miss a practice, it reminds you
until you record.

## Install

You need macOS 12 or later, Python 3.9 or later, Microsoft PowerPoint, and either GitHub Copilot or Claude Code. Clone
the repo outside `~/.copilot/skills` and `~/.claude/skills`, then run the installer:

```bash
git clone https://github.com/rajchampaneriya/fde-impromptu-coach ~/Code/fde-impromptu-coach
bash ~/Code/fde-impromptu-coach/fde-impromptu-coach/install.sh
```

You can also install a tested version from the
[releases page](https://github.com/rajchampaneriya/fde-impromptu-coach/releases). The
[full guide](fde-impromptu-coach/README.md#install-from-a-release) has the commands.

The installer links every skill into `~/.copilot/skills` and `~/.claude/skills`, so the slash commands below work in
any GitHub Copilot or Claude Code session. The [full guide](fde-impromptu-coach/README.md) covers macOS permissions,
the Google set-up, every setting and uninstalling.

## Use it

1. At 05:30 a deck with five new questions opens, and a dialog asks if you want to start.
2. Click **Start now**. QuickTime records you while the slides run. The recording stops and saves by itself.
3. The video uploads to YouTube as a private video with chapter marks.
4. Pronunciation and legato follow if you accept them. Then the exec answer key opens in your browser.

At any other time, tell GitHub Copilot or Claude Code what you want ("start my practice", "what's my streak?", "make
today harder"), or type a slash command:

| Command | Arguments you can add |
|---|---|
| `/impromptu` | `status`, `answers`, `harder`, `easier`, `brief <topic>`, `history` |
| `/pronunciation` | `status`, `words`, `add <word>`, `passage <id>`, `history` |
| `/legato` | `status`, `passage <id>`, `themes <theme>`, `history` |
| `/stage` | `prep`, `status`, `segment <M:SS> <M:SS>`, `talks`, `history` |
| `/case` | `prep`, `score`, `scorecard`, `redo`, `review`, `growth`, `classic <n>`, `export`, `status` |
| `/fde-learn` | `today`, `hint`, `check`, `ship <link>`, `next`, `status` |
| `/fde-impromptu-coach` | None. It handles set-up, settings, Google, the passage library and troubleshooting. |

If a command is missing, `fde-coach doctor` checks the skills and `bash fde-impromptu-coach/link_skills.sh` links
them. [`AGENTS.md`](AGENTS.md) maps what you say to the skill and the command for every coding agent.

If you miss an impromptu session, the Mac reminds you up to eight times that day. Apple Reminders shows the reminder
on your iPhone, and Google Calendar alerts you even when the Mac is closed.

## Impromptu

### Exec slots and the answer key

Technical peers value a deep, reasoned answer. Executives and account leaders want to hear what has to happen, or
what has happened, and then an offer of the detail. Two of each morning's five questions train the second kind of
answer.

- **The slide names the listener.** One example is `TO CFO · cares about return on the money spent`.
- **You get a 25-second headline window.** The slide shows the four parts of the answer: Headline, So what, What I
  need, Offer detail.
- **The listener replies on the next slide.** After "Thanks, that's all I needed." you stop talking. After "What's
  the biggest risk?" or "What do you need from me?" you answer that one question and stop.

After you record, the exec answer key opens in your browser. For every question it shows a one-sentence headline, a
25-second answer, the detail to offer if the listener asks, and the mistake a technical answer makes with this
listener. **Say it back** blurs the answer and runs the timer while you repeat it in your own words. One index page
collects the headline from every question you have answered.

```bash
fde-coach answers --open                          # today's answer key, after you record
fde-coach config --set exec_mode.focus_slots=3    # three exec questions a day
```

### Ennico mode

Some listeners can say no but are not executives. A shift lead, a procurement manager and another team's tech lead
are examples. Ennico mode turns one of the five questions into practice at persuading them, in the order Cliff Ennico
uses: Ask, Fear or passion, Fix, After, Verdict. You open with a question about their work. You name the fear or
passion you can do something about. You show the fix and what their day looks like afterwards. You end on one short
line.

The slide shows the five steps. The answer key adds an Ennico answer and six checks to score your take
([rubric](fde-impromptu-coach/references/ennico_design.md)).

```bash
fde-coach config --set ennico_mode.enabled=true   # one Ennico slot a day
```

## Case Drill

Interviews for Forward Deployed Engineer, architect and AI engineer roles test how you handle follow-up questions.
Case Drill trains that every weekday. A case card describes a fictional company, its domain and metrics, the
situation, the state of the data, one hard constraint and the listener. You prepare for 10 minutes and record for
about 12.

1. **You tell the story in seven beats.** They are Hook, Headline, Clarity, Alignment, Reality, Execution and Open
   loop. The middle four form the CARE framework. Phase 1 gives you six minutes with the beats on screen. Phase 2
   gives you five minutes with one interruption. Phase 3 shows you the case for the first time on camera.
2. **You answer three follow-ups.** You see each one only on its slide and have 75 seconds for it. The first comes
   from the listener and is about money or risk. The second comes from a technical skeptic and is about evals, failure
   modes or cost. The third is about people or the domain. Then you ask the listener one question back.
3. **You score yourself before you see the coach's scores.** The coach transcribes the recording on your Mac with
   mlx-whisper or whisper.cpp, so no transcription service gets the audio. The scorecard shows your six scores, the
   coach's six scores with a quote from your transcript for each, your words per minute, fillers and time to headline,
   one fix for tomorrow and a model answer.

On Friday you tell a real story of your own, anonymized, from your local config. Saturday offers the week's weakest
case again with three new follow-ups. Sunday opens a review page with 8-week trends and one focus for next week.
Weekends never break the weekday streak, and you move up a phase only when you meet its gate.

Claude writes each case from the rubric in
[`case_design.md`](fde-impromptu-coach/references/case_design.md) and checks it against your history. Without Claude,
the coach uses a bank of 46 fictional cases in ten domains. Client and employer names that you list in
`case.private_names` are flagged on the scorecard and removed before Claude sees a transcript. You can log a mentor's
scores, and the Sunday review shows how often you, the coach and your mentor agree.

```bash
fde-coach case prep                                             # today's case card
fde-coach case session --detach                                 # record, about 12 minutes
fde-coach case generate --replace --brief "Databricks FDE"      # aim today's case at an interview
fde-coach case score --self 3,4,2,3,3,4 --fix "Headline first"  # score yourself, then see the coach's scores
fde-coach case scorecard --open                                 # the evidence, the metrics and the model answer
fde-coach case human-score 2026-11-11 --scores 3,3,4,2,3,3 --by "Mentor"
fde-coach case export --since 2026-11-01 --out questions.csv    # CSV for a job tracker
```

### Interview classics

Case Drill also practises ten common interview questions: tell us about yourself, strengths and weaknesses, why here,
five years from now, why you, a challenge, your best achievement, why you are leaving, stress, and "any questions for
us?". A memorized script fails when the wording changes. You practise the material that every answer draws on: a
one-sentence positioning line, stories with numbers, evidence of how you improve, and a reason for the company.

- **One classic opens the case from Monday to Thursday.** It stays hidden until its slide. You have 90 seconds with a
  recruiter in phase 1, 75 with a hiring manager in phase 2, and 60 with a VP and a Chief Architect in phase 3. The
  first one each week is "Tell us about yourself". The others return on a spaced schedule in new words.
- **Friday's story answers a classic.** It is "a challenge" or "your best achievement", whichever your stories cover
  less. Its last slide is the interviewer's "Do you have any questions for us?".
- **The opener has its own score.** The coach quotes your answer, checks four moves (answer first, proof with a
  number, fits the listener, bridge to the role) and writes a model answer of at most 60 words from your own facts. It
  compares a strengths or stress answer with your practice data and tells you when you repeat last time's answer.

```bash
fde-coach config --set 'case.positioning=I turn messy legacy rules into working AI systems.'  # saved on your Mac
fde-coach case generate --classic 5                    # today's opener becomes "Why should we hire you?"
fde-coach case score --self 3,4,2,3,3,4 --opener 3 --fix "Headline first"
fde-coach case growth                                  # story coverage and the rotation
fde-coach config --set case.opener.enabled=false       # no openers
```

## Weekend Stage

Each weekend you take one delivery move from a famous TED talk and use it on your own material. There are ten talks on
ten subjects, ordered from easiest to hardest: Matt Cutts, Rebecca Okamoto, Julian Treasure, Simon Sinek, Dan Pink,
Hans Rosling, Sir Ken Robinson, Brené Brown, Chimamanda Ngozi Adichie and Bryan Stevenson.

1. **Study for about 25 minutes, off camera.** On Saturday at 08:00 a page opens with TED's own player and the segment
   to learn. You watch the segment three times: once as it is, once muted to see the body, and once with your eyes
   closed to hear the voice. You write a beat sheet of 5 to 7 keywords, then speak along with the segment twice,
   wearing headphones.
2. **Record three takes in about 10 minutes.** Take A repeats the segment the way the speaker does it. Take B uses the
   same move on your own FDE material, for the listener on the slide. Take C adds a twist that you see only on its
   slide. The recording stops and saves by itself, and the video uploads as private.

The streak counts weekends. Sunday at 08:00 catches a missed Saturday, and a calendar alert follows on Sunday evening.

TED talks are licensed CC BY-NC-ND 4.0. The coach stores links, segment times and its own notes about delivery. It
never downloads TED video and never copies a transcript. Your upload is your own camera recording with a credit line.

```bash
fde-coach stage prep                                  # this weekend's talk and its study page
fde-coach stage segment --start 2:05 --end 5:10       # save the segment you found on the first watch
fde-coach stage session --detach                      # the three takes
```

## Pronunciation and legato

Pronunciation reads your due hard words and a passage three times. In the second reading you hold a pen between your
teeth. Words you find hard come back the next day, and easy words come back after longer gaps.

Legato trains speech without gaps between words. It starts with breathing and humming, then a linking drill from the
passage ("turn it off" becomes "tur-ni-toff"). You read the passage three times with breath marks, then answer the
author for 45 seconds.

The library has 224 passages from 155 public-domain works by 108 writers, including Thoreau, Austen, Tagore and Gandhi.
Pronunciation and legato together read two a day, so your first 112 days bring no repeat. You can add any free book from
Project Gutenberg:

```bash
fde-coach library import-gutenberg 2680               # the number in gutenberg.org/ebooks/2680
```

## FDE Learn

[FDE Learn](fde-learn/README.md) is a learning track with its own skill. At 05:50 a topic appears in your public
learning repo, and at 06:00 Google Calendar shows the whole task. You learn it, build it as a notebook, code or an
Excalidraw diagram, and explain it in a YouTube video of five minutes or less. Then you ship it with
`fde-coach learn done --video <link>`. A topic gets one to three mornings, depending on its size. Each project ends
with an article on your own site (`learn.article_site`).

The track has 53 topics in six projects:

1. Measure a support assistant built three ways.
2. Ground it with embeddings and an ontology.
3. Run its evals in CI.
4. Ship it as a full-stack agent with MCP, a managed runtime, a React approval console and Cedar policy.
5. Learn the model internals that change a customer's decision.
6. Rehearse a six-week customer engagement.

The whole track takes about 114 hours, or 3 to 4 months at 8 hours a week. The maths appears when a project needs it.
Models run locally on Ollama. From project 3, each project may also use one cloud budget with a hard cap.

```bash
fde-coach learn init --repo ~/Code/continuous-learning
```

## How it is built

The coach is one Python command line tool, `fde-coach`, and a set of Agent Skills. launchd runs the tool on a schedule.
A skill turns what you say into one of its commands, so an agent never builds a deck or edits a state file by itself.

### Claude writes, and code checks every item

The tool runs Claude Code in the background (`claude -p`) and gets JSON back. Code plans what to ask for, such as the
category, the level and the listener of each question. Then it checks every item and picks what reaches a slide.

![Flow diagram. Code plans each slot, Claude writes the item, and code checks it. An item that passes goes into the slide deck. An item that fails once goes back to Claude with the reasons. After a second failure, or with no network, the built-in bank fills the slot.](claude-writes-code-checks.png)

| Claude writes | Code checks | Without Claude |
|---|---|---|
| The daily questions | The length, the listener and the format. No question may resemble a past one or one in the bank. | A bank of 253 questions fills the slots. |
| The exec answer key | The order of the parts, with the headline first and the offer last. The word count fits the headline window. | The page opens with the questions, and a job every 15 minutes tries again. |
| The daily case | Every field and its length, the order of the three follow-ups and a number in the situation. No real company and no repeat. | A bank of 46 cases. |
| The case scores | Six scores from 1 to 5, each with a quote that is really in your transcript. | You still score yourself. |

Code alone computes the streak, words per minute, fillers, time to headline, breath marks, linking phrases and the
choice of the next passage. The rubrics are plain files in `fde-impromptu-coach/references/`, so a change to what
Claude writes is a change you can review.

### Passages come word for word from books

[`build_passage_library.py`](fde-impromptu-coach/scripts/tools/build_passage_library.py) cuts each passage from its
book by position. Its `verify` command downloads the books again and compares every passage. Both practices share one
reading history. An unread passage comes first, and your feedback keeps a passage away or sends it to the back of the
queue.

### Tests and evals

- **A change starts as a scenario.** The Given, When, Then files are in
  [`features/`](fde-impromptu-coach/scripts/tests/features). Each scenario has one test with the same name, and another
  test fails when a scenario or a test has no partner.
- **The tests run without a Mac, Claude or an account.** Every command runs in a temporary home. Stand-ins answer for
  Claude and for the transcriber, and nothing reaches launchd, QuickTime, Google or YouTube.
- **Evals simulate more than a year of practice.** They run both reading practices day by day and count early repeats,
  passages that never get a turn and feedback that was ignored. Each checker is tested on a selector that is known to be
  wrong, so a checker that misses the fault fails too.
- **Skills and docs are tested like code.** Every command that a skill names goes through the real argument parser. The
  code map and the sizes in these docs are compared with the code and the data.

```bash
make test                                 # the whole suite
make test-one T=passage_rotation          # one module
make sandbox ARGS='case status --json'    # one command in a temporary home
```

### State, surprise and privacy

- **State is JSON on your disk.** The coach writes a new file and then swaps it in, and locks keep the scheduled job and
  your own command apart. It tries a failed read up to four times. It sets a damaged file aside with the date and
  notifies you.
- **Today's content stays hidden in code.** Status and history hide the questions, passages and follow-ups until you
  record, and `fde-coach answers` refuses to open before that.
- **Names stay on your Mac.** The names in `case.private_names` are removed before Claude sees a transcript. Videos
  upload as private.

[`AGENTS.md`](AGENTS.md) maps every module. The design notes and rubrics are in
[`references/`](fde-impromptu-coach/references), and the [changelog](CHANGELOG.md) says what changed and why.

## What it uses

- macOS only.
- GitHub Copilot or Claude Code for the skills. The Claude Code CLI also writes the questions, cases and model
  answers. Without it the coach uses its built-in banks.
- Microsoft PowerPoint, which the coach starts and stops by itself. With Apple Keynote you start the show yourself.
- QuickTime Player for camera and microphone recording. Pronunciation and legato need only a microphone.
- YouTube for private uploads.
- FFmpeg to turn saved pronunciation and legato audio into videos (`brew install ffmpeg`).
- mlx-whisper or whisper.cpp for Case Drill transcripts. Without one, you still score yourself.
- Standard Ebooks and Project Gutenberg for the passages, which are in the public domain.
- TED.com for Weekend Stage, through TED's embedded player and links only.
- Apple Reminders and Google Calendar for missed-practice alerts.
- For FDE Learn: git, Ollama, uv, VS Code with Jupyter, and Excalidraw.

## License

The code is under the [MIT License](LICENSE).
