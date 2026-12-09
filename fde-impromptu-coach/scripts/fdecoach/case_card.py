"""The Case Drill case card and companion draw.io problem-space map for the ten minutes off
camera before the story.

Writes both a local HTML card (`YYYY-MM-DD_Case_card.html`) and a draw.io problem-space diagram
(`YYYY-MM-DD_Case_problem.drawio`). Styled in a distraction-free light theme (`background="#FFFFFF"`,
`grid="0"`, `page="0"`, minimal black `#111111`/`#555555` ink). Claude authors the bespoke diagram
from `references/case_design.md` (`case.diagram_source`), `inspect_diagram_xml()` checks visual/layout
invariants (hidden grid, monochrome palette, zero overlaps, text fit, valid edges, spoiler safety)
with a refinement retry, and `render_diagram()` provides the verified monochrome fallback for offline
runs and Friday personal stories. In phase 3 (cold cases) no diagram is written until recorded.
"""
from __future__ import annotations

import datetime as dt
import html
import logging
import math
import os
import re
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .case import (
    BEATS, DEFAULT_CARRY_FIX, DESIGN_FILE, HEADLINE_BY_SECONDS, HEADLINE_ELITE_SECONDS,
    PHASES, case_metrics, deadline_horizon, is_story, redact, story_beats,
)
from .config import Paths

log = logging.getLogger("fdecoach")

MESSY_HINTS = (
    "disagree", "free text", "late", "missing", "drop", "patchy", "scanned", "screenshot",
    "spreadsheet", "black box", "by hand", "no categories", "wrong", "gap", "paper", "pdf",
    "drift", "never", "unrecorded", "manual", "delay", "unstructured", "mismatch", "inconsistent", "incomplete",
)
ALLOWED_MONOCHROME = {
    "none", "#ffffff", "#fafafa", "#f8f8f8", "#f5f5f5", "#f3f4f6", "#eeeeee", "#e5e5e5", "#d4d4d4",
    "#cccccc", "#999999", "#888888", "#777777", "#666666", "#555555", "#4b5563", "#444444", "#333333",
    "#222222", "#111111", "#000000",
}
REQUIRED_DIAGRAM_IDS = (
    "company", "situation", "constraint", "listener", "ask", "metrics", "your_call",
    "call_headline", "call_clarity", "call_reality", "call_execution", "call_open_loop", "guardrail",
)
CALL_CHILD_IDS = ("call_headline", "call_clarity", "call_reality", "call_execution", "call_open_loop")


def card_path(paths: Paths, session: Dict[str, Any]) -> Path:
    return paths.case / f"{session['date']}_Case_card.html"


def diagram_path(paths: Paths, session: Dict[str, Any]) -> Path:
    return paths.case / f"{session['date']}_Case_problem.drawio"


def _cold_hidden(session: Dict[str, Any]) -> bool:
    return bool(session.get("cold")) and not bool(session.get("recorded"))


def _e(text: Any) -> str:
    return html.escape(str(text if text is not None else ""), quote=True)


def _mmss(seconds: int) -> str:
    return f"{seconds // 60}:{seconds % 60:02d}"


def _box_text(session: Dict[str, Any]) -> str:
    story = int(session["story_seconds"])
    opener = session.get("opener") or {}
    lead = (f"An interview classic opens the session ({int(opener.get('seconds') or 90)} s, to the "
            f"{(opener.get('receiver') or {}).get('role', 'interviewer')}; the question stays hidden until "
            "its slide). Then the story runs " if opener.get("classic") else "The story runs ")
    close = ("and the interviewer's \"Do you have any questions for us?\" (30 s)." if session.get("question_back")
             else "and one question back (30 s).")
    return (f"{lead}{_mmss(story)}"
            + (", with an interruption somewhere between 1:30 and 2:30" if session.get("interrupt_at") else "")
            + f", then three follow-ups of 75 seconds each {close}")


def _carry_fix(session: Dict[str, Any]) -> str:
    return str(session.get("carry_fix") or DEFAULT_CARRY_FIX)


def _cap_first(text: str) -> str:
    return (text[0].upper() + text[1:]) if text and text[0].islower() else text


def _data_clauses(text: Any) -> List[str]:
    """Split `data_reality` into 1-3 readable clauses without losing a word."""
    raw = re.sub(r"\s+", " ", str(text or "")).strip()
    if not raw:
        return ["Data sources and quality not specified."]
    semi = [p.strip(" .") for p in raw.split(";") if p.strip(" .")]
    parts: List[str] = []
    for chunk in semi:
        if len(parts) < 2 and len(chunk.split()) > 14:
            sub = re.split(r",\s+(?:and|but|while)\s+", chunk, maxsplit=1)
            if len(sub) == 2 and all(s.strip(" .") for s in sub):
                parts.extend(s.strip(" .") for s in sub)
                continue
        parts.append(chunk)
    if len(parts) > 3:
        parts = parts[:2] + ["; ".join(parts[2:])]
    out: List[str] = []
    for p in parts:
        p = _cap_first(p)
        out.append(p + "." if p and p[-1] not in ".!?" else p)
    return out


def _is_messy(clause: str) -> bool:
    low = clause.lower()
    return any(h in low for h in MESSY_HINTS)


def _indent_xml(elem: ET.Element, level: int = 0) -> None:
    pad = "\n" + "  " * level
    if len(elem):
        if not elem.text or not elem.text.strip():
            elem.text = pad + "  "
        for child in elem:
            _indent_xml(child, level + 1)
        if not elem[-1].tail or not elem[-1].tail.strip():
            elem[-1].tail = pad
    if level and (not elem.tail or not elem.tail.strip()):
        elem.tail = pad


def _style_map(style: str) -> Dict[str, str]:
    out: Dict[str, str] = {}
    for part in str(style or "").split(";"):
        if "=" in part:
            k, v = part.split("=", 1)
            out[k.strip()] = v.strip()
        elif part.strip():
            out[part.strip()] = "1"
    return out


