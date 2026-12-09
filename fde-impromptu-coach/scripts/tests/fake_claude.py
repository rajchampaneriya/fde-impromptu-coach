#!/usr/bin/env python3
"""Stand-in for the `claude` CLI used by the tests: reads the slot plan from the
prompt and answers with a Claude-Code-style JSON envelope.

FAKE_CLAUDE_MODE: ok (default) | error | garbage | dupes | partial | fenced | wrong_listener |
wrong_format (an Ennico slot written as a roleplay)
Also answers the pronunciation annotation prompts (library mode) and the exec
answer key prompt (FAKE_CLAUDE_ANSWERS: ok (default) | long | error | garbage | partial), with an
Ennico answer for every Ennico slot.
"""
import json
import os
import random
import re
import sys

SCENES = ["a logistics customer", "a regional bank", "a hospital network", "a retail chain", "an insurer",
          "a utility company", "a biotech lab", "a city transit agency", "an airline", "a law firm",
          "a manufacturing plant", "a telecom operator", "a university", "a shipping port", "a food distributor"]
PEOPLE = ["COO", "CISO", "head of claims", "night-shift supervisor", "procurement director", "general counsel",
          "VP of engineering", "chief nursing officer", "plant manager", "data protection officer"]
LISTENERS = {"exec": [("CFO", "cost and return"), ("COO", "operations on time"), ("CEO", "growth and risk")],
             "account_leader": [("account executive", "the renewal"), ("account director", "the deal")]}
TWISTS = ["the pilot missed its accuracy target by 7%", "their board meets tomorrow morning",
          "a competitor just offered a free proof of concept", "the integration exposed a data-retention gap",
          "two of their teams want opposite things", "your own estimate slipped by three weeks",
          "the champion who sponsored you just resigned", "usage fell 35% after the last release"]


def main() -> int:
    prompt = sys.argv[sys.argv.index("-p") + 1] if "-p" in sys.argv else sys.stdin.read()
    if os.environ.get("FAKE_CLAUDE_PROMPT_LOG"):
        with open(os.environ["FAKE_CLAUDE_PROMPT_LOG"], "a", encoding="utf-8") as fh:
            fh.write(prompt + "\n=====\n")
    mode = os.environ.get("FAKE_CLAUDE_MODE", "ok")
    if mode == "error":
        print(json.dumps({"type": "result", "is_error": True, "result": "usage limit reached"}))
        return 0
    if mode == "garbage":
        print("I cannot help with that")
        return 0
    if "# Case rubric" in prompt:
        return case_gen(prompt)
    if "# Case diagram rubric" in prompt:
        return case_diagram(prompt)
    if "# Coach rubric" in prompt:
        return case_coach(prompt)
    if "# Answer key slots" in prompt:
        return answer_key(prompt)
    if "pronunciation annotation" in prompt.lower():
        return annotate(prompt)
    if "pronunciation practice" in prompt.lower():
        return pronounce(prompt, mode)
    slots = re.findall(r"- slot (\d+): category `([a-z_]+)`[^\n]*difficulty (\d)(?:, listener `([a-z_]+)`)?", prompt)
    rng = random.Random(prompt[-4000:] + os.environ.get("FAKE_CLAUDE_SALT", ""))
    questions = []
    for n, (slot, cat, diff, aud) in enumerate(slots):
        if mode == "partial" and n % 2:
            continue
        if mode == "dupes":
            text = ("An outage has blocked the customer's support team for three hours during their busiest "
                    "week. Their director calls you, angry. Respond.")
        else:
            calm = [x for x in PEOPLE if x not in ("COO", "CISO", "VP of engineering", "chief nursing officer")]
            person = (rng.choice(LISTENERS[aud])[0] if aud in LISTENERS else
                      rng.choice(calm if f"slot {slot}: " in prompt and "not an executive" in
                                 prompt.split(f"slot {slot}: ", 1)[1].split("\n", 1)[0] else PEOPLE))
            who = f"Your {person}" if aud == "account_leader" else f"Their {person}"
            text = (f"You are embedded with {rng.choice(SCENES)} ({rng.randint(100, 999)} staff) and "
                    f"{rng.choice(TWISTS)}. {who} asks what you recommend "
                    f"in case {rng.randint(1000, 9999)}. Respond.")
        item = {"slot": int(slot), "category": cat, "difficulty": int(diff), "format": "roleplay",
                "text": text, "constraint": "Lead with your recommendation." if int(diff) >= 3 else "",
                "coach_note": "Recommendation first, one fact, one risk, one clear next step."}
        if aud in LISTENERS and mode != "dupes":
            listener, cares = next((p, c) for p, c in LISTENERS[aud] if p in text)
            item.update(audience="technical_peer" if mode == "wrong_listener" else aud,
                        listener=listener[0].upper() + listener[1:], cares=cares)
        line = prompt.split(f"slot {slot}: ", 1)[1].split("\n", 1)[0] if f"slot {slot}: " in prompt else ""
        if "format `ennico`" in line and mode != "wrong_format":
            item.update(format="ennico", audience="business")
        questions.append(item)
    body = json.dumps({"questions": questions})
    if mode == "fenced":
        body = "Here you go:\n```json\n" + body + "\n```"
    print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": body}))
    return 0


