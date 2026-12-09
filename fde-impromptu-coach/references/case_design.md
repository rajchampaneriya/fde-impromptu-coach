---
description: "Design, scoring, growth rules and safety for Case Drill"
---

# Case Drill: design

A weekday practice (Monday to Friday 06:30, its own streak in practice days), on camera,
built on the shared practice engine (`fdecoach/practice.py`) with `media="video"` and the
engine's days filter (`case.days`): QuickTime records the camera while a timed deck runs, and
the recording uploads privately as it is. Saturday brings an optional redo and Sunday a review
page with no camera; neither day can break the streak.

## What it trains

Interviews for Forward Deployed Engineer, Solution or Enterprise Architect and AI Engineer roles
judge the back-and-forth, not the monologue. Each case makes the learner use system design,
product design and business judgement, told as a story that starts a conversation instead of
ending one. The loop closes on one fix: tomorrow's intro slide shows it, and on Saturday the
week's weakest case comes back against new follow-ups.

1. Case card and problem-space map, off camera, about 10 minutes (`fde-coach case prep`). A
   local HTML card (`YYYY-MM-DD_Case_card.html`) and a companion draw.io diagram
   (`YYYY-MM-DD_Case_problem.drawio`, linked from the card and opened directly with
   `fde-coach case prep --diagram`, or rebuilt with `fde-coach case prep --diagram --refresh`)
   show a fictional company, the domain and its metrics, the situation, the data reality, one
   hard constraint, the listener and what they care about, the time box and the story spine. To
   make the first minute of prep effortless without giving away the answer, the `.drawio` map
   uses a distraction-free light theme (`background="#FFFFFF"`, minimal black ink, `grid="0"` so
   no grid appears) and lays out the *as-is* problem space across three lanes (messy data inputs
   and domain metrics; broken workflow, pain metric and hard constraint; the listener, the ask
   and an empty *Your Call* keyword canvas mapped to the seven beats). Claude authors the
   diagram from the rubric below (`case.diagram_source`, with a verified monochrome builder in
   `case_card.py` for offline runs and Friday stories), and every diagram is inspected and
   refined for layout, text fit and clean routing before it is presented. Existing diagrams on
   disk are kept across repeated `case prep` runs so jotted *Your Call* keywords are preserved
   until `--refresh` or `generate --replace`. The follow-ups, the interruption and any solution
   architecture never appear on either file, and in phase 3 (cold cases) no problem map is
   written before recording.
2. On camera, about 10 minutes (`fde-coach case session --detach`). The story, an
   interruption from phase 2, three hidden follow-ups and one question back.
3. The scorecard, about 10 minutes. Local transcript, delivery metrics computed in code, a
   blind self-score, then the coach's scores with evidence, the one fix and a top-1% model
   answer.

## The story spine

Seven beats scaled to the session's story clock (`story_seconds`: 5:00 canonical, 6:00 in
phase 1, 3:00 C-suite or 10:00 deep dive in phase 3). Beats 3 to 6 are the learner's CARE
framework.

* **Prep order (before touching architecture):** name the business decision and one primary
  success metric first, list the 2-3 sharpest unknowns that could change the recommendation,
  then scope the first decision-ready milestone inside the case's deadline or constraint;
  defer detailed architecture until those are clear.
* **Single timing contract (`HEADLINE_BY_SECONDS = 30`, `HEADLINE_ELITE_SECONDS = 20`):** the
  hook + headline window closes at **0:30** from the start of the story (the deck's
  `headline by 0:30` bar mark and the phase-1 gate); starting your recommendation by **0:20**
  is the top-1% (`5/5`) pace. Every rendered card and slide scales the seven beat budgets so
  they sum to the exact `story_seconds` of that session (6:00 -> `20 + 25 + 65 + 55 + 85 +
  85 + 25 = 360 s`; 5:00 -> `15 + 20 + 55 + 45 + 70 + 70 + 25 = 300 s`).