def _plain_lines(value: str) -> List[str]:
    txt = re.sub(r"(?i)<br\s*/?>", "\n", str(value or "")).replace("&#xa;", "\n")
    txt = re.sub(r"<[^>]+>", "", txt)
    txt = html.unescape(txt)
    return [line.strip() for line in txt.split("\n")]


def inspect_diagram_xml(xml_text: str, session: Dict[str, Any]) -> List[str]:
    """Visual, theme, geometry and spoiler inspection for a Case Drill `.drawio` file."""
    issues: List[str] = []
    try:
        tree = ET.fromstring(str(xml_text or "").strip())
    except ET.ParseError as exc:
        return [f"invalid mxfile XML: {exc}"]
    if tree.tag != "mxfile":
        return ["root element must be <mxfile>"]
    model = tree.find(".//mxGraphModel")
    if model is None:
        return ["missing <mxGraphModel>"]
    if model.attrib.get("grid") != "0":
        issues.append(f"mxGraphModel grid must be '0' (hidden), got {model.attrib.get('grid')!r}")
    if model.attrib.get("background", "").strip().lower() != "#ffffff":
        issues.append(f"mxGraphModel background must be '#FFFFFF' (light theme), got {model.attrib.get('background')!r}")
    if model.attrib.get("shadow", "0") != "0":
        issues.append("mxGraphModel shadow must be '0' for minimal readability")
    page_w = float(model.attrib.get("pageWidth") or 1480)
    page_h = float(model.attrib.get("pageHeight") or 880)

    cells = {el.attrib["id"]: el for el in model.findall(".//mxCell") if "id" in el.attrib}
    for req in REQUIRED_DIAGRAM_IDS:
        if req not in cells:
            issues.append(f"missing required vertex {req!r}")
    data_ids = sorted(k for k in cells if re.match(r"^data_\d+$", k))
    if not 1 <= len(data_ids) <= 4:
        issues.append("diagram needs 1-4 data_N vertices")

    boxes: Dict[str, Tuple[float, float, float, float]] = {}
    for cid, el in cells.items():
        st = _style_map(el.attrib.get("style", ""))
        for color_key in ("fillColor", "strokeColor", "fontColor", "labelBackgroundColor"):
            val = st.get(color_key, "").strip().lower()
            if val and val not in ALLOWED_MONOCHROME:
                issues.append(f"{cid}: {color_key}={st.get(color_key)!r} is not minimal monochrome/light theme")
        if el.attrib.get("vertex") == "1":
            geom = el.find("mxGeometry")
            if geom is None:
                issues.append(f"{cid}: vertex missing mxGeometry")
                continue
            try:
                gx = float(geom.attrib.get("x", 0))
                gy = float(geom.attrib.get("y", 0))
                gw = float(geom.attrib.get("width", 0))
                gh = float(geom.attrib.get("height", 0))
            except ValueError:
                issues.append(f"{cid}: non-numeric geometry")
                continue
            if gw <= 0 or gh <= 0 or gx < 16 or gy < 10 or gx + gw > page_w - 16 or gy + gh > page_h - 10:
                issues.append(f"{cid}: geometry ({gx},{gy},{gw},{gh}) out of page bounds ({page_w}x{page_h})")
            boxes[cid] = (gx, gy, gw, gh)
            fsize = float(st.get("fontSize") or 12)
            if fsize < 11:
                issues.append(f"{cid}: fontSize {fsize} is too small for readability (min 11)")
            if cid != "your_call" and st.get("text") != "1":
                pad_x = float(st.get("spacingLeft") or 8) + float(st.get("spacingRight") or 8)
                pad_y = float(st.get("spacingTop") or 6) + float(st.get("spacingBottom") or 6)
                chars_per_line = max(12.0, (gw - pad_x) / (fsize * 0.53))
                lines = 0
                for para in _plain_lines(el.attrib.get("value", "")):
                    lines += max(1, math.ceil(len(para) / chars_per_line)) if para else 1
                needed_h = lines * (fsize * 1.36) + pad_y
                if needed_h > gh + 8:
                    issues.append(f"{cid}: text needs ~{int(needed_h)}px height, box has {int(gh)}px")
        elif el.attrib.get("edge") == "1":
            src, dst = el.attrib.get("source", ""), el.attrib.get("target", "")
            if src not in cells or dst not in cells:
                issues.append(f"{cid}: edge connects unknown cells ({src!r} -> {dst!r})")

    if "your_call" in boxes:
        yx, yy, yw, yh = boxes["your_call"]
        for child in CALL_CHILD_IDS:
            if child in boxes:
                cx, cy, cw, ch = boxes[child]
                if cx < yx + 6 or cy < yy + 28 or cx + cw > yx + yw - 6 or cy + ch > yy + yh - 6:
                    issues.append(f"{child}: does not fit cleanly inside your_call container")
        for i, a in enumerate(CALL_CHILD_IDS):
            for b in CALL_CHILD_IDS[i + 1:]:
                if a in boxes and b in boxes:
                    ax, ay, aw, ah = boxes[a]
                    bx, by, bw, bh = boxes[b]
                    if ax < bx + bw + 4 and bx < ax + aw + 4 and ay < by + bh + 4 and by < ay + ah + 4:
                        issues.append(f"{a} and {b} overlap or sit too close (<4px)")

    top_cards = [k for k in boxes if k not in CALL_CHILD_IDS and _style_map(cells[k].attrib.get("style", "")).get("text") != "1"]
    for i, a in enumerate(top_cards):
        for b in top_cards[i + 1:]:
            ax, ay, aw, ah = boxes[a]
            bx, by, bw, bh = boxes[b]
            if ax < bx + bw + 10 and bx < ax + aw + 10 and ay < by + bh + 10 and by < ay + ah + 10:
                issues.append(f"{a} and {b} overlap or have <10px breathing room")

    low_xml = xml_text.lower()
    for q in (session.get("follow_ups") or []) + (session.get("spare_follow_ups") or []):
        txt = str((q or {}).get("text") or "").strip().lower()
        if txt and (txt in low_xml or html.escape(txt, quote=True) in low_xml):
            issues.append("spoiler leak: follow-up question appears in diagram XML")
    inter = str(session.get("interruption") or "").strip().lower()
    if inter and (inter in low_xml or html.escape(inter, quote=True) in low_xml):
        issues.append("spoiler leak: interruption line appears in diagram XML")
    opener = str((session.get("opener") or {}).get("text") or "").strip().lower()
    if opener and (opener in low_xml or html.escape(opener, quote=True) in low_xml):
        issues.append("spoiler leak: the opener question appears in diagram XML")
    return issues