CASE_COMPANIES = ["Quillmarsh Mutual", "Brackenfold Energy", "Tidewater Grocers", "Larkspur Health", "Cinderpeak Telecom",
                  "Oakhaven Freight", "Mirefield Water", "Saltmoor Insurance"]
CASE_SITUATIONS = [
    "Loan officers approve small-business credit by hand in nine days while two rival lenders answer in one, and 30% "
    "of applicants walk away before a decision.",
    "Night-shift dispatchers send repair crews to the wrong substation 1 time in 8 because fault alarms from three "
    "control systems arrive out of order.",
    "Fresh bakery lines are thrown away at closing in 40 stores while 25 others sell out by noon, and margins fell "
    "two points this year.",
    "Discharge summaries take 6 hours to reach community nurses, so a fifth of elderly patients return to the "
    "emergency ward within a month.",
    "Business customers wait 11 days for a new leased line because every order is re-keyed into four provisioning "
    "tools by hand.",
    "Customs brokers miss 14% of tariff code changes, and the fines from misdeclared containers doubled in eighteen "
    "months.",
    "Leak reports from residents reach the repair team after 3 days on average, while a third of treated water never "
    "reaches a tap.",
    "Pet insurance claims with vet invoices in five formats take 12 days to pay, and renewal rates dropped to 71%.",
]


def case_gen(prompt: str) -> int:
    """A valid case for the rubric. FAKE_CLAUDE_CASE: ok | dupes (always the same situation and company) |
    real_name (a real company's name) | bad (a follow-up set out of seat order)."""
    mode = os.environ.get("FAKE_CLAUDE_CASE", "ok")
    past = prompt.split("# Past cases", 1)[1] if "# Past cases" in prompt else ""
    n = len(re.findall(r"^- (?!\(none yet\))", past, re.MULTILINE))
    i = 0 if mode == "dupes" else (n + (3 if "# Today's brief" in prompt else 0)) % len(CASE_SITUATIONS)
    company = "Walmart Grocers" if mode == "real_name" else CASE_COMPANIES[i]
    techs = re.search(r"techniques: one to three of ([a-z_, ]+)", prompt)
    first = techs.group(1).split(", ")[:2] if techs else ["forecasting"]

    def fu(a: str, b: str, c: str) -> list:
        return [{"seat": "listener", "text": a}, {"seat": "skeptic", "text": b}, {"seat": "people", "text": c}]

    sets = [fu("If I fund this, what does it save us in the first year, and when will I see it in the numbers?",
               "How do you know it works before it touches a real customer, and what is your fallback when the data is late?",
               "Why would the frontline team trust a recommendation they did not ask for and cannot see inside?"),
            fu("What decision do you need from me this quarter, and what happens if I say no?",
               "What does one prediction cost to serve at our volume, and where does it break first?",
               "Who loses work or status if this ships, and how do you keep them on side?")]
    if mode == "bad":
        sets[0] = list(reversed(sets[0]))
    if mode == "malformed":
        sets = [[x["text"] for x in s] for s in sets]   # plain strings instead of objects
    case = {
        "company": company,
        "company_profile": f"A regional business with {1000 + 137 * i} staff across {12 + i} sites and a growing backlog",
        "situation": CASE_SITUATIONS[i],
        "data_reality": "The records live in two systems that disagree on one row in ten, and the field notes are free text.",
        "constraint": "The board wants a result inside one quarter with no new headcount.",
        "constraint_kind": "timeline",
        "listener": {"role": "Chief Operating Officer", "cares": "a visible result this quarter"},
        "ask": "Design the system that fixes this, and the first slice users touch.",
        "metrics": ["decision turnaround days", "applicant drop-off rate", "manual review share", "cost per decision"],
        "techniques": first,
        "interruption": "Stop. Why should I believe that number?",
        "follow_ups": sets,
    }
    print(json.dumps({"type": "result", "subtype": "success", "is_error": False,
                      "result": json.dumps({"case": case})}))
    return 0


