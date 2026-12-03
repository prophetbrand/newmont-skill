#!/usr/bin/env python3
"""Adversarial review of a deck built with newmont_deck.py: the objections a demanding reviewer would raise about
how the slides *look*, which check_deck.py (brand and template compliance) does not cover.
Usage: python3 critique_deck.py deck.pptx [--json findings.json]
Findings, each with a severity, a slide, what is wrong and what to do:
  HIGH    text that will overflow its placeholder; a table that runs past its box; a title likely to run past two lines;
          a free shape that reaches into the logo's zone (top right)
  MEDIUM  a sparse slide (little of the content area used); a table filling under half its box; text that nearly
          fills its box; a table label wrapping past two lines; a chart with more than eight categories
  LOW     a figure repeated on more than one slide; a lead-in or header left empty while the layout has one; a panel
          whose first line has the same weight as its body
Exit code 2 when any HIGH finding remains, else 0. Every finding is answered before delivery: fixed, or the reason
it stands is given in the reply (see SKILL.md, "Adversarial review"). Estimates assume the theme's Open Sans metrics
(0.5 em average glyph width, 1.2 line height); they flag, a render decides."""
import argparse, json, re, sys
from pptx import Presentation
from pptx.util import Emu

sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import catalog_layouts

FURNITURE = {"DATE", "FOOTER", "SLIDE_NUMBER"}
PT = 12700
TOP_PT, BOTTOM_PT = 100, 505  # content area of a 960 x 540 slide: below the title band, above the footer band
LOGO_LEFT_PT, LOGO_BOTTOM_PT = 772, 95  # the N logo's clear zone, top right: the title placeholder ends at 772 pt
GLYPH_W, LINE_H = 0.5, 1.2


def pt(emu):
    return (emu or 0) / PT


def _run_size(shape, fallback):
    for p in shape.text_frame.paragraphs:
        for r in p.runs:
            if r.font.size:
                return r.font.size.pt
    return fallback