def render_diagram(session: Dict[str, Any]) -> str:
    """Build a verified light-theme, minimal-black, grid=0 mxGraph (.drawio) problem-space map."""
    c = session.get("case") or {}
    lst = c.get("listener") or {}
    role = str(lst.get("role") or "Interviewer")
    cares = str(lst.get("cares") or "")
    ph = PHASES[int(session.get("phase", 1))]
    story_mode = is_story(session)
    metrics = case_metrics(c, str(session.get("domain") or ""))
    horizon = deadline_horizon(c)
    fix = _carry_fix(session)
    focus = str(session.get("focus") or "").strip()

    mxfile = ET.Element("mxfile", host="fde-coach")
    diag = ET.SubElement(mxfile, "diagram", id=f"case-{session['date']}", name="Problem Space")
    model = ET.SubElement(
        diag, "mxGraphModel",
        dx="1240", dy="760", grid="0", gridSize="10", guides="1", tooltips="1",
        connect="1", arrows="1", fold="1", page="0", pageScale="1",
        pageWidth="1240", pageHeight="760", background="#FFFFFF", math="0", shadow="0",
    )
    root = ET.SubElement(model, "root")
    ET.SubElement(root, "mxCell", id="0")
    ET.SubElement(root, "mxCell", id="1", parent="0")

    def vertex(cid: str, x: int, y: int, w: int, h: int, value: str, style: str) -> None:
        cell = ET.SubElement(root, "mxCell", id=cid, parent="1", style=style, value=value, vertex="1")
        ET.SubElement(cell, "mxGeometry", x=str(x), y=str(y), width=str(w), height=str(h), **{"as": "geometry"})

    def edge(cid: str, src: str, dst: str, style: str, value: str = "") -> None:
        attrs = {"id": cid, "edge": "1", "parent": "1", "source": src, "target": dst, "style": style}
        if value:
            attrs["value"] = value
        cell = ET.SubElement(root, "mxCell", **attrs)
        ET.SubElement(cell, "mxGeometry", relative="1", **{"as": "geometry"})

    base = "rounded=1;arcSize=6;whiteSpace=wrap;html=1;fontFamily=Helvetica;"
    pad = "spacingLeft=12;spacingRight=12;spacingTop=8;spacingBottom=8;"
    hdr_style = "text;html=1;fontFamily=Helvetica;fontSize=11;fontStyle=1;fontColor=#111111;align=left;verticalAlign=middle;"
    edge_ink = ("edgeStyle=orthogonalEdgeStyle;rounded=1;orthogonalLoop=1;jettySize=auto;"
                "strokeColor=#111111;strokeWidth=1.2;endArrow=blockThin;endFill=1;"
                "fontFamily=Helvetica;fontSize=11;fontColor=#111111;labelBackgroundColor=none;")
    edge_bound_v = ("edgeStyle=orthogonalEdgeStyle;rounded=1;orthogonalLoop=1;jettySize=auto;"
                    "strokeColor=#555555;strokeWidth=1.2;dashed=1;dashPattern=5 4;endArrow=open;endFill=0;"
                    "fontFamily=Helvetica;fontSize=11;fontColor=#444444;labelBackgroundColor=none;"
                    "align=left;spacingLeft=8;")
    edge_bound_h = ("edgeStyle=orthogonalEdgeStyle;rounded=1;orthogonalLoop=1;jettySize=auto;"
                    "strokeColor=#555555;strokeWidth=1.2;dashed=1;dashPattern=5 4;endArrow=open;endFill=0;"
                    "fontFamily=Helvetica;fontSize=11;fontColor=#444444;labelBackgroundColor=none;"
                    "verticalAlign=bottom;labelPosition=center;verticalLabelPosition=top;spacingBottom=4;")

    title = (f"Case Drill · Day {_e(session.get('day_number'))} · {_e(session.get('domain_label'))} · "
             f"Phase {_e(session.get('phase'))} {_e(ph['name'])}")
    vertex("title", 32, 20, 690, 28, title,
           "text;html=1;fontFamily=Helvetica;fontSize=19;fontStyle=1;fontColor=#111111;align=left;verticalAlign=middle;")
    sub = "Problem-space map (as-is): grasp where data breaks, what hurts and who decides before framing your call."
    if session.get("brief"):
        sub += f" Targeting: {_e(session['brief'])}"
    vertex("subtitle", 32, 50, 690, 24, sub,
           "text;html=1;fontFamily=Helvetica;fontSize=12;fontColor=#555555;align=left;verticalAlign=middle;")

    carry_html = f"<b>CARRY TODAY:</b> {_e(fix)}"
    if focus:
        carry_html += f"<br><b>WEEK FOCUS:</b> {_e(focus)}"
    vertex("carry", 740, 18, 468, 58, carry_html,
           base + "fontSize=12;fontColor=#111111;fillColor=#FAFAFA;strokeColor=#111111;strokeWidth=1;align=left;verticalAlign=middle;spacingLeft=12;spacingRight=12;spacingTop=6;spacingBottom=6;")

    # Lane 1 (x=32..336): Data reality & domain metrics
    vertex("lane_data", 32, 94, 304, 20, "1 · DATA REALITY &amp; GAPS", hdr_style)
    clauses = _data_clauses(c.get("data_reality"))
    n_cl = len(clauses)
    box_h = {1: 124, 2: 128, 3: 100}.get(n_cl, 74)
    gap = 14
    for idx, clause in enumerate(clauses, 1):
        cy = 122 + (idx - 1) * (box_h + gap)
        messy = _is_messy(clause)
        tag = "DATA GAP / FRICTION" if messy else f"DATA INPUT {idx}"
        fill = "#FAFAFA" if messy else "#FFFFFF"
        stroke = "strokeColor=#111111;dashed=1;dashPattern=6 4;strokeWidth=1.2;" if messy else "strokeColor=#111111;strokeWidth=1;"
        vertex(f"data_{idx}", 32, cy, 304, box_h,
               f"<b>{tag}</b><br>{_e(clause)}",
               base + f"fontSize=12;fontColor=#111111;fillColor={fill};{stroke}align=left;verticalAlign=middle;" + pad)

    if story_mode:
        metrics_html = ("<b>ANONYMIZATION GUARDRAIL</b><br>"
                        "Name no real client or employer on camera, and alter any identifying figure.")
    elif metrics:
        primary, guards = metrics[0], metrics[1:4]
        guard_line = f"<br><b>Guardrails:</b> {_e(' · '.join(guards))}" if guards else ""
        metrics_html = f"<b>METRICS THAT FIT THIS CASE</b><br><b>Primary:</b> {_e(primary)}{guard_line}"
    else:
        metrics_html = "<b>METRICS TO USE</b><br>One primary outcome + 1-2 guardrails; flag missing denominators."
    vertex("metrics", 32, 468, 304, 116, metrics_html,
           base + "fontSize=12;fontColor=#111111;fillColor=#FAFAFA;strokeColor=#555555;dashed=1;dashPattern=4 4;strokeWidth=1;align=left;verticalAlign=middle;" + pad)

    # Lane 2 (x=390..764): Company, broken state & hard constraint
    vertex("lane_problem", 390, 94, 374, 20, "2 · CURRENT STATE &amp; BUSINESS PAIN", hdr_style)
    comp_title = (f"<b>{_e(c.get('company'))}</b> · anonymized story" if story_mode
                  else f"<b>{_e(c.get('company'))}</b> · fictional company")
    vertex("company", 390, 122, 374, 88,
           f"{comp_title}<br>{_e(c.get('company_profile'))}",
           base + "fontSize=12;fontColor=#111111;fillColor=#FFFFFF;strokeColor=#111111;strokeWidth=1.2;align=left;verticalAlign=middle;" + pad)
    sit_label = "YOUR STORY BRIEF" if story_mode else "WHAT IS BROKEN TODAY"
    vertex("situation", 390, 238, 374, 174,
           f"<b>{sit_label}</b><br>{_e(c.get('situation'))}",
           base + "fontSize=13;fontColor=#111111;fillColor=#FFFFFF;strokeColor=#111111;strokeWidth=2;align=left;verticalAlign=middle;" + pad)
    ckind = str(c.get("constraint_kind") or "constraint").upper()
    vertex("constraint", 390, 452, 374, 132,
           f"<b>HARD CONSTRAINT · {_e(ckind)}</b><br>{_e(c.get('constraint'))}",
           base + "fontSize=12;fontColor=#111111;fillColor=#FAFAFA;strokeColor=#111111;dashed=1;dashPattern=6 4;strokeWidth=1.5;align=left;verticalAlign=middle;" + pad)

    # Lane 3 (x=848..1208): Listener, the ask & blank Your Call canvas
    vertex("lane_call", 848, 94, 360, 20, "3 · WHO DECIDES &amp; YOUR CALL", hdr_style)
    vertex("listener", 848, 122, 360, 88,
           f"<b>LISTENER · {_e(role)}</b><br>Goal right now: {_e(cares)}",
           base + "fontSize=12;fontColor=#111111;fillColor=#FFFFFF;strokeColor=#111111;strokeWidth=1.2;align=left;verticalAlign=middle;" + pad)
    vertex("ask", 848, 238, 360, 86,
           f"<b>THE ASK</b><br>{_e(c.get('ask'))}",
           base + "fontSize=12;fontColor=#111111;fillColor=#FAFAFA;strokeColor=#111111;strokeWidth=1.8;align=left;verticalAlign=middle;" + pad)

    vertex("your_call", 848, 350, 360, 382,
           "<b>YOUR CALL · JOT KEYWORDS (NEVER A SCRIPT)</b>",
           base + "fontSize=11;fontColor=#111111;fillColor=#FAFAFA;strokeColor=#111111;dashed=1;dashPattern=6 4;strokeWidth=1.2;align=left;verticalAlign=top;spacingTop=10;spacingLeft=14;spacingRight=14;")
    slice_lbl = f"{horizon} milestone" if horizon else "first milestone"
    call_cards = (
        ("call_headline", 384, 58, f"1-2 · Hook &amp; Headline (by 0:{HEADLINE_BY_SECONDS:02d})",
         "[ tension + recommendation + outcome ]"),
        ("call_clarity", 450, 62, "3-4 · Clarity &amp; Alignment",
         "[ decision · 1 metric · 2-3 unknowns · trade-off ]"),
        ("call_reality", 520, 66, "5 · Reality (Defer Until Decision Clear)",
         "[ messy-data guardrails · evals · 2 failure modes ]"),
        ("call_execution", 594, 64, "6 · Execution (Scope &amp; Honest Math)",
         f"[ {slice_lbl} · value vs cost (flag gaps) ]"),
        ("call_open_loop", 666, 54, "7 · Open Loop", f"[ real choice to hand back to {_e(role)} ]"),
    )
    for cid, cy, ch, head, prompt in call_cards:
        vertex(cid, 862, cy, 332, ch,
               f"<b>{head}</b><br><font color=\"#555555\">{prompt}</font>",
               base + "fontSize=11;fontColor=#111111;fillColor=#FFFFFF;strokeColor=#D4D4D4;strokeWidth=1;align=left;verticalAlign=middle;spacingLeft=10;spacingRight=10;spacingTop=5;spacingBottom=5;")

    # Footer across Lanes 1 & 2 (x=32..764, y=608..732)
    vertex("guardrail", 32, 608, 732, 124,
           f"<b>ON CAMERA</b> · {_e(_box_text(session))}<br>"
           "• Prep order: lock the decision, 1 metric &amp; key unknowns first; scope the first milestone to the deadline before architecture.<br>"
           "• Do not parrot these boxes or invent missing baselines: state assumptions and data gaps out loud.",
           base + "fontSize=12;fontColor=#333333;fillColor=#FAFAFA;strokeColor=#D4D4D4;strokeWidth=1;align=left;verticalAlign=middle;" + pad)

    # Clean orthogonal connectors with non-colliding pins
    entry_ys = {1: (0.5,), 2: (0.28, 0.72), 3: (0.2, 0.5, 0.8)}.get(n_cl, tuple((i + 1) / (n_cl + 1) for i in range(n_cl)))
    for idx, ey in enumerate(entry_ys, 1):
        edge(f"edge_data_{idx}", f"data_{idx}", "situation",
             edge_ink + f"exitX=1;exitY=0.5;exitDx=0;exitDy=0;entryX=0;entryY={ey:.2f};entryDx=0;entryDy=0;")
    edge("edge_company", "company", "situation",
         edge_ink + "exitX=0.5;exitY=1;exitDx=0;exitDy=0;entryX=0.5;entryY=0;entryDx=0;entryDy=0;")
    edge("edge_constraint_problem", "constraint", "situation",
         edge_bound_v + "exitX=0.5;exitY=0;exitDx=0;exitDy=0;entryX=0.5;entryY=1;entryDx=0;entryDy=0;", "bounds")
    edge("edge_problem_ask", "situation", "ask",
         edge_ink + "exitX=1;exitY=0.247;exitDx=0;exitDy=0;entryX=0;entryY=0.5;entryDx=0;entryDy=0;")
    edge("edge_listener_ask", "listener", "ask",
         edge_ink + "exitX=0.5;exitY=1;exitDx=0;exitDy=0;entryX=0.5;entryY=0;entryDx=0;entryDy=0;")
    edge("edge_ask_call", "ask", "your_call",
         edge_ink + "exitX=0.5;exitY=1;exitDx=0;exitDy=0;entryX=0.5;entryY=0;entryDx=0;entryDy=0;")
    edge("edge_constraint_call", "constraint", "your_call",
         edge_bound_h + "exitX=1;exitY=0.5;exitDx=0;exitDy=0;entryX=0;entryY=0.440;entryDx=0;entryDy=0;", "must respect")

    _indent_xml(mxfile)
    return ET.tostring(mxfile, encoding="unicode") + "\n"


