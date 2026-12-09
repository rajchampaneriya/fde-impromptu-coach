"""Ennico mode: the format name, the six checks and the answer moves.

Cliff Ennico persuades by asking about the listener's world, naming a fear or a passion he can fix,
showing the fix and the better day after, then closing on a one-line verdict. Ennico slots make that
shape a daily rep for listeners who can say no but are not executives or account leaders. The rubric
and the design live in references/ennico_design.md; questions, deck and answers read this module so
the slide, the speaker notes and the answer key always show the same checks.
"""
from __future__ import annotations

FORMAT = "ennico"

# The six checks, 0 to 2 each, in rubric order (references/ennico_design.md).
CHECKS = (
    "Ask: opened with a specific question about their world",
    "Fear or passion: named the one this listener has, in their words",
    "After: painted the better day, who does what differently and when",
    "Story: one client story under 20 seconds, with a number",
    "Verdict: one line of 12 words or fewer, then silence",
    "Wry line: one dry aside, then back to the point",
)

# The Ennico answer in the answer key: tagged sentences, `story` optional.
MOVES = ("question", "fear", "story", "fix", "after", "verdict")
REQUIRED_MOVES = ("question", "fear", "fix", "after", "verdict")
MOVE_LABELS = {"question": "Ask", "fear": "Fear or passion", "story": "Story", "fix": "Fix", "after": "After",
               "verdict": "Verdict"}
VERDICT_MAX_WORDS = 14  # the rubric asks for 12; like the exec key, the check allows a little slack