def case_diagram(prompt: str) -> int:
    """Bespoke `.drawio` problem map. FAKE_CLAUDE_DIAGRAM: ok (default) | unrefined_first (first
    attempt leaves grid=1, a colored fill and no inspection summary; retry refines it)."""
    mode = os.environ.get("FAKE_CLAUDE_DIAGRAM", "ok")
    retry = "previous attempt failed visual/layout inspection" in prompt
    m = re.search(r"```xml\s*(<mxfile[\s\S]+?</mxfile>)\s*```", prompt)
    xml_text = m.group(1) if m else ""
    xml_text = xml_text.replace('host="fde-coach"', 'host="fde-coach-claude"', 1)
    inspection = ("Verified light #FFFFFF canvas, grid=0, monochrome #111111/#555555 ink, "
                  ">=16px card spacing, unclipped text heights and clean orthogonal routing.")
    if mode == "unrefined_first" and not retry:
        xml_text = xml_text.replace('grid="0"', 'grid="1"', 1).replace("fillColor=#FAFAFA", "fillColor=#1F5FBF", 1)
        inspection = ""
    print(json.dumps({"type": "result", "subtype": "success", "is_error": False,
                      "result": json.dumps({"xml": xml_text, "inspection": inspection})}))
    return 0


CASE_MOVE_KEYS = (
    "listener_outcome", "decision_first", "one_metric", "unknowns", "sponsor_skeptic", "messy_data",
    "failure_modes", "eval_plan", "cost", "milestone", "value_math", "open_loop", "answer_first",
    "concede_hold", "question_back",
)


OPENER_MODEL = {"headline": "I turn messy legacy rules into working AI systems for operations teams.",
                "proof": "Last year my team cut a claims backlog by forty percent in one quarter.",
                "bridge": "That is the work this role needs, and I can walk you through it."}
QUESTIONS_FOR_US = {
    "their_problem": "What would make the first ninety days a clear success for this team?",
    "how_they_decide": "What separates a good forward deployed engineer from a great one here?",
    "open_objection": "Is there anything in what you heard today that makes you hesitate about me?",
}