| Beat | 5:00 base | 6:00 (Phase 1) | What you say |
|---|---|---|---|
| 1 Hook | 15 s | 20 s | A point of view or tension that makes the listener lean in (brief enough to clear 0:30) |
| 2 Headline | 20 s | 25 s | The recommendation and the outcome it buys, started by 0:30 (0:20 for a 5), before any background |
| 3 Clarity | 55 s | 65 s | The decision behind the problem, one primary success metric, 1-2 guardrails, and the 2-3 unknowns that could change your call |
| 4 Alignment | 45 s | 55 s | Who wins and who loses: the sponsor, the skeptic, the trade-off to put to them |
| 5 Reality | 70 s | 85 s | Data and its quality, the architecture shaped by messy feeds, evals and top two failure modes, build vs buy, cost and latency |
| 6 Execution | 70 s | 85 s | The first decision-ready milestone scoped to the deadline/constraint, adoption, honest value math (baseline, target, value vs cost; state missing denominators rather than inventing them), the go/no-go gate |
| 7 Open loop | 25 s | 25 s | End on a real choice or question that invites the listener in |

## Session (deck)

| # | Slide | Seconds | What the learner does |
|---|---|---|---|
| 1 | Intro | 15 | Day, phase, domain, listener, the fix carried from the last scorecard, this week's focus |
| 1a | Opener (Monday to Thursday) | 90 / 75 / 60 | One interview classic, seen only on its slide, asked by the receiver of the phase: headline, proof, bridge, then stop |
| 2 | Cold brief (phase 3 only) | 120 | The case appears here; prepare in silence |
| 3 | The story | 360 / 300 / 180 or 600 | Phase 1 shows the seven beats, phase 2 "Hook / Headline / CARE / Open loop", phase 3 nothing; a "headline by 0:30" mark on the bar; "Wrap up" 30 s before the end |
| 3a | Interruption (from phase 2) | 30 | At a random point 90-150 s into the story ("Stop. Why should I believe that number?"); the story then resumes on its own slide |
| 4 | Reset | 15 | Breathe; three follow-ups next |
| 5-7 | Follow-up 1-3 | 75 each | The listener's seat (money, risk, the decision), the technical skeptic (evals, failure modes, data, scale, security, cost), people or the domain (adoption, regulation, ethics, change); "Next step, then stop" at 60 s |
| 8 | Question back | 30 | One question to the listener that moves the decision forward; on Fridays the interviewer's "Do you have any questions for us?" |
| 9 | Closing | - | The review cue and the three follow-ups |

YouTube chapters: Intro, Opener (when there is one), Story, Follow-up 1-3, Question back (the cold
brief rides in the intro or the opener, the interruption in the story). `case_deck.slide_plan` is the single timeline: the
recorder's length, the chapters and the speaking windows the metrics measure all come from
it. `case.min_video_seconds` (300) is the shortest take kept without asking.

## Phases

The weeks are a guide, not a schedule. A phase moves up only when its gate is met and at least
`case.min_weeks_per_phase` (4) weeks have passed in it; the Sunday review checks, and
`fde-coach case phase` shows the gate and what is missing (`--set N` overrides).

| Phase | Story | On screen | Follow-ups | Gate to leave it |
|---|---|---|---|---|
| 1 Structure (weeks 1-4) | 6:00 | the seven beats | friendly | headline within 30 s in 4 of the last 5 sessions; Storytelling and Strategy average at least 3 |
| 2 Pressure (weeks 5-8) | 5:00, interrupted | four cue words | skeptical | every dimension averages at least 3.5 over two weeks; no follow-up answer still running when its slide ends |
| 3 Boardroom (weeks 9-12) | 3:00 C-suite and 10:00 deep dive, alternating; cold brief with 2:00 to prepare | nothing | a two-person panel (the listener and a Chief Architect) | every dimension at least 4 over two weeks, and a human mock scored "would hire" |

## Cases

* Monday to Thursday: a new case. Months 1 and 2 (program weeks 1-4 and 5-8, counted from
  the first recorded case) give Monday to Thursday the month's four domains in order:
  financial services, telecom, healthcare, retail and supply chain; then insurance,
  manufacturing, energy and utilities, public sector. Month 3 draws from `case.target_roles`
  and rotates every domain, modernization and enterprise knowledge included.
* Friday: your story. The brief comes from `case.stories` in the local config (rotating),
  never from the repo; when it is empty: "a project where your first plan failed: what you
  saw, what you changed, what shipped, and the number that proved it". Its follow-ups come
  from the bank's story pool and probe decisions and what you would do differently. The
  brief is never sent to Claude and stays off YouTube.
* Claude writes each weekday case from the rubric below, checked for novelty against history
  (`questions.is_duplicate` on the situation, and no company name twice). Two attempts, then
  `assets/case_bank.json`: 46 fictional cases in ten domains, each with two sets of
  follow-ups (the second for the Saturday redo), a case-specific interruption, and domain
  metrics for the card. `case.validate_bank()` (run by `test_case.py`) refuses a real company
  name, a missing field, a follow-up set out of seat order and a repeated situation.