def diagram_rubric_text() -> str:
    """The draw.io problem-map rubric: the part of case_design.md between its two markers."""
    text = DESIGN_FILE.read_text(encoding="utf-8")
    start, end = "<!-- case-diagram-rubric:start -->", "<!-- case-diagram-rubric:end -->"
    if start in text and end in text:
        return text.split(start, 1)[1].split(end, 1)[0].strip()
    return text


def build_diagram_prompt(session: Dict[str, Any], cfg: Dict[str, Any], feedback: Sequence[str] = ()) -> str:
    c = session.get("case") or {}
    lst = c.get("listener") or {}
    names = (cfg.get("case") or {}).get("private_names") or []
    ph = PHASES[int(session.get("phase", 1))]
    metrics = case_metrics(c, str(session.get("domain") or ""))
    fb = ""
    if feedback:
        fb = ("\n\nYour previous attempt failed visual/layout inspection; refine the diagram to fix every item:\n"
              + "\n".join(f"- {f}" for f in feedback))
    seed = render_diagram(session)
    return (
        "You are authoring today's Case Drill problem-space `.drawio` diagram for a learner preparing for "
        f"{cfg.get('role', 'Forward Deployed Engineer')} interviews. Do not use any tools. Do not ask questions. "
        "Reply with the JSON object only.\n\n"
        f"# Case diagram rubric\n\n{diagram_rubric_text()}\n\n"
        f"# Today's case ({session['date']})\n\n"
        f"- Day: {session.get('day_number')} · Phase {session.get('phase')} ({ph['name']})\n"
        f"- Domain: {session.get('domain_label')}; metrics: {', '.join(metrics) or '-'}\n"
        f"- Company (fictional): {redact(str(c.get('company', '')), names)} — {redact(str(c.get('company_profile', '')), names)}\n"
        f"- Situation: {redact(str(c.get('situation', '')), names)}\n"
        f"- Data reality: {redact(str(c.get('data_reality', '')), names)}\n"
        f"- Hard constraint ({c.get('constraint_kind')}): {redact(str(c.get('constraint', '')), names)}\n"
        f"- Listener: {redact(str(lst.get('role', '')), names)} (goal: {redact(str(lst.get('cares', '')), names)})\n"
        f"- Ask: {redact(str(c.get('ask', '')), names)}\n"
        f"- Carry today: {redact(_carry_fix(session), names)}\n"
        f"- Time box: {_box_text(session)}\n\n"
        "# Verified baseline geometry (you may sharpen wording/clauses while keeping IDs, light theme, minimal black ink and grid=0)\n\n"
        f"```xml\n{seed.strip()}\n```{fb}\n\n"
        "Visually inspect every bounding box, line wrap and orthogonal connector before replying. "
        "Return only the JSON object described in the Diagram output schema section."
    )


