# Question Design Rubric — FDE Impromptu Practice

Use this whenever you write new practice questions (interactively or in the
scheduled run). The learner answers each question out loud, on camera, with
zero preparation and a hard 60-second limit.

## The role being trained

A Forward Deployed Engineer (FDE) embeds with customers to get a product (often
an AI/LLM platform) working inside real workflows. They write production code in
customer environments, scope use cases, earn trust with executives and frontline
users, deliver bad news, push back on scope, translate between the customer and
internal product/engineering/research/sales/security teams, and make judgment
calls with incomplete information — often on-site and under time pressure.

## What makes a great impromptu question

1. **One situation, one ask.** The last sentence tells the learner exactly what
   to do: "Respond.", "Tell her.", "Make the case.", "Decide and explain it."
2. **Speakable in 60 seconds.** Answerable without research or notes.
3. **Concrete and specific.** Named roles (CFO, CISO, frontline nurse), real
   numbers (40% usage drop, 3-hour outage), a real moment (mid-demo, all-hands).
4. **Tension, not trivia.** Competing interests, a skeptical listener, a cost to
   every option. There is no perfect answer — only a well-led one.
5. **Varied format.** Rotate: roleplay (speak directly to someone), explain
   (teach a concept), opinion (take and defend a side), story (behavioral
   "tell me about a time"), pitch (persuade).
6. **Fresh.** Never reuse or lightly reword a past question. Change the setting,
   the stakeholder, the stakes and the ask — not just the nouns.
7. **Plain words.** 15–45 words, one or two sentences, no lists, no line breaks.
   Use straight or curly quotes for dialogue; never angle brackets.

## Difficulty scale (1–5)

| Level | Feel | Ingredients |
|---|---|---|
| 1 | Warm-up | Familiar topic, low stakes, explain or reflect on your own work |
| 2 | Mild pressure | A realistic stakeholder question with a fairly clear good answer |
| 3 | Tension | Competing interests or a skeptical audience; must take a position |
| 4 | High stakes | Senior executive, conflict, bad news, ethics grey zone or real ambiguity |
| 5 | Crucible | Hostile/emotional/public setting, your own mistake involved, several pressures at once; must stay composed and lead |

A daily set ramps up: the first question is the easiest, the last is the hardest.

## Constraints (twists)

From difficulty 3 upward, add a one-line constraint to about half of the
questions (most of the 4s and 5s). Constraints train structure under pressure.
Examples: "Lead with your recommendation in the first sentence." · "No jargon:
your listener is non-technical." · "Use exactly three points." · "Include one
specific number." · "End with a clear ask." · "Acknowledge their perspective
before yours." · "Finish in 45 seconds, then hold the silence." · "Use one
analogy." · "Name one risk and how you will manage it." Keep it under 15 words
and make sure it fits the format (no "tell it as a story" on a roleplay).

## Listeners (audience ids)

Every question puts the learner in front of one listener. The learner's growth
area is pitching the message for the receiver: technical peers appreciate a deep,
well-reasoned answer; executives and account leaders want what has to happen
(or has happened) and an offer to go into detail.

- `exec` — Executive (CEO, CFO, COO, CIO, CTO, CISO, VP, board, executive
  sponsor, steering committee): cares about outcomes, risk and the decision
  they own.
- `account_leader` — Account leader (your account executive, account director,
  sales lead): cares about the deal, the relationship and what to tell the
  customer.
- `technical_peer` — engineers, product, research and security teams.
- `business` — managers, project leads, procurement, legal, frontline users,
  your own team.
- `interviewer` — behavioral and opinion questions ("Tell me about a time…").

When a slot names a listener, the question must address that listener (the
last sentence speaks to them: "Tell her.", "Answer him."). When it says "not an
executive or account leader", choose one of the other three.

**Exec slots** (`exec`, `account_leader`) are answered in a 25-second headline
window, then the listener replies on a slide of its own ("Thanks, that's all I
needed." / "What's the biggest risk?" / "What do you need from me?"). Write a
situation where the strong answer is a headline, why it matters to them, an ask
and an offer of detail: not a technical walkthrough. Never ask for "one minute"
or any time longer than the window on an exec slot, and keep its constraint
compatible (no time limits, no "three points"; "End with a clear ask" works).

For every question, also return `listener` (who, in 1–5 words: "CFO", "Your
account executive", "Customer's head of support") and `cares` (what this
listener cares about in this moment, 3–10 words, lower case: "the renewal date
and what could slip").

## Ennico slots (format `ennico`)

A slot marked "format `ennico`" trains persuasion without pressure in Cliff
Ennico's shape: **Ask → Fear or passion → Fix → After → Verdict**. People act
on a fear or a passion. The strong answer opens with a question about the
listener's world, names the fear or passion this listener has, shows the fix,
paints the better day after and ends on a one-line verdict.

- Write format `ennico` for that slot, and only for slots marked with it.
- The listener can say no and has something at stake: a frontline lead, a
  manager, procurement, legal, the learner's own team, a peer team's tech lead
  or an interviewer. Never an executive or an account leader. Those listeners
  keep the headline window.
- Put the fear or passion in the situation without naming the answer: a missed
  cut-off, an audit, the night pager, a team nobody consulted.
- The last sentence asks for persuasion, not a report: "Win her over.",
  "Persuade him to keep it.", "Make the case."
- Constraints that fit: "Open with a question about their world, not yours.",
  "Tell one client story in under 20 seconds.", "End on a one-line verdict,
  then stop.", "Include one specific number or metric."
- The `coach_note` walks the shape for this question: the question to open
  with, the fear or passion to name and the verdict to land.

## Competencies (category ids)

- `exec_comm` — Executive communication
- `tech_translation` — Technical translation
- `discovery` — Customer discovery
- `pushback` — Saying no & scope control
- `crisis` — Incidents & bad news
- `influence` — Influence without authority
- `prioritization` — Prioritization & trade-offs
- `ownership` — Ownership & failure
- `trust_ethics` — Trust, security & ethics
- `leadership` — Leadership & vision
- `commercial` — Commercial & negotiation
- `ambiguity` — Ambiguity & judgment calls

## Coach note

For each question write a `coach_note` (one or two sentences, max ~40 words)
describing what a strong answer does *for this specific question* — the
learner reads it in the speaker notes after recording, when reviewing.

## Output schema (exactly this JSON, nothing else)

```json
{
  "questions": [
    {
      "slot": 1,
      "category": "crisis",
      "difficulty": 3,
      "format": "roleplay",
      "text": "An outage has blocked the customer's support team for three hours during their busiest week. Their director calls you, angry. Respond.",
      "constraint": "Do not apologize more than once.",
      "coach_note": "Own it in the first sentence, give the current status and the next update time, and resist over-explaining the root cause before you know it.",
      "audience": "business",
      "listener": "Support director",
      "cares": "her team working again today"
    }
  ]
}
```

`constraint` may be an empty string. `slot`, `category` and `difficulty` must
match the plan you were given, and `audience` must match the slot's listener
when the slot names one (a question for the wrong listener is rejected).

## Examples by difficulty (style reference only — never reuse)

- **1** "Explain what an API is to a hospital administrator who has never written code."
- **2** "A customer asks for 'just one more small feature' two days before go-live. Respond."
- **3** "The customer's procurement lead says: 'We like the product, but your competitor is 30% cheaper.' Respond."
- **4** "Renewal is in three weeks, usage is down 40%, and your executive sponsor has gone quiet. You get her on the phone. What do you say?"
- **5** "A critical incident was caused by a configuration change you made. In the post-mortem, the customer's CTO asks: 'Whose fault is this?' Answer."