* `fde-coach case generate --replace --brief "Databricks FDE, lakehouse and agents"` targets an
  interview before recording; offline, the bank case sharing the most words with the brief.

<!-- case-rubric:start -->
## Writing a case

The learner explains one analytics or applied-AI use case on camera, like a top-1% consultant,
then answers three follow-ups they have not seen. Write the case they get today.

1. **A fictional company.** An invented name (two or three words) that is not a real company,
   brand or product, with its size in concrete numbers. Never a real client or employer.
2. **A business problem, not a technology.** The situation is what the listener feels: lost
   revenue, rising risk, slow service, wasted stock. One or two sentences, 20-60 words, with at
   least one concrete number **and its explicit unit or denominator** (for example "32% of
   seasonal units", "$95 million in lost card spend a year", "14% of claims on first
   submission") so the learner can do honest value math without guessing what a percentage
   measures.
3. **Analytics mixed with applied AI.** Forecasting, risk scoring, personalization, document AI,
   RAG and agents, anomaly detection, optimization, computer vision, modernization with AI.
4. **The data reality.** What data exists, where it lives and where it is messy: late feeds,
   patchy sensors, free text, two systems that disagree. 10-45 words.
5. **One hard constraint** of one kind: budget, timeline, regulation or politics. 8-30 words.
   When `constraint_kind` is `"timeline"`, name a concrete horizon and what decision or workflow
   must be ready by then so the learner can scope a realistic first milestone inside the
   deadline.
6. **One senior listener** with what they care about in this moment (3-12 words, lower case).
7. **The ask** starts with a verb and names what to design (5-20 words).
8. **Case-fit metrics (`metrics`).** Three or four metrics tailored to **this** company and
   operation (`2-6` words each): the first is the primary outcome metric for the listener's
   decision, followed by 2-3 operational or risk guardrails. Never dump unrelated subsector
   metrics from the broader domain (for example, never include grocery `"fresh waste %"` on a
   fashion markdown case, or `"non-revenue water %"` on an electricity grid case).
9. **An interruption**: one line the listener blurts mid-story, specific to the case
   ("Stop. Why should I believe an 18% drop in write-offs?"), 4-16 words.
10. **Two sets of three follow-ups.** Set 1 for today, set 2 for a Saturday redo, so set 2 asks
    different things. Each set in this order: `listener` (money, risk or the decision they own),
    `skeptic` (evals, failure modes, data quality, scale, security, latency, cost per transaction,
    build vs buy), `people` (adoption, regulation, ethics, change, frontline trust). Each 10-35
    words, ending with "?", pointed and specific to this case's numbers, data and constraint.
    Match the tone the day asks for: friendly in phase 1, skeptical in phase 2, a two-person
    panel in phase 3.
11. **Plain spoken English.** No buzzwords, no markdown, no angle brackets, no line breaks.

## Case output schema

Exactly this JSON, nothing else. `techniques` holds one to three values from the list you were
given; `metrics` holds three or four metrics specific to this case (primary outcome first, then
2-3 guardrails).

```json
{
  "case": {
    "company": "Harbourline Bank",
    "company_profile": "A mid-size retail bank with 1.4 million customers and a 120-agent collections team",
    "situation": "Collections calls every overdue borrower in the same order, oldest debt first, while 90-day arrears rose from 2.1% to 3.4% of balances in a year.",
    "data_reality": "Payment history sits in the core banking system, call outcomes in a dialler log that drops a third of dispositions, and hardship notes are free text.",
    "constraint": "Fair-practice rules limit when and how often a borrower can be contacted, and there is no new headcount.",
    "constraint_kind": "regulation",
    "listener": {"role": "Chief Risk Officer", "cares": "bad-loan losses without a conduct finding"},
    "ask": "Design AI-driven prioritization and next-best action for collections.",
    "metrics": ["90-day roll rate", "cure rate", "right-party contact rate", "conduct breach count"],
    "techniques": ["risk_scoring", "optimization"],
    "interruption": "Stop. Why should I believe an 18% drop in write-offs?",
    "follow_ups": [
      [
        {"seat": "listener", "text": "If I fund this, what does it save us in write-offs in year one, and when do I see it?"},
        {"seat": "skeptic", "text": "How do you know the model works before it touches a real borrower, and what is your fallback when the dialler log is wrong?"},
        {"seat": "people", "text": "My agents have called in the same order for ten years. Why would they follow a score they do not understand?"}
      ],
      [
        {"seat": "listener", "text": "What decision do you need from me this quarter, and what happens to arrears if I say no?"},
        {"seat": "skeptic", "text": "Hardship notes are free text. How do you stop the model treating a vulnerable borrower as a likely payer?"},
        {"seat": "people", "text": "How do you show the regulator that a prioritized queue is not unfair to any group of borrowers?"}
      ]
    ]
  }
}
```
<!-- case-rubric:end -->

<!-- case-diagram-rubric:start -->
## Drawing the problem-space map (.drawio)

Turn today's case into a clean `.drawio` (`<mxfile>`) problem-space diagram so the learner can
grasp the messy data, broken workflow, hard constraint and listener decision in 30 seconds
before framing their own recommendation.

1. **Light theme, grid hidden.** Set `<mxGraphModel dx="1240" dy="760" grid="0" gridSize="10"
   guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="0" pageScale="1"
   pageWidth="1240" pageHeight="760" background="#FFFFFF" math="0" shadow="0">`. Fitting
   `1240 x 760` keeps all three lanes readable at 100% zoom on a laptop or split-screen editor.
   Never show a grid (`grid="0"`), page-break lines (`page="0"`) or drop shadows (`shadow="0"`).
2. **Minimal black ink and high readability.** Pure monochrome palette only: `#FFFFFF` canvas
   and primary cards, `#FAFAFA` subtle grouping or callout fills, `#111111` primary ink and
   strokes, `#555555` secondary labels and dashed boundary strokes, `#D4D4D4` subtle inner
   borders. Saturated hex colors (navy, blue, amber, red, green) are rejected. Use
   `fontFamily=Helvetica`, `fontSize` at least `12` (`13`-`14` on problem cards, `20` bold on
   the title), generous internal padding (`spacingLeft=12;spacingRight=12;spacingTop=8;
   spacingBottom=8`) and short scannable lines.
3. **Three lanes plus an unfilled *Your Call* canvas.** Keep at least `24 px` outer margin and
   `16 px` between sibling cards, using these exact `mxCell` IDs:
   * Lane 1 (Data reality and metrics): `data_1` to `data_N` (1-3 inputs; mark messy feeds or
     missing labels with `dashed=1;dashPattern=6 4;fillColor=#FAFAFA;`) and `metrics` (1 primary
     outcome + 2-3 case-fit guardrails, never off-subsector domain noise).
   * Lane 2 (Current state and pain): `company` (fictional name and scale), `situation` (what
     is broken today with its concrete number and denominator, `strokeWidth=2;strokeColor=#111111;`)
     and `constraint` (the hard budget, timeline, regulation or politics bound, dashed).
   * Lane 3 (Who decides and Your Call): `listener` (role and goal), `ask` (what to design) and
     `your_call` containing five blank keyword boxes (`call_headline`, `call_clarity`,
     `call_reality`, `call_execution`, `call_open_loop`) ordered so decision, one metric,
     unknowns and deadline milestone are anchored without pre-scripting architecture.
   * Footer: `guardrail` (the on-camera time box and reminder not to recite the diagram back).
4. **Clean orthogonal edges.** Route connectors with `edgeStyle=orthogonalEdgeStyle;rounded=1;
   strokeColor=#111111;` (or dashed `#555555` for constraint bounds), explicit `exitX`/`exitY`/
   `entryX`/`entryY` anchors and `labelBackgroundColor=#FFFFFF` so arrows never cross through
   unrelated boxes or collide with borders.
5. **Spoiler safety.** Never include the follow-up questions, the interruption or a proposed
   solution architecture.
6. **Visual inspection and refinement before presenting.** Before returning the XML, trace
   every vertex bounding box `(x, y, width, height)`, line-wrap height at its font size, lane
   alignment and connector path. Fix any overlapping boxes, clipped text, crooked jogs or
   cramped labels, and summarize what you verified and refined in `inspection`.

## Diagram output schema

Exactly this JSON, nothing else. `xml` is a complete `<mxfile>` document.

```json
{
  "xml": "<mxfile host=\"fde-coach\"><diagram id=\"case-problem\" name=\"Problem Space\"><mxGraphModel dx=\"1240\" dy=\"760\" grid=\"0\" gridSize=\"10\" guides=\"1\" tooltips=\"1\" connect=\"1\" arrows=\"1\" fold=\"1\" page=\"0\" pageScale=\"1\" pageWidth=\"1240\" pageHeight=\"760\" background=\"#FFFFFF\" math=\"0\" shadow=\"0\"><root><mxCell id=\"0\"/><mxCell id=\"1\" parent=\"0\"/></root></mxGraphModel></diagram></mxfile>",
  "inspection": "Verified white background, grid=0, monochrome #111111/#555555 ink, 1240x760 laptop fit, >=14px card gaps, unclipped text heights and non-crossing orthogonal connectors."
}
```
<!-- case-diagram-rubric:end -->

## Scoring

Six dimensions, 1 to 5 (`references/case_rubric.md`): a 3 is a solid senior answer, a 5 wins
the room. Because the learner already has the as-is problem mapped visually during prep,
reciting the card or diagram facts back to the listener without reframing caps Strategy,
Domain and System design at 2 to 3; a 4 or 5 turns those facts into a sharper decision,
messy-data guardrails and explicit value math. The learner scores blind first (`fde-coach case
score --self 3,4,2,3,3,4 --fix "one line"`); the coach's scores stay hidden until then (or
`--skip-self`).

