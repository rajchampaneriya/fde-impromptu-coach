# Ennico mode: persuade without pressure

Ennico mode adds a daily rep in the way Cliff Ennico persuades. He is a small-business lawyer, the
author of the syndicated column *Succeeding in Your Business* and a co-creator of MoneyHunt, the
public-television show where founders pitched to a panel and got blunt feedback on the pitch.

This file is the rubric and the design. The rules Claude reads when it writes questions and model
answers live in the *Ennico slots* sections of `question_design.md` and `answer_design.md`. Keep the
three files in step.

Ennico mode is off by default. Turn it on with `fde-coach config --set ennico_mode.enabled=true`.

## The shape

`Ask → Fear or passion → Fix → After → Verdict`

His own sales method has three steps. Get the listener talking with questions. Focus on a fear or a
passion you can do something about. Then offer the solution and show the better life it brings. The
source is listed at the end. Ennico mode adds his habit of closing on a one-line verdict.

1. **Ask.** Open with a question about the listener's world. In a one-way answer it works as a
   question they answer in their head: "When did a mis-pick last cost you the evening truck?"
2. **Fear or passion.** Name the one this listener actually has and that you can fix. People act on a
   fear or a passion, not on a feature list.
3. **Fix.** Show how you fix it, in the words this listener uses.
4. **After.** Paint the better day: who does what differently, and when.
5. **Verdict.** One short line, 12 words at most. Then stop.

Two habits run through the whole answer: one real client story with a number, and one light, dry
aside.

## Where Ennico slots go

Exec slots and Ennico slots train different listeners, and the coach keeps them apart.

| Listener | Slot | Why |
| --- | --- | --- |
| Executive, account leader | Exec slot | They want the outcome and an offer of detail. An opening question costs them time. |
| Frontline lead, manager, procurement, legal, your own team, a peer team's tech lead, an interviewer | Ennico slot | They can say no, and they have a fear or a passion at stake. Persuasion works better than a report. |

`ennico_mode.focus_slots`, default 1, sets how many of the five slots become Ennico slots. The coach
never picks a slot whose listener is an executive or an account leader. It prefers a competency that
still has an unused Ennico question in the bank, so the offline fallback keeps the promise too.

## The rubric: six checks, 0 to 2 each

Score the take while you watch the video. The speaker notes and the answer key list the same six
checks.

| Check | 0 | 1 | 2 |
| --- | --- | --- | --- |
| Ask | Opened with yourself or background | Opened with a question, but a generic one | Opened with a specific question about their day |
| Fear or passion | None named | Generic, such as "efficiency" | Specific to this listener, in their words |
| After | Features only | A benefit in general terms | A picture they can see: who, when, what changes |
| Story | None | An example with no person or number | One client story, under 20 seconds, with a number |
| Verdict | Trailed off, for example "so yeah" | A summary, or kept talking after it | 12 words or fewer, then silence |
| Wry line | None, or a joke at their expense | Forced | Dry and natural, then back to the point |

The total is out of 12. Take the lowest check as tomorrow's one fix.

## Writing Ennico questions

- One listener who can say no and has something at stake. Never an executive or an account leader.
- Make the fear or passion findable in the question: a missed cut-off, an audit, the night pager, a
  team nobody consulted. Do not name the answer.
- The last sentence asks for persuasion: "Win her over.", "Persuade him to keep it.", "Make the case."
- 15 to 45 words, like every impromptu question.
- In `assets/question_bank.json`, the constraints that fit the shape list the format `ennico`. The bank
  holds at least one Ennico question for every competency except executive communication, each with a
  `coach_note` that walks the shape for that question.

## The Ennico answer in the answer key

For an Ennico slot the answer key keeps the full exec ladder and adds `ennico`: 5 or 6 tagged
sentences, 45 to 130 words, about 20 to 50 seconds aloud. The moves are `question`, `fear`, an optional
`story`, `fix`, `after` and `verdict`. The first sentence ends with a question mark. The verdict is 12
words at most. The card shows two versions of the same moment, the 25-second exec answer and the
Ennico answer, then the six checks.

## Beyond the daily slot

These drills sit outside the coach for now.

- **MoneyHunt drill, weekly.** Record an 8-minute pitch for one use case, then critique it in 60
  seconds the way a blunt panel would. Score it with the six checks.
- **Shadowing.** His recorded talks, including his award-winning sales talk, are on his YouTube
  channel. Study a 20-second segment and repeat it, matching his rhythm and pauses rather than his
  accent. Then say the same idea in your own words. Keep links only. Never commit a transcript or his
  audio, the same rule as Weekend Stage.
- **Story bank.** Ten anonymised client stories of 60 seconds each, each ending on a one-line lesson.
  No real customer names in this repo.

## Source

- Cliff Ennico, "How To Sell Anything To Anybody . . . In Three Easy Steps", *Succeeding in Your
  Business*, Creators Syndicate, 4 August 2008:
  https://www.creators.com/read/succeeding-in-your-business/08/08/how-to-sell-anything-to-anybody-in-three-easy-steps
- The MoneyHunt format: https://en.wikipedia.org/wiki/MoneyHunt