def _lines(text, width_pt, size):
    """Lines a block of text needs at `size` in a box `width_pt` wide, paragraph by paragraph."""
    chars_per_line = max(1, int(width_pt / (GLYPH_W * size)))
    return sum(max(1, -(-len(p) // chars_per_line)) for p in text.split("\n"))


def _layout_info(slide):
    return {p.placeholder_format.idx: catalog_layouts.placeholder_info(p) for p in slide.slide_layout.placeholders}


def _ph_idx(shape):
    m = shape._element.xpath(".//p:nvPr/p:ph/@idx")
    return int(m[0]) if m else (0 if shape._element.xpath(".//p:nvPr/p:ph") else None)


def critique(path):
    prs = Presentation(path)
    findings, figures = [], {}
    for n, slide in enumerate(prs.slides, 1):
        lay = slide.slide_layout.name
        info = _layout_info(slide)
        covered = 0.0
        filled_idx = set()

        def add(sev, what, fix):
            findings.append({"severity": sev, "slide": n, "layout": lay, "finding": what, "fix": fix})

        for sh in slide.shapes:
            idx = _ph_idx(sh)
            li = info.get(idx, {}) if idx is not None else {}
            kind = li.get("type") or ("TABLE" if sh.has_table else "CHART" if sh.has_chart else "SHAPE")
            if kind in FURNITURE:
                continue
            if idx is not None:
                filled_idx.add(idx)
            left, top, w, h = pt(sh.left), pt(sh.top), pt(sh.width), pt(sh.height)
            used_h = h
            if sh.has_table:
                rows = sh.table.rows
                used_h = sum(pt(r.height) for r in rows)
                col_w = pt(sh.table.columns[0].width)
                box_h = li.get("height") or h
                widths = [pt(c.width) for c in sh.table.columns]
                size_e = next((r.font.size.pt for row in rows for c in row.cells for p in c.text_frame.paragraphs
                               for r in p.runs if r.font.size), 8)
                est = sum(max(pt(row.height), max(_lines(c.text, widths[i] - 8, size_e) for i, c in enumerate(row.cells))
                              * size_e * LINE_H + 7.4) for row in rows)
                if est > box_h * 1.05:
                    add("HIGH", "table '%s' runs to about %d pt in a %d pt box (%d rows)" % (sh.name, est, box_h, len(rows)),
                        "cut rows, split the table over two slides of the same layout, or shorten wrapping cells")
                size_t = next((r.font.size.pt for row in rows for c in row.cells for p in c.text_frame.paragraphs
                               for r in p.runs if r.font.size), 8)
                wrapped = [r.cells[0].text for r in rows if r.cells[0].text.strip()
                           and _lines(r.cells[0].text, col_w - 8, size_t) > 2]
                if wrapped:
                    add("MEDIUM", "table '%s': %d label(s) wrap past two lines, e.g. %r" % (
                        sh.name, len(wrapped), wrapped[0][:40]),
                        "shorten the label, pass col_widths with a wider first column, or move the unit to the header")
                box_h = li.get("height") or h
                if len(rows) > 1 and box_h and used_h < 0.5 * box_h:
                    add("MEDIUM", "table '%s' fills %d%% of its %d pt box (%d rows)" % (
                        sh.name, 100 * used_h / box_h, box_h, len(rows)),
                        "the kit grows rows into the box at 8 to 12 pt (never larger type): add the rows the content "
                        "supports, or move the content to a layout with a smaller table box")
                for r in rows:
                    for c in r.cells:
                        for f in re.findall(r"(?<![\w.])[$€£]?\d{1,3}(?:,\d{3})+(?:\.\d+)?|(?<![\w.])\d+\.\d+", c.text):
                            figures.setdefault(f, set()).add(n)
            elif sh.has_chart:
                cats = list(sh.chart.plots[0].categories) if sh.chart.plots else []
                if len(cats) > 8:
                    add("MEDIUM", "chart '%s' has %d categories" % (sh.name, len(cats)),
                        "cut to the eight that matter or split the series across two charts")
            elif sh.has_text_frame and kind not in ("TITLE", "CENTER_TITLE"):
                text = sh.text_frame.text.strip()
                if text:
                    base = li.get("size") or 14  # unset sizes inherit the masters' 14 pt body, 12 pt from level 3
                    size, lines, need = base, 0, 0.0
                    for p in sh.text_frame.paragraphs:  # paragraph by paragraph: sizes and bullet indents differ
                        if not p.text.strip():
                            continue
                        ps = next((r.font.size.pt for r in p.runs if r.font.size), 12 if p.level >= 3 else base)
                        pl = _lines(p.text, w - (30 if p.level >= 2 else 10), ps)  # bullets indent their text
                        lines, need, size = lines + pl, need + pl * ps * LINE_H + 5, max(size, ps)
                    need -= 5
                    if need > h:
                        add("HIGH", "text in '%s' needs about %d lines (%d pt) in a %d pt box" % (
                            sh.name, lines, need, h),
                            "shorten it or split it onto a second slide of the same layout; never shrink the type")
                    elif need > h * 0.9 and h >= 40 and lines >= 2 and not re.search(r"cover|thank you", lay, re.I):
                        add("MEDIUM", "text in '%s' nearly fills its box (%d of %d pt): one longer word wraps it out" % (
                            sh.name, need, h), "cut a line or a few words")
                    paras = [p for p in sh.text_frame.paragraphs if p.text.strip()]
                    if len(paras) > 1 and kind in ("BODY", "OBJECT") and re.search(r"Column|Panels|Comparison", lay) \
                            and all((p.runs[0].font.bold if p.runs else None) ==
                                    (paras[0].runs[0].font.bold if paras[0].runs else None) for p in paras[1:]):
                        add("LOW", "panel '%s': its first line carries the same weight as its body" % sh.name,
                            "give the panel a head: a (text, 0) first item in the column list is set bold by the kit")
                    used_h = min(h, need)
                    for f in re.findall(r"(?<![\w.])[$€£]?\d{1,3}(?:,\d{3})+(?:\.\d+)?|(?<![\w.])\d+\.\d+", text):
                        figures.setdefault(f, set()).add(n)
            elif sh.has_text_frame:
                text = sh.text_frame.text.strip()
                size = _run_size(sh, li.get("size") or 28)
                lines = _lines(text, w - 10, size)
                if lines > 2:
                    add("HIGH", "title runs to about %d lines: %r" % (lines, text[:70]),
                        "rewrite it under about %d characters" % int(2 * (w - 10) / (GLYPH_W * size)))
            if idx is None and left + w > LOGO_LEFT_PT and top < LOGO_BOTTOM_PT:
                add("HIGH", "'%s' reaches into the logo zone (right of %d pt, above %d pt)" % (sh.name, LOGO_LEFT_PT, LOGO_BOTTOM_PT),
                    "keep free text and shapes inside the title placeholder's width; nothing sits beside or under the N")
            if top < BOTTOM_PT and top + used_h > TOP_PT:
                covered += w * max(0.0, min(top + used_h, BOTTOM_PT) - max(top, TOP_PT))
        content_types = {"BODY", "OBJECT", "TABLE", "CHART", "PICTURE"}
        framing = re.search(r"cover|thank you|divider|q&a|statement|agenda|purpose|panels|column", lay, re.I) or \
            any(sh.name.startswith("pattern:") for sh in slide.shapes)  # kit patterns set their own whitespace
        if any(i.get("type") in content_types for i in info.values()) and not framing:
            ratio = covered / (960 * (BOTTOM_PT - TOP_PT))
            if ratio < 0.35:
                add("MEDIUM", "sparse slide: about %d%% of the content area is used" % (100 * ratio),
                    "give the content room (bigger table type, the layout's other panels) or merge this slide "
                    "with its neighbour on one layout; a half-empty slide reads as unfinished")
        src_idx = {i for i, v in info.items() if str(v.get("name", "")).startswith("Source")} or ({16} & set(info))
        src_ph = bool(src_idx)  # the layout's own source line (idx 16 on most layouts, 17 or 18 on some)
        has_src = any(_ph_idx(sh) in src_idx and sh.has_text_frame and sh.text_frame.text.strip() for sh in slide.shapes)
        slide_text = " ".join(sh.text_frame.text for sh in slide.shapes if sh.has_text_frame and _ph_idx(sh) not in {0} | src_idx) + \
            " ".join(c.text for sh in slide.shapes if sh.has_table for r in sh.table.rows for c in r.cells)
        if src_ph and not has_src and re.search(r"[$€£]\s?\d|\d\s?%|\d\s?(koz|Moz|Mt|B|M)\b", slide_text) \
                and not re.search(r"\[[^\]]*\d", slide_text) and not re.search(r"cover|thank you|agenda", lay, re.I):
            add("MEDIUM", "figures with no source line", "fill the layout's 6 pt source line (source=) with where the figures come from")
        for idx, i in info.items():
            if idx not in filled_idx and i.get("type") in ("BODY", "OBJECT") and i.get("size") in (14, 10) \
                    and (i.get("width") or 0) >= 300 and i["top"] < 200:
                add("LOW", "the layout's lead-in or header placeholder idx %d was left empty" % idx,
                    "give it the one-line lead the slide needs, or say in the reply why it is blank")
    for f, slides in sorted(figures.items()):
        if len(slides) > 1:
            findings.append({"severity": "LOW", "slide": min(slides), "layout": "",
                             "finding": "figure %s appears on slides %s" % (f, ", ".join(map(str, sorted(slides)))),
                             "fix": "each metric appears once; later slides add periods or detail, not the same figure"})
    order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    return sorted(findings, key=lambda f: (order[f["severity"]], f["slide"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--json", default=None)
    a = ap.parse_args()
    findings = critique(a.file)
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(findings, f, indent=1, ensure_ascii=False)
    if not findings:
        print("No findings: nothing a reviewer would object to on sight (render and look anyway).")
        return
    for k, f in enumerate(findings, 1):
        print("%d. %s slide %d%s: %s\n   -> %s" % (k, f["severity"], f["slide"],
                                                 " (%s)" % f["layout"] if f["layout"] else "", f["finding"], f["fix"]))
    print("%d finding(s): answer each one, fixed or justified, before delivering." % len(findings))
    sys.exit(2 if any(f["severity"] == "HIGH" for f in findings) else 0)


if __name__ == "__main__":
    main()