* Transcription runs on the Mac (`fdecoach/transcribe.py`): mlx-whisper first, whisper.cpp as
  the fallback (`transcription.engine`), word timestamps, a filler-laden initial prompt so
  "um" and "uh" survive. Audio never leaves the Mac. With no transcriber installed, everything
  still works with self-scoring only, and `fde-coach doctor` says how to install one.
* Delivery metrics are computed in code from the word timestamps and the deck's speaking
  windows: words per minute, fillers per minute, time to headline (the first sentence with a
  recommendation marker such as "I recommend" or "my recommendation", from the story's start;
  `--headline-at M:SS` corrects a miss), longest pause and seconds per follow-up answer.
* The coach scores through the same headless Claude path the questions use, as strict JSON
  validated like the exec answer key: per dimension a score, one evidence quote that must be
  in the transcript, its timestamp and one sentence of feedback; the single fix; the top-1%
  model answer (seven beats); model answers to the follow-ups and the interruption, headline
  first, at most 45 words. Names in `case.private_names` are redacted before the transcript
  leaves the Mac.
* The fix on tomorrow's intro is the learner's own `--fix` when given, else the coach's (the coach's
  only once the learner has scored blind or skipped it). Every view that shows scores (status, the review,
  trends, export, the redo pick, the gate) uses the coach's scores only after the blind self-score.