def case_coach(prompt: str) -> int:
    """The coach's scorecard. FAKE_CLAUDE_COACH_SCORES sets the six scores (default 3,3,3,3,3,3);
    FAKE_CLAUDE_MOVES, FAKE_CLAUDE_FIX_CHECK and FAKE_CLAUDE_FIX_DIM override growth fields.
    The interview classics: FAKE_CLAUDE_OPENER_SCORE (default 3), FAKE_CLAUDE_OPENER=bad_quote,
    FAKE_CLAUDE_SELF_MATCH=false, FAKE_CLAUDE_POSITIONING=strays, FAKE_CLAUDE_PROBES (JSON list)."""
    scores = [int(x) for x in os.environ.get("FAKE_CLAUDE_COACH_SCORES", "3,3,3,3,3,3").split(",")]
    case_part = prompt.split("# The case\n", 1)[1] if "# The case\n" in prompt else prompt   # the rubric names fields too
    retry = "previous attempt was rejected" in prompt
    beats = ("hook", "headline", "clarity", "alignment", "reality", "execution", "open_loop")
    body = {
        "model_answer": {b: f"The {b.replace('_', ' ')} beat says one clear thing with a number, like 15% fewer write-offs."
                         for b in beats},
        "follow_up_answers": ["About a million in year one, visible by month three. I need the data access by Friday."
                              for _ in re.findall(r"^- Follow-up \d", prompt, re.MULTILINE)],
    }
    if "write `interruption_answer`" in prompt:
        body["interruption_answer"] = "Because it comes from your own last eighteen months of data. I'd prove it on one region."
    if "also write `best_for`" in prompt:
        body["best_for"] = "A time your first plan failed and you changed course"
    if "None: no transcriber" not in prompt:
        lines = re.findall(r"^\[(\d+:\d\d)\] (.+)$", prompt.split("# Transcript", 1)[1], re.MULTILINE)
        at, text = next(((a, t) for a, t in lines if len(t.split()) >= 4), ("0:16", "I recommend we start small"))
        quote = " ".join(text.split()[:8])
        if os.environ.get("FAKE_CLAUDE_COACH") == "bad_quote" and not retry:
            quote = "we will triple revenue with quantum blockchain magic"
        dims = ("storytelling", "strategy", "domain", "system_design", "product", "leadership")
        body["scores"] = {d: {"score": s, "quote": quote, "at": at,
                              "feedback": "Name the metric and the number before you explain the method."}
                          for d, s in zip(dims, scores)}
        if os.environ.get("FAKE_CLAUDE_COACH") == "malformed":
            body["scores"] = {d: s for d, s in zip(dims, scores)}   # plain numbers instead of objects
        body["fix"] = "Say the recommendation before any background, inside 20 seconds."
        body["fix_dimension"] = os.environ.get("FAKE_CLAUDE_FIX_DIM", "strategy")
        moves = {key: {"hit": False, "quote": "", "at": ""} for key in CASE_MOVE_KEYS}
        moves["concede_hold"]["hit"] = None
        if "Kind: Friday story" in prompt:
            moves["cost"]["hit"] = None
        if os.environ.get("FAKE_CLAUDE_MOVES"):
            moves.update(json.loads(os.environ["FAKE_CLAUDE_MOVES"]))
        body["moves"] = moves
        if "# Prior fix to check" in prompt:
            body["fix_check"] = {"applied": "yes", "quote": quote, "at": at}
            if os.environ.get("FAKE_CLAUDE_FIX_CHECK"):
                body["fix_check"] = json.loads(os.environ["FAKE_CLAUDE_FIX_CHECK"])
    heard = "None: no transcriber" not in prompt
    if "Write the `opener` block" in case_part:
        opener = {"model_answer": dict(OPENER_MODEL)}
        if heard:
            hit = {"hit": True, "quote": quote, "at": at}
            moves = {k: dict(hit) for k in ("opener_answer_first", "opener_proof", "opener_receiver", "opener_bridge")}
            if os.environ.get("FAKE_CLAUDE_OPENER") == "bad_quote":
                moves["opener_proof"]["quote"] = "we will triple revenue with quantum blockchain magic"
            if "# Self-evidence" in case_part:     # answers even when told the data is not ready
                match = os.environ.get("FAKE_CLAUDE_SELF_MATCH", "true") != "false"
                moves["calibrated_self"] = dict(hit) if match else {"hit": False, "quote": "", "at": ""}
                opener["self_check"] = {"named": "being too detailed with executives",
                                        "data": "strategy is your top growth area", "match": match}
            opener.update(score=int(os.environ.get("FAKE_CLAUDE_OPENER_SCORE", "3")), quote=quote, at=at,
                          feedback="Say the result with its number in your second sentence, then stop.",
                          moves=moves, trap={"avoided": True, "quote": "", "at": ""})
            if "# The learner's positioning line" in case_part:
                agrees = os.environ.get("FAKE_CLAUDE_POSITIONING", "agrees") == "agrees"
                opener["positioning"] = {"agrees": agrees, "note": "Same claim as your line, with new proof." if agrees
                                         else "The answer leads with team size, not the line about rules and AI."}
        body["opener"] = opener
    if "`probes`" in case_part:
        body["probes"] = json.loads(os.environ.get("FAKE_CLAUDE_PROBES", "[6, 9]"))
    if "`questions_for_us`" in case_part:
        body["questions_for_us"] = dict(QUESTIONS_FOR_US)
        if heard:
            body["question_back_kind"] = os.environ.get("FAKE_CLAUDE_QB_KIND", "their_problem")
    print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": json.dumps(body)}))
    return 0