def generate_diagram_with_claude(session: Dict[str, Any], cfg: Dict[str, Any], paths: Paths) -> Tuple[Optional[str], List[str]]:
    """Ask Claude to author and self-inspect the `.drawio` XML, then run `inspect_diagram_xml` and refine if needed."""
    from .questions import _wait_for_network, call_claude, extract_json_object, resolve_claude
    if is_story(session) or not resolve_claude(cfg):
        return None, []
    if os.environ.get("FDE_COACH_SKIP_NETWORK_WAIT") != "1" and not _wait_for_network():
        return None, ["network unavailable"]
    feedback: List[str] = []
    for attempt in (1, 2):
        try:
            data = extract_json_object(call_claude(build_diagram_prompt(session, cfg, feedback), cfg, paths))
        except Exception as exc:  # noqa: BLE001 - offline or CLI error falls back cleanly to verified template
            log.warning("case diagram generation attempt %d failed: %s", attempt, exc)
            feedback = [f"attempt {attempt}: {exc}"]
            if isinstance(exc, (FileNotFoundError, subprocess.TimeoutExpired)) or "cloudflare_error" in str(exc):
                break
            continue
        xml_text = str(data.get("xml") or "").strip()
        inspection = str(data.get("inspection") or "").strip()
        feedback = inspect_diagram_xml(xml_text, session)
        if not inspection:
            feedback.append("missing `inspection` summary confirming visual and layout verification")
        if not feedback:
            return xml_text + "\n", []
        log.info("case diagram attempt %d failed inspection: %s", attempt, "; ".join(feedback))
    return None, feedback