## Weekend

* Saturday (`case.redo_day`): `fde-coach case redo` rebuilds the week's lowest-scoring case with
  its second set of follow-ups; the scorecard shows the change per dimension. A bonus.
* Sunday (`case.review_day`): `fde-coach case review --open` writes the trend page: 8 weeks
  per dimension (inline SVG), metric trends, the recurring weak spot, the gap between the
  learner's scores and the coach's, the week's best story (`fde-coach case promote DATE` keeps
  it in a local story library) and next week's single focus, which shows on every intro slide.

## Calibration and safety

* `fde-coach case human-score DATE --scores 3,3,4,2,3,3 --by NAME --hire yes|no` logs a human's
  scores. The review shows agreement between learner, coach and humans (exact and within 1).
  When the coach averages more than 0.75 above humans over 4 human-scored videos, the review
  says so and the scoring prompt gets those videos as calibration anchors.
* `case.private_names` (local config only, empty by default): the scorecard flags any of these
  names, and any company-like name the brief did not contain, and reminds the learner to
  anonymize.

## Export

`fde-coach case export --since DATE [--out FILE]` prints (or writes) CSV for the job-hunt Questions tab: Question,
Category, My rating (1-5), Next drill, Better answer (headline first), Company, Asked on, Times
asked, Last drilled. `--stories` prints the Friday stories for the Stories tab.

## Settings (`fde-coach config --set case.KEY=VALUE`)