def answer_key(prompt: str) -> int:
    """Model answers that pass the rubric: 'long' writes an 87-word exec answer (rejected),
    'partial' answers only the first slot."""
    mode = os.environ.get("FAKE_CLAUDE_ANSWERS", "ok")
    if mode == "error":
        print(json.dumps({"type": "result", "is_error": True, "result": "usage limit reached"}))
        return 0
    if mode == "garbage":
        print("Sorry, no.")
        return 0
    body_text = prompt.split("# Answer key slots", 1)[1]
    blocks = re.split(r"\n(?=- slot \d+ )", body_text)
    answers = []
    for block in blocks:
        m = re.match(r"- slot (\d+) \u00b7 listener: ([^(\n]+)", block.strip())
        if not m:
            continue
        slot, listener = int(m.group(1)), m.group(2).strip()
        so_what = "It keeps your launch date safe and your team out of firefighting next week."
        if mode == "long":
            so_what += (" There is also a long technical story about queues, retries, certificates, regions, "
                        "caches, failover drills, the batch scheduler and the way the vendor's model handles "
                        "context windows, which matters a great deal to anyone who runs it in production.")
        item = {
            "slot": slot,
            "headline": f"The pilot works; I need one decision from you by Friday, {listener}.",
            "answer": [
                {"move": "headline", "text": "The pilot works, and we can go live on the 15th."},
                {"move": "so_what", "text": so_what},
                {"move": "ask", "text": "I need your approval for the data access by Friday."},
                {"move": "offer", "text": "Happy to walk you through the numbers if useful."},
            ],
            "detail": ["Accuracy rose from 81% to 93% on 400 reviewed cases.",
                       "The access request covers two read-only tables."],
            "trap": "Opening with the model architecture: the listener hears complexity, not a decision.",
        }
        if "write `reply_answer`" in block:
            item["reply_answer"] = "The data access. Without it by Friday, go-live moves a week."
        if "write `ennico`" in block:
            item["ennico"] = [
                {"move": "question", "text": "When did a late approval last cost your team a weekend?"},
                {"move": "fear", "text": "I'd bet the worry is doing it all again at month-end."},
                {"move": "story", "text": "A claims team we worked with cut weekend work by 60% in six weeks."},
                {"move": "fix", "text": "The assistant drafts each approval, and a person signs it in one click."},
                {"move": "after", "text": "Picture Friday at five: the queue is empty and nobody stays late."},
                {"move": "verdict", "text": "Same team, fewer weekends."},
            ]
        answers.append(item)
        if mode == "partial":
            break
    print(json.dumps({"type": "result", "subtype": "success", "is_error": False,
                      "result": json.dumps({"answers": answers})}))
    return 0


def pronounce(prompt: str, mode: str) -> int:
    """Valid paragraph for the pronunciation rubric; 'dupes' always returns the
    same paragraph so the novelty check rejects it."""
    if mode == "dupes":
        words = ["hierarchy", "prioritize", "verdict", "threshold", "algorithm"]
    else:
        words = re.findall(r"^- ([a-z']+)$", prompt, re.MULTILINE)
        if len(words) < 5:
            words = (words + ["colleague", "articulate", "rhythm", "paradigm", "suite"])[:5]
    rng = random.Random(prompt[-2000:] + os.environ.get("FAKE_CLAUDE_SALT", ""))
    leads = ["This morning the customer asked about", "Yesterday's review surfaced",
             "The quarterly plan hinges on", "Their lead engineer questioned our",
             "The migration checklist starts with", "Nobody on the call could settle the"]
    tails = ["before the board call", "during the pilot review", "after the incident drill",
             "in front of the auditors", "before Friday's demo", "during the vendor call"]
    sentences = ["Let me give you the short version of where we stand this week."]
    for i, w in enumerate(words):
        sentences.append(f"{rng.choice(leads)} the {w} question, and the same {w} concern returned "
                         f"{rng.choice(tails)}.")
        if i == 2:
            sentences.append("I wrote the numbers down twice, checked them twice, and kept the slide to one line.")
    sentences.append("That is the whole update: clear words, plain numbers, and a decision we can defend.")
    body = json.dumps({
        "paragraph": " ".join(sentences),
        "target_words": [{"word": w, "respelling": w.upper(), "stress": w.upper(),
                          "tip": "Slow down on this word."} for w in words],
        "focus_sounds": ["th"],
        "closing_question": "Before your next customer update, which number will you double-check and state in one plain sentence?",
    })
    print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": body}))
    return 0


def annotate(prompt: str) -> int:
    """Library mode: Claude only marks up words. Passage mode picks the five
    longest words of the passage; word mode annotates the listed words."""
    if "# Passage (copy words exactly from here)" in prompt:
        text = prompt.split("# Passage (copy words exactly from here)", 1)[1].split("Return only")[0]
        words = []
        for w in sorted(set(re.findall(r"[A-Za-z]{4,}", text)), key=lambda x: (-len(x), x)):
            if w.lower() not in words:
                words.append(w.lower())
        words = words[:5]
    else:
        block = prompt.split("# Words to annotate", 1)[1].split("Return only")[0]
        words = re.findall(r"^- ([a-z']+)$", block, re.MULTILINE)
    body = json.dumps({"target_words": [{"word": w, "respelling": w.upper(), "stress": w.upper(),
                                         "tip": "Slow down on this word."} for w in words],
                       "focus_sounds": ["stress"]})
    print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": body}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