def render_diagram_preview_html(xml_text: str) -> str:
    """1:1 standalone HTML/SVG visual preview of an `<mxfile>` diagram for browser visual inspection."""
    tree = ET.fromstring(xml_text.strip())
    model = tree.find(".//mxGraphModel")
    assert model is not None
    pw = int(float(model.attrib.get("pageWidth") or 1480))
    ph = int(float(model.attrib.get("pageHeight") or 880))
    bg = model.attrib.get("background") or "#FFFFFF"
    cells = {el.attrib["id"]: el for el in model.findall(".//mxCell") if "id" in el.attrib}
    boxes: Dict[str, Tuple[float, float, float, float]] = {}
    divs: List[str] = []
    for cid, el in cells.items():
        if el.attrib.get("vertex") != "1":
            continue
        geom = el.find("mxGeometry")
        if geom is None:
            continue
        gx, gy = float(geom.attrib.get("x", 0)), float(geom.attrib.get("y", 0))
        gw, gh = float(geom.attrib.get("width", 0)), float(geom.attrib.get("height", 0))
        boxes[cid] = (gx, gy, gw, gh)
        st = _style_map(el.attrib.get("style", ""))
        is_text = st.get("text") == "1"
        fill = "transparent" if is_text or st.get("fillColor") == "none" else st.get("fillColor", "#FFFFFF")
        stroke = "none" if is_text or st.get("strokeColor") == "none" else st.get("strokeColor", "#111111")
        sw = float(st.get("strokeWidth") or 1)
        bstyle = "dashed" if st.get("dashed") == "1" else "solid"
        fsize = float(st.get("fontSize") or 12)
        fweight = "700" if st.get("fontStyle") == "1" else "400"
        fcolor = st.get("fontColor", "#111111")
        va = st.get("verticalAlign", "middle")
        justify = "flex-start" if va == "top" else ("flex-end" if va == "bottom" else "center")
        pl, pr = float(st.get("spacingLeft") or (0 if is_text else 10)), float(st.get("spacingRight") or (0 if is_text else 10))
        pt, pb = float(st.get("spacingTop") or 0), float(st.get("spacingBottom") or 0)
        radius = "8px" if st.get("rounded") == "1" and not is_text else "0"
        border = "none" if stroke == "none" else f"{sw}px {bstyle} {stroke}"
        val = el.attrib.get("value", "")
        divs.append(
            f'<div id="{_e(cid)}" style="position:absolute;left:{gx}px;top:{gy}px;width:{gw}px;height:{gh}px;'
            f'box-sizing:border-box;background:{_e(fill)};border:{_e(border)};border-radius:{radius};'
            f'padding:{pt}px {pr}px {pb}px {pl}px;display:flex;flex-direction:column;justify-content:{justify};'
            f'font:{fweight} {fsize}px/1.38 Helvetica,Arial,sans-serif;color:{_e(fcolor)};overflow:hidden;">'
            f'<div>{val}</div></div>'
        )
    svg_els: List[str] = [
        '<defs>'
        '<marker id="arr-solid" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        '<path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="#111111"/></marker>'
        '<marker id="arr-open" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        '<path d="M 1 1.5 L 9 5 L 1 8.5" fill="none" stroke="#555555" stroke-width="1.5"/></marker>'
        '</defs>'
    ]
    for cid, el in cells.items():
        if el.attrib.get("edge") != "1":
            continue
        src, dst = el.attrib.get("source", ""), el.attrib.get("target", "")
        if src not in boxes or dst not in boxes:
            continue
        sx, sy, sw_b, sh_b = boxes[src]
        tx, ty, tw_b, th_b = boxes[dst]
        st = _style_map(el.attrib.get("style", ""))
        ex, ey = float(st.get("exitX", 0.5)), float(st.get("exitY", 0.5))
        nx, ny = float(st.get("entryX", 0.5)), float(st.get("entryY", 0.5))
        x1, y1 = sx + ex * sw_b, sy + ey * sh_b
        x2, y2 = tx + nx * tw_b, ty + ny * th_b
        if abs(x1 - x2) < 1 or abs(y1 - y2) < 1:
            pts = f"{x1:.1f},{y1:.1f} {x2:.1f},{y2:.1f}"
        elif ex in (0.0, 1.0):
            mx = (x1 + x2) / 2.0
            pts = f"{x1:.1f},{y1:.1f} {mx:.1f},{y1:.1f} {mx:.1f},{y2:.1f} {x2:.1f},{y2:.1f}"
        else:
            my = (y1 + y2) / 2.0
            pts = f"{x1:.1f},{y1:.1f} {x1:.1f},{my:.1f} {x2:.1f},{my:.1f} {x2:.1f},{y2:.1f}"
        stroke = st.get("strokeColor", "#111111")
        dash = ' stroke-dasharray="5,4"' if st.get("dashed") == "1" else ""
        marker = "url(#arr-open)" if st.get("endArrow") == "open" else "url(#arr-solid)"
        svg_els.append(f'<polyline points="{pts}" fill="none" stroke="{_e(stroke)}" stroke-width="1.3"{dash} marker-end="{marker}"/>')
        lbl = el.attrib.get("value", "").strip()
        if lbl:
            lx, ly = (x1 + x2) / 2.0, (y1 + y2) / 2.0
            if st.get("verticalLabelPosition") == "top":
                svg_els.append(f'<text x="{lx:.1f}" y="{ly - 6:.1f}" text-anchor="middle" font-family="Helvetica,Arial,sans-serif" font-size="11" fill="#444444">{_e(lbl)}</text>')
            elif st.get("align") == "left":
                svg_els.append(f'<text x="{lx + 8:.1f}" y="{ly + 4:.1f}" text-anchor="start" font-family="Helvetica,Arial,sans-serif" font-size="11" fill="#444444">{_e(lbl)}</text>')
            else:
                bw = max(44, len(lbl) * 6.5 + 10)
                svg_els.append(f'<rect x="{lx - bw / 2:.1f}" y="{ly - 9:.1f}" width="{bw:.1f}" height="18" rx="3" fill="#FFFFFF"/>')
                svg_els.append(f'<text x="{lx:.1f}" y="{ly + 4:.1f}" text-anchor="middle" font-family="Helvetica,Arial,sans-serif" font-size="11" fill="#333333">{_e(lbl)}</text>')
    return (
        f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>draw.io Visual Inspection Preview</title>'
        f'<style>html,body{{margin:0;padding:0;background:#FFFFFF;}}#stage{{transform-origin:top left;}}</style>'
        f'<script>window.addEventListener("DOMContentLoaded",function(){{var s=document.getElementById("stage");'
        f'var k=Math.min(1,(window.innerWidth-8)/{pw});if(k<1)s.style.zoom=k;}});</script></head><body>'
        f'<div id="stage" style="position:relative;width:{pw}px;height:{ph}px;background:{_e(bg)};">'
        + "".join(divs)
        + f'<svg width="{pw}" height="{ph}" style="position:absolute;left:0;top:0;pointer-events:none;">'
        + "".join(svg_els)
        + "</svg></div></body></html>\n"
    )