`enabled`, `days` (`["Mon","Tue","Wed","Thu","Fri"]`), `time` (06:30), `redo_day` (Sat),
`review_day` (Sun), `weekend_time` (10:00; these five reinstall the schedule), `source`
(auto, claude, bank), `diagram_source` (auto, claude, template), `intro_seconds`,
`cold_brief_seconds`, `interruption_seconds`, `reset_seconds`, `follow_up_seconds`,
`question_back_seconds`, `wrap_up_cue_seconds`, `min_video_seconds`, `open_card_when_ready`,
`open_diagram_when_ready`, `min_weeks_per_phase`, `stories`, `target_roles`, `private_names`,
`opener.enabled` (true), `opener.days` (`["Mon","Tue","Wed","Thu"]`), `opener.seconds` (`[90, 75, 60]` by
phase), `positioning` (your one-sentence line, local only);
`transcription.*`; `youtube.case_playlist_id`.

## Growth layer

`fde-coach case growth [--json] [--open] [--weeks N]` reports blind spots, observed moves,
delivery measures, growth drills and real interview readiness. The default window is eight
weeks. The command reads local Case Drill history. It writes an HTML report only with `--open`.

### Blind spots and carried fixes

The report compares the last six blind-cleared self and coach score pairs for each rubric
dimension. It needs four pairs before it assigns a quadrant. A positive self-minus-coach gap
of at least 0.75, with a one-point gap in at least half the pairs, is a blind spot. A negative
gap of at least 0.75 is a hidden strength under the same rule. A gap within 0.75 that does not
meet either rule is a known strength or known weakness, based on the phase bar. Two or more
human-scored videos in the last eight weeks can confirm a blind spot when the human scores are
at least 0.75 below the learner's average, or at least one point lower in half the pairs.
Otherwise the report marks it coach-only.

When a previous fix exists, the coach checks the next transcript for it. The check is
`yes`, `partly` or `no`; a positive check needs a verbatim quote and timestamp. An unsupported
quote makes the check missing. The coach also names the rubric dimension targeted by its fix.
Three low-gain fixes in five observations can create a stuck-habit growth area.
Fix follow-through counts `yes` and `partly` as applied. Its target is 70% through session 20.

### Observable moves

The coach checks these 15 moves against the transcript. A hit needs a verbatim quote and
timestamp. `concede_hold` is missing when no follow-up challenged a claim.

| Move key           | Dimension       | Observed behavior                                                    |
|--------------------|-----------------|----------------------------------------------------------------------|
| `listener_outcome` | Storytelling    | Name the listener's desired outcome in the headline                  |
| `decision_first`   | Strategy        | Name the business decision before architecture                      |
| `one_metric`       | Strategy        | Choose one primary metric and one or two guardrails                  |
| `unknowns`         | Strategy        | Name two or three unknowns that could change the recommendation      |
| `sponsor_skeptic`  | Leadership      | Name who wins, who resists and the trade-off                         |
| `messy_data`       | Domain          | Link a messy data feed to an operational guardrail                   |
| `failure_modes`    | System design   | Name two failure modes and their guardrails                          |
| `eval_plan`        | System design   | State offline evaluation and a shadow check                          |
| `cost`             | System design   | State transaction cost or running cost                               |
| `milestone`        | Product         | Scope a decision-ready milestone to the deadline                     |
| `value_math`       | Product         | State baseline, target, value and cost, with missing data flagged    |
| `open_loop`        | Storytelling    | End on a real choice for the listener                                |
| `answer_first`     | Leadership      | Start each follow-up answer with the answer                          |
| `concede_hold`     | Leadership      | Concede a fair point and hold the decision line when challenged      |
| `question_back`    | Leadership      | Ask a question that moves the decision forward                       |

### Delivery measures and trend rules

The scorecard displays four added measures:

| Measure                   | Calculation                                      | Target          |
| ------------------------- | ------------------------------------------------ | --------------- |
| Thinking time and freezes | Median adjusted latency; freeze count >5 seconds | Under 5 seconds |
| Pressure filler delta     | Pressure filler rate delta, rounded to 0.1       | At most 0       |
| Card read-back            | Distinct normalized four-word phrases            | Under 20%       |
| Hedged openings           | Literal hedge count across four openings         | 0 of 4          |

Adjusted latency for each follow-up is the nonnegative time from slide start to first spoken
word, minus estimated reading time at four words per second. The report shows the median
available latency and counts freezes above five seconds. Pressure filler delta compares
fillers per minute in the
interruption, follow-ups and question back with the story rate; it is missing when either
group has no speaking time. Card read-back counts distinct normalized four-word phrases from
the company profile, situation, data reality, constraint and ask that are repeated exactly in
the story, as a percentage; it is missing for Friday stories. Hedge phrases are counted in the first 30 story
seconds and the first ten words of each follow-up.

