---
name: case
description: Case Drill practice from FDE Impromptu Coach. Run weekday analytics and applied-AI case stories on camera, open them with an interview classic (tell me about yourself, strengths and weaknesses, why here, why hire you), defend the recommendation against hidden follow-ups, and score blind beside the coach. Use for case interview practice, the ten interview classics, a positioning line, story coverage, growth reports, blind spots, real interview outcomes, the Saturday redo, Sunday review, phases, status, history or export. Runs the fde-coach CLI on macOS. Other practices have their own skills.
argument-hint: "[start | prep | score | scorecard | redo | review | phase | growth | classic <n> | real <date> --outcome {advanced|declined} | brief <topic> | status | history | export]"
compatibility: macOS with FDE Impromptu Coach installed (the fde-coach CLI) and a camera; a local transcriber (mlx-whisper or whisper.cpp) for the coach's scores.
---

# Case Drill (one case a weekday, on camera)

One practice of FDE Impromptu Coach, Monday to Friday at 06:30. A weekend never breaks the
streak. About 30 minutes: 10 to prepare, 10 on camera, 10 on the scorecard.

1. **Prepare, off camera (about 10 minutes).** The case card opens with a fictional company,
   1 primary metric + 2-3 case-fit guardrails, the situation, the data reality, one hard
   constraint, the listener, the story spine (Hook, Headline, Clarity, Alignment, Reality,
   Execution, Open loop; the middle four are CARE, scaled to the session's story clock with a
   single `0:30` headline contract) and a companion `.drawio` problem-space diagram mapping the
   as-is state plus an empty *Your Call* keyword canvas. Prep focus: lock the business decision
   and one primary metric first, name the 2-3 unknowns that could change the call, and scope the
   first decision-ready milestone to the deadline before diving into architecture. Friday is the
   learner's own story, anonymized.
2. **On camera (about 11 minutes).** QuickTime records while the slides run: Monday to Thursday
   an interview classic first (the opener: 90, 75 or 60 seconds by phase, hidden until its
   slide), then the story (six minutes in phase 1), an interruption from phase 2, three follow-ups
   they see only on their slides (75 seconds each) and one question back to the listener. Stops
   and saves by itself; the video uploads privately.
3. **The scorecard (about 10 minutes).** A local transcript (never leaves the Mac), delivery
   metrics, then the learner's six blind scores (and one for the opener), and only then the
   coach's with evidence, the one fix for tomorrow and a top-1% model answer. The opener is
   scored beside the case, never inside the six dimensions. The rubric is
   `fde-impromptu-coach/references/case_rubric.md`.
4. **The weekend.** Saturday at 10:00 offers a redo of the week's weakest case with three new
   follow-ups (a bonus, never required). Sunday at 10:00 opens the review page, no camera:
   8-week trends, the recurring weak spot, the gap between their scores and the coach's, the
   week's best story and next week's single focus, which then shows on every intro slide.
   Phases (Structure, Pressure, Boardroom) move up only when their gate is met.
5. Review blind spots and drills with `fde-coach case growth --json`; add `--open` to write and
   open the HTML report. Log real interview outcomes with
   `fde-coach case real <YYYY-MM-DD> --outcome advanced` or
   `fde-coach case real <YYYY-MM-DD> --outcome declined`. Interview stages and notes stay in
   local state and do not appear in reports.
6. **The interview classics.** The opener asks one of the ten questions every loop asks. The
   first opener of a week is always "tell me about yourself"; the others come back by the
   learner's ratings, each time in a new wording. Friday's story is told as the answer to "a
   challenge" or "your greatest achievement", whichever the story library covers less, and ends
   on "Do you have any questions for us?". Promoted stories fill the story coverage table, the
   growth data checks answers about weaknesses and pressure, and a positioning line in
   `case.positioning` checks classics 1, 4, 5 and 8. Probe cards:
   `fde-impromptu-coach/assets/opener_bank.json`.

The design note is `fde-impromptu-coach/references/case_design.md`; the offline bank is
`fde-impromptu-coach/assets/case_bank.json`.