def _spine(session: Dict[str, Any]) -> str:
    story_secs = int(session.get("story_seconds") or 300)
    beats = story_beats(story_secs, None if _cold_hidden(session) else session.get("case"))
    rows = "".join(f"<tr><td><b>{i} · {_e(name)}</b></td><td>{secs} s</td><td>{_e(what)}</td></tr>"
                   for i, (_, name, secs, what) in enumerate(beats, 1))
    return (f'<table class="spine"><tr><th>Beat</th><th>Budget ({_mmss(story_secs)})</th><th>What you say</th></tr>{rows}</table>'
            f'<p class="hint">All seven beats total <b>{_mmss(sum(s for _, _, s, _ in beats))}</b> '
            f'(beats 3 to 6 are CARE: Clarity, Alignment, Reality, Execution). '
            f'Start your headline by <b>0:{HEADLINE_BY_SECONDS:02d}</b> (<b>0:{HEADLINE_ELITE_SECONDS:02d}</b> for top-1%).</p>')


def render(session: Dict[str, Any]) -> str:
    c = session.get("case") or {}
    lst = c.get("listener") or {}
    ph = PHASES[int(session.get("phase", 1))]
    date = dt.date.fromisoformat(session["date"])
    metrics = case_metrics(c, str(session.get("domain") or ""))
    horizon = deadline_horizon(c)
    fix = _carry_fix(session)
    focus = f'<div class="card"><b>This week\'s focus:</b> {_e(session["focus"])}</div>' if session.get("focus") else ""
    box = _box_text(session)
    diag_name = f"{session['date']}_Case_problem.drawio"
    map_box = ""
    if _cold_hidden(session):
        brief = ('<div class="card cold"><b>Cold case.</b> The brief appears on its slide, on camera, with two '
                 'minutes to prepare. Warm up with the spine below; nothing to read until then.</div>')
    elif is_story(session):
        brief = (f'<div class="card"><div class="label">Your story</div><p class="big">{_e(c.get("situation"))}</p>'
                 f'<p>{_e(c.get("data_reality"))}</p><p><b>Constraint:</b> {_e(c.get("constraint"))}</p>'
                 f'<p><b>Listener:</b> {_e(lst.get("role"))}. Their goal: {_e(lst.get("cares"))}.</p></div>')
        map_box = (f'<div class="card map"><b>Problem-space map (draw.io):</b> '
                   f'<a href="{_e(diag_name)}">{_e(diag_name)}</a>'
                   '<div class="hint">Open in draw.io or VS Code (<code>fde-coach case prep --diagram</code>) '
                   'to map your context, constraint and blank <i>Your Call</i> beats before speaking.</div></div>')
    else:
        metric_hint = ""
        if metrics:
            primary, guards = metrics[0], metrics[1:4]
            guard_txt = f"; <b>guardrails:</b> {_e(', '.join(guards))}" if guards else ""
            metric_hint = (f'<p class="hint"><b>Metrics that fit this case</b>: <b>primary outcome:</b> '
                           f'{_e(primary)}{guard_txt}. Pick one primary success metric; call out missing '
                           'denominators instead of inventing numbers.</p>')
        brief = (
            f'<div class="card"><div class="label">The company (fictional)</div>'
            f'<p class="big"><b>{_e(c.get("company"))}</b>: {_e(c.get("company_profile"))}</p>'
            f'<p><b>Situation.</b> {_e(c.get("situation"))}</p>'
            f'<p><b>Data reality.</b> {_e(c.get("data_reality"))}</p>'
            f'<p><b>Hard constraint ({_e(c.get("constraint_kind"))}).</b> {_e(c.get("constraint"))}</p>'
            f'<p><b>Listener.</b> {_e(lst.get("role"))}. Their goal: {_e(lst.get("cares"))}.</p>'
            f'<p class="ask"><b>The ask.</b> {_e(c.get("ask"))}</p></div>'
            + metric_hint)
        map_box = (f'<div class="card map"><b>Problem-space map (draw.io):</b> '
                   f'<a href="{_e(diag_name)}">{_e(diag_name)}</a>'
                   '<div class="hint">Open in draw.io or VS Code (<code>fde-coach case prep --diagram</code>) '
                   'to see the messy data, broken workflow, hard constraint and blank <i>Your Call</i> canvas '
                   'at a glance before you speak.</div></div>')
    brief_note = (f'<p class="hint">Targeting: {_e(session["brief"])}</p>' if session.get("brief") else "")
    milestone_ph = f"{horizon} milestone" if horizon and not _cold_hidden(session) else "First milestone (scoped to deadline)"
    prep_focus = (
        '<div class="card"><b>Prep focus (in order):</b> 1) name the business decision and one primary success '
        'measure; 2) list the 2-3 unknowns that could change your recommendation; 3) scope the first '
        'decision-ready milestone to the deadline. Defer detailed architecture until those three are clear.</div>'
    )
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Case Drill · Day {_e(session.get('day_number'))} · {_e(session.get('domain_label'))}</title>
<style>
  body {{ font: 17px/1.5 -apple-system, "Segoe UI", Calibri, sans-serif; color: #0B2545; margin: 0; background: #F1F6FD; }}
  main {{ max-width: 900px; margin: 0 auto; padding: 32px 24px 64px; }}
  .label {{ color: #1F5FBF; font-weight: 700; letter-spacing: .12em; font-size: 13px; text-transform: uppercase; }}
  h1 {{ font-size: 34px; margin: 6px 0 2px; }} h2 {{ font-size: 20px; margin: 28px 0 8px; }}
  .sub {{ color: #5B6B7F; }} .card {{ background: #fff; border-radius: 10px; padding: 18px 22px; margin: 14px 0; }}
  .big {{ font-size: 20px; }} .ask {{ font-size: 19px; }} .cold, .map {{ border-left: 4px solid #1F5FBF; }}
  .map a {{ color: #1F5FBF; font-weight: 600; text-decoration: none; }} .map a:hover {{ text-decoration: underline; }}
  .fix {{ background: #DCE7F7; border-radius: 10px; padding: 14px 18px; margin: 14px 0; }}
  .hint {{ color: #5B6B7F; font-size: 15px; }}
  table.spine {{ width: 100%; border-collapse: collapse; background: #fff; border-radius: 10px; overflow: hidden; }}
  .spine th, .spine td {{ text-align: left; padding: 8px 12px; border-top: 1px solid #DCE7F7; vertical-align: top; }}
  .spine th {{ background: #DCE7F7; font-size: 14px; }}
  .spine th:nth-child(1), .spine td:nth-child(1), .spine th:nth-child(2), .spine td:nth-child(2) {{ white-space: nowrap; }}
  textarea {{ width: 100%; min-height: 150px; font: inherit; padding: 10px; border: 1px solid #DCE7F7; border-radius: 8px; box-sizing: border-box; }}
  code {{ background: #DCE7F7; padding: 1px 6px; border-radius: 4px; font-size: 14px; }}
  footer {{ color: #8A98A9; font-size: 13px; margin-top: 36px; }}
</style></head>
<body><main>
<div class="label">Case Drill · Day {_e(session.get('day_number'))} · Phase {_e(session.get('phase'))} {_e(ph['name'])}</div>
<h1>{_e(session.get('domain_label'))}</h1>
<div class="sub">{_e(date.strftime('%A %d %B %Y'))} · about 10 minutes to prepare, off camera</div>
<div class="fix"><b>Carry today:</b> {_e(fix)}</div>
{focus}
<h2>1 · The case</h2>
{brief}{map_box}{brief_note}
<h2>2 · The time box</h2>
<p>{_e(box)} Start your recommendation by <b>0:{HEADLINE_BY_SECONDS:02d}</b> (<b>0:{HEADLINE_ELITE_SECONDS:02d}</b> for top-1%).
The follow-ups stay hidden until their slides: one from the listener's seat, one technical skeptic, one on people or the domain.</p>
<h2>3 · The story spine</h2>
{prep_focus}
{_spine(session)}
<h2>4 · Your notes</h2>
<textarea id="notes" placeholder="Decision &amp; 1 metric: ...&#10;Headline (by 0:{HEADLINE_BY_SECONDS:02d}): ...&#10;2-3 unknowns that could change the call: ...&#10;{_e(milestone_ph)} &amp; honest value math (flag missing data): ..."></textarea>
<p class="hint">Kept in this browser only. Five keywords beat a script.</p>
<h2>5 · Then record</h2>
<p>Start with <code>fde-coach case session</code>, or type <code>/case</code> in GitHub Copilot or Claude Code.</p>
<footer>Every company here is fictional. Never name a real client or your employer on camera.</footer>
</main>
<script>
try {{
  var box = document.getElementById("notes"), key = "fde-case-notes-{_e(session['date'])}";
  box.value = localStorage.getItem(key) || "";
  box.addEventListener("input", function () {{ try {{ localStorage.setItem(key, box.value); }} catch (e) {{}} }});
}} catch (e) {{}}
</script>
</body></html>
"""


def write_diagram(paths: Paths, session: Dict[str, Any], cfg: Optional[Dict[str, Any]] = None,
                  force: bool = False) -> Optional[Path]:
    out = diagram_path(paths, session)
    if _cold_hidden(session):
        if out.exists():
            out.unlink()
        return None
    if out.exists() and not force:
        return out
    src = str(((cfg or {}).get("case") or {}).get("diagram_source", "auto")).lower()
    xml_text: Optional[str] = None
    if cfg is not None and src in ("auto", "claude") and not is_story(session):
        xml_text, _ = generate_diagram_with_claude(session, cfg, paths)
    if xml_text is None:
        xml_text = render_diagram(session)
        errs = inspect_diagram_xml(xml_text, session)
        if errs:
            log.warning("fallback diagram reported inspection warnings: %s", "; ".join(errs))
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name("." + out.name + ".tmp")
    tmp.write_text(xml_text, encoding="utf-8")
    tmp.replace(out)
    return out


def write(paths: Paths, session: Dict[str, Any], cfg: Optional[Dict[str, Any]] = None,
          force_diagram: bool = False) -> Path:
    out = card_path(paths, session)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name("." + out.name + ".tmp")
    tmp.write_text(render(session), encoding="utf-8")
    tmp.replace(out)
    write_diagram(paths, session, cfg=cfg, force=force_diagram)
    return out