The hedge phrases are `i think`, `i guess`,
`i feel like`, `i suppose`, `maybe`, `probably`, `perhaps`, `hopefully`, `a little bit` and
`i'm not sure`.

The 22-row scoreboard includes six rubric averages, 15 move rates and calibration error.
Trends compare the latest five non-redo sessions with the preceding five. Both windows need
five samples. Scores and calibration error need a 0.5-point change; rates need 20 percentage
points. Timing and count measures need a 20% relative change and an absolute change of at least
0.5 seconds or one count. Otherwise the trend is `steady`.

### Growth-area ranking

The report merges candidates for the same dimension, keeps the top three and gives each one
drill and one watch metric. Confirmed blind spots rank at `4.0 + mean gap`; coach-only blind
spots rank at `3.0 + mean gap`. Stuck habits rank at `3.0 + fix share`. A dimension below the
phase bar ranks at `2.0 + phase-bar gap`. A context dip ranks at `1.0 + dip`; it needs six
non-redo sessions and an average at least 0.5 below the eight-week average. A composure flag
comes from two or more freezes or filler delta over 1.0 in the latest ten sessions. A move
below 80% needs five applicable sessions. A dimension drill uses the lowest-rate move below
80% for blind spots and below-phase-bar areas when five sessions exist, and otherwise uses that
dimension's existing focus line. A stuck-habit drill uses the dimension's lowest-rate move
after five applicable sessions, even when its rate is at least 80%. Context dips use a brief
for that listener family. A single-move area uses that move's drill line.

Listener roles map to fixed families. Context and seat summaries show group averages, counts
and overruns, never follow-up prompt text. Saturday redos count for calibration and move rates,
but not score trends, delivery trends or context dips.

### Real interview outcomes

Log a completed loop with one command:

* `fde-coach case real <YYYY-MM-DD> --outcome advanced`
* `fde-coach case real <YYYY-MM-DD> --outcome declined`

`--stage` and `--note` are optional. The command stores them in local
`~/FDE-Impromptu/state/case.json`. The report shows only outcome counts and the average
blind-cleared coach score from the 14 days before each loop. Stage and note values never go to
Claude or appear in the HTML report.

## Interview classics

Every interview loop asks the same ten questions, and each answer reads from four assets: a
positioning line, an index of stories with numbers, evidence of how the learner grows, and a reason
for the target company. People fail these questions because they rehearse one script per question,
and a script breaks on a new wording, a new listener or a follow-up. The layer practises the ten
inside Case Drill, with no practice or streak of its own, and keeps the four assets current. The
probe cards are `assets/opener_bank.json` (wordings, the shape of a top answer, the trap, the assets
each reads from); `case_classics.validate_opener_bank()` checks them.

| Classic | Where it is practised | Reads from |
|---|---|---|
| 1 Tell us a bit about yourself | the opener, first of every week | positioning line, evidence index |
| 2 Strengths and weaknesses | the opener | self-evidence |
| 3 Why do you want to work here? | the opener | target reason, evidence index |
| 4 Where do you see yourself in 5 years? | the opener | positioning line, self-evidence |
| 5 Why should we hire you? | the opener | evidence index, target reason |
| 6 A challenge at work and how you dealt with it | the Friday story | evidence index |
| 7 Greatest professional achievement | the Friday story | evidence index |
| 8 Why are you leaving your current job? | the opener | positioning line, target reason |
| 9 How do you handle stress and pressure? | the opener | self-evidence, evidence index |
| 10 Do you have any questions for us? | the Friday question back | target reason |

* **The opener.** Monday to Thursday (`case.opener.days`) one classic opens the case on its own slide,
  after the intro and before the cold brief and the story, hidden until it appears. The receiver gets
  more senior with the phase (a recruiter who checks fit and a clear story, a hiring manager who
  checks proof, a VP with a Chief Architect who check judgment and range) and the clock tightens (90,
  75, 60 seconds). Phase 1 shows the headline, proof and bridge shape, phase 2 three cue words,
  phase 3 nothing. Classics 3, 4, 5 and 8 name the target role when one is known (today's brief, the
  month-3 role, else the first of `case.target_roles`).