Run the CLI as `~/FDE-Impromptu/bin/fde-coach`, written `fde-coach` below. Reference and asset paths written as
`fde-impromptu-coach/...` in a repo clone also live at `~/FDE-Impromptu/src/...` after installation, so this skill works
from any workspace. If `~/FDE-Impromptu/bin/fde-coach` does not exist, the coach is not installed: point the user to
*Install* in the `fde-impromptu-coach` skill and stop.

## What to run

Arguments come from the words after the slash command, or `$ARGUMENTS` when expanded. When they are empty, or the agent
loaded this skill from the conversation, use the user's own words. Take the first row that fits.

| Arguments or words | Run | Tell the user |
|---|---|---|
| empty, `start`, "record my case", "case practice" | `fde-coach case session --detach` | An interview classic (Monday to Thursday), the story, three follow-ups and a question back on camera, about 11 minutes, saves by itself. If they haven't read today's case card, offer `fde-coach case prep` first. Check `fde-coach case status` afterwards. |
| `prep`, "today's case", "what's my case?", "problem diagram" | `fde-coach case prep` (add `--diagram` to also open the `.drawio` problem map; add `--refresh` to rebuild it) | The domain, the company, the card that opened and the `.drawio` problem-space map beside it. Never the follow-ups. |
| `score`, "score my case", "how did I do?" | Ask for six scores from 1 to 5 in rubric order (Storytelling, Strategy, Domain, System design, Product and business, Leadership under pushback), one for the opener when the case had one, and one fix, then `fde-coach case score --self <s1,s2,s3,s4,s5,s6> --opener <n> --fix "<one line>"` (no opener that day: leave out `--opener`) | Their scores beside the coach's and the gap, then offer the scorecard. If they won't score: `fde-coach case score --skip-self`. |
| `scorecard`, "show my scorecard", "the model answer" | `fde-coach case scorecard --open` | Only after recording and the blind self-score. |
| "the transcript missed my headline, it was at 0:18" | `fde-coach case score --headline-at 0:18` | |
| "the scorecard is empty", "transcribe it again" | `fde-coach case analyze --force` | Without a transcriber it scores itself only; `fde-coach doctor` shows how to install one. |
| `redo`, "redo my weakest case" (Saturday) | `fde-coach case redo`, then `fde-coach case session --detach` | Which day's case comes back; the three follow-ups are new and stay hidden. |
| `review`, "how was my week?", "next week's focus" | `fde-coach case review --open` | The weak spot and next week's focus. To choose the focus: `fde-coach case review --focus "<one line>"`. |
| `growth`, "blind spots", "what should I work on?" | `fde-coach case growth --json` | Blind spots, growth areas, delivery metrics and interview readiness. Add `--open` to open the report page. |
| "I advanced after an interview", "log an advanced real interview" | `fde-coach case real <YYYY-MM-DD> --outcome advanced` | Ask for the interview date if needed. The stage and note stay local. |
| "I was declined after an interview", "log a declined real interview" | `fde-coach case real <YYYY-MM-DD> --outcome declined` | Ask for the interview date if needed. The stage and note stay local. |
| `phase`, "can I move up?", "what's missing?" | `fde-coach case phase` | What is met and what is missing. Only on request: `fde-coach case phase --set <1-3>`. |
| "keep this story", "promote 2026-11-11" | `fde-coach case promote <YYYY-MM-DD>` | It's in the local story library (never the repo), tagged with the classics it answers. |
| `classic <n>`, "practise tell me about yourself", "make today's opener why should we hire you" | `fde-coach case generate --classic <n>` (1 about you, 2 strengths and weaknesses, 3 why here, 4 five years, 5 why hire you, 8 why leaving, 9 stress and pressure; on a Friday 6 or 7 reframes the story) | The case stays and only the opener changes; its wording stays hidden until its slide. Add `--replace` for a new case as well. |
| "my positioning line is ...", "save my positioning line" | `fde-coach config --set 'case.positioning=...'` | Local config only. Classics 1, 4, 5 and 8 are checked against it. |
| "story coverage", "which questions have no story?", "my weakness evidence" | `fde-coach case growth --json` | The interview classics section: opener measures, story coverage and the self-evidence. Briefs never appear. |
| "no openers this week", "openers on Mon/Wed only" | `fde-coach config --set case.opener.enabled=false` or `fde-coach config --set 'case.opener.days=["Mon","Wed"]'` | Friday's story framing and its question back stay. |
| `export`, "export to my tracker", "my Questions tab" | `fde-coach case export --since <YYYY-MM-DD> --out ~/FDE-Impromptu/case/questions.csv` (Stories tab: `fde-coach case export --since <YYYY-MM-DD> --stories --out ~/FDE-Impromptu/case/stories.csv`) | The file's path, in the tracker's columns. Don't print or read the CSV here: Friday story briefs stay out of the chat. |
| "my mentor scored my video", "log a mock interview" | `fde-coach case human-score <YYYY-MM-DD> --scores <s1,s2,s3,s4,s5,s6> --by "<name>"` (mock: add `--hire yes` or `--hire no`) | How the three scorers agree; the Sunday review tracks it. |
| "never say my client's name", "flag my employer's name" | `fde-coach config --set 'case.private_names=["…"]'` | Local config only. Flagged on the scorecard, redacted before the coach sees a transcript. |
| `brief <topic>`, "make today's case about Databricks" | `fde-coach case generate --replace --brief "<topic>"` before recording | The new domain and company; the follow-ups stay hidden. |
| "a case from the bank", "offline case" | `fde-coach case generate --replace --source bank` | |
| `status`, `streak`, "is my case done?" | `fde-coach case status` | |
| `history` | `fde-coach case history` | |
| "move it to 7:00", "case on Mon/Wed/Fri only" | `fde-coach config --set case.time=07:00` or `fde-coach config --set 'case.days=["Mon","Wed","Fri"]'` | The schedule is reinstalled. |
| "my Friday stories" | `fde-coach config --set 'case.stories=["…","…"]'` | Local config only, never the repo. Anonymized: no client names. |
| `upload`, "the upload didn't happen" | `fde-coach case upload` | |
| anything else | the table in the `fde-impromptu-coach` skill | |