* **Rotation.** The first opener of a week is always classic 1. The other opener days pick from 2, 3,
  4, 5, 8 and 9 by the earliest next-drill date, from the export's spacing table (`NEXT_DRILL_DAYS`:
  a rating of 1 comes back in 2 days, a 5 in 30, an unrated one in 7), never the classic of the last
  opener. Each repetition uses the next wording. A Saturday redo repeats that day's classic in a
  wording not used that week. `fde-coach case generate --classic N` swaps today's opener (or reframes
  Friday's story with 6 or 7) and keeps the case.
* **The timeline.** The opener slide comes from the session (`session["opener"]`), never from today's
  settings, so a session recorded before it keeps its windows, metrics and chapters.
* **Scoring.** The opener is scored beside the case, never inside the six dimensions, so trends,
  quadrants and gates do not move. The learner scores it blind (`--opener N`, with or before the six;
  refused once the coach's are visible). The coach returns an `opener` block: a score with a verbatim
  quote, four moves (answer first, proof with a number, fits the receiver, bridge), the trap check and
  a model answer of at most 60 words (headline, proof, bridge). A move or trap quote that is not in
  the transcript is kept as missing, never a retry. The session stores a compact summary in
  `coach.opener`.
* **Code metrics.** Time to first claim (from the opener slide to the end of the first sentence, less
  reading time at four words a second; target 10 s or less in 4 of 5), a hedged opening (the same
  hedge list), and self read-back: the share of four-word phrases, after the first sentence, repeated
  from the last answer to the same classic (flagged over 40%; the first sentence is exempt so a
  stable positioning line can repeat). None of them enter the story, filler or pressure numbers.
* **Friday.** The story is told as the answer to classic 6 or 7, whichever the story library covers
  less (fewer stories averaging 4 or more, then fewer stories; a tie alternates). Its question back is
  the interviewer's "Do you have any questions for us?": the coach names the kind of question (their
  problem, how they decide, the open objection, or none) and writes one good question of each kind.
* **The evidence index.** For a Friday story the coach also returns `probes`, the classics it can
  answer (from 1, 2, 5, 6, 7 and 9). `fde-coach case promote` keeps them in the library. The growth
  report and the Sunday review show the coverage table: each of those classics with its strongest
  promoted story (date, the coach's `best_for` label and its average) or "no story yet". Briefs never
  appear.
* **Self-evidence.** The growth report holds three facts from blind-cleared data: a strength with
  proof (the top known or hidden strength and a transcript quote), an honest weakness (the top growth
  area, its drill, its watch metric and trend) and pressure evidence (thinking time, freezes and the
  pressure filler delta, with trends). On classics 2 and 9 the coach gets these as labels and numbers
  and checks `calibrated_self`: a hit when what the learner named matches the data, or comes with a
  practice and a measured trend; null with fewer than four paired sessions. A mismatch reads "You
  named X. Your data shows Y."
* **Positioning.** `case.positioning` (local config) is the learner's one-sentence line. On classics
  1, 4, 5 and 8 the coach says whether the answer agrees with it.
* **Measures.** `fde-coach case growth` shows the rotation (times asked, last rating, when each comes
  back) and seven measures: time to first claim, trap avoided (80% of the last 10), opener calibration
  (0.75 or less over the last 6), calibrated self (4 of the last 5), positioning agreement (4 of the
  last 5), self read-back (under 40%) and story coverage. Real interview readiness adds the 14-day
  opener average before each loop. Treat every threshold as a starting point; recalibrate after 20
  openers.
* **Export.** Each opener is one Questions row in `Motivation & fit`, merged by classic across
  wordings, with the coach's model answer headline first. The Stories tab's `Best for` adds the
  classics a story answers.
* **Privacy.** Openers are about the learner's real career. Names in `case.private_names` are flagged
  and redacted before the coach sees a transcript, `case.positioning` stays in local config, and the
  coverage table carries labels and scores only.

## Files

`assets/case_bank.json` (the offline bank), `assets/opener_bank.json` (the ten interview classics),
`case_classics.py` (probe cards, rotation, coverage, self read-back), `case.py` (bank, spine, phases, domains,
generation), `case_deck.py` (deck, timeline, chapters, windows), `case_card.py` (case card and
`.drawio` problem-space map), `case_session.py` (spec, YouTube description, public API),
`transcribe.py`, state in `~/FDE-Impromptu/state/case.json`, pages and `.drawio` maps in
`~/FDE-Impromptu/case/`, videos in `~/Movies/FDE-Impromptu/case/`, launchd agent
`com.fdecoach.case`, calendar event ids `fdecaseYYYYMMDD`.