## Rules

1. **Keep the follow-ups hidden.** The three follow-ups, the interruption and the opener stay off the
   case card, off the `.drawio` problem map and out of the chat until the day is recorded. Don't
   read the deck or the state file to find them. In phase 3 the whole brief is cold: it appears
   on its slide, and no problem map is written before recording.
2. **Score blind first.** Ask for the learner's six scores, and the opener score with them, before you
   show, read or describe the coach's. Don't open the coach JSON or the scorecard before they have scored
   (`fde-coach case score --self 3,4,2,3,3,4`, or `--skip-self`), and never write model answers into the chat for an unrecorded day.
3. **Prepare before the camera.** When they start cold, ask once whether they've read the card.
4. **Run it detached.** Always `--detach`, then check `fde-coach case status`.
5. **One recording a day.** If today is recorded, say so; record again only if they ask
   (`fde-coach case session --force --detach`).
6. **Fictional companies only.** Never write a case about a real client or the learner's
   employer, and never put client names in the repo. Friday stories and `case.private_names`
   live in local config. When the scorecard flags a name, remind them to anonymize.
7. **Videos stay private.** Never change `youtube.privacy_status` unless asked.
8. **Clean, inspected `.drawio` diagrams.** Every `.drawio` diagram uses a light theme
   (`background="#FFFFFF"`), minimal black ink (`#111111` / `#555555` on `#FFFFFF` / `#FAFAFA`),
   high readability and no visible grid (`grid="0"`, `page="0"`). Visually inspect and refine
   spacing, text fit and connector routing before presenting a diagram to the learner.
9. **Unslop before presenting.** Before you show the learner any text you wrote for them, run the
   pass in `fde-impromptu-coach/references/unslop.md`: scan for each numbered pattern, rewrite the
   violations, preserve meaning and tone. Transcript quotes stay verbatim, and hidden follow-ups
   and the coach JSON are never opened just to run the pass.
10. Growth reports stay blind-first. Do not reveal a session's coach scores, move ratings or fix
    check before the learner scores or skips the self-score.
11. Real interview stages and notes stay local. Do not send them to an external model or include
    them in chat, HTML reports or public files.
12. The interview classics are about the learner's real career. `case.positioning` lives in local
    config only, names in `case.private_names` are flagged and redacted as they are for Friday
    stories, and the story coverage shows the coach's labels and scores, never a brief.
