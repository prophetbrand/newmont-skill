#!/usr/bin/env python3
"""Check a slide plan before building, so layout and pattern choices are reasoned and the deck holds together.
Usage: python3 scripts/plan_deck.py plan.json            (exit 1 on any ERROR; WARN lines are judgement calls)

plan.json: {"template": "detailed_view|executive_summary", "deck_name": "...", "asked_for": ["dark", "divider",
"notes", ...] (optional), "slides": [{"use": "<layout name> | pattern:<kind>", "title": "...", "content": "<what the
slide carries, in a few words>", "why": "<why this layout or pattern fits that content>", "figures": <headline
numbers on the slide>, "items": <parallel points, rows or bars>, "charts": <charts with data>, "tables": <tables>}]}

Rules (from SKILL.md, references/slide-patterns.md and the Newmont feedback of November 2026):
- Every layout exists in the chosen template's master 0; every pattern is one the kit draws.
- Every slide states its content and why its layout or pattern fits (at least 25 characters of reasoning).
- A deck of three or more slides opens with a cover, has Agenda (purpose and contents) as slide 2, closes on a
  Thank you layout; no sources, references or appendix slide; no dark divider, dark statement or navy content slide
  unless the person asked for one ("dark" or "divider" in asked_for).
- Variety: no layout or pattern twice in a row (tables of the same kind excepted when they continue a list), and at
  least four different ones across six or more content slides.
- Fit: Key Metrics only with exactly seven figures; stat_columns 2 to 4 figures; ranked_bars 1 or 2 charts;
  a text layout carrying three or more headline figures is flagged (stat_columns or a scorecard shows them better);
  a slide with two or more charts or a chart and a table needs a layout that has those panels.
Prints one line per finding and a verdict."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

PATTERNS = {"stat_columns", "ranked_bars", "matrix"}
DARK = re.compile(r"Section divider - Dark|Big statement with image - Dark Blue|^Statement$|Ex Summary Dark", re.I)
DIVIDER = re.compile(r"divider", re.I)
TEXT_ONLY = re.compile(r"Column|Panels|Comparison|Title and Content|Title Sub and Content|Purpose|Story", re.I)
SOURCES = re.compile(r"^\s*(sources?|references?|appendix|bibliography)\b", re.I)


def layouts(template):
    import brand_sources
    from pptx import Presentation
    prs = Presentation(brand_sources.resolve([template])[template]["path"])
    return {l.name for l in prs.slide_masters[0].slide_layouts}


def check(plan, names=None):
    errs, warns = [], []
    tpl = plan.get("template")
    if tpl not in ("detailed_view", "executive_summary"):
        return ["ERROR template must be detailed_view or executive_summary"], []
    names = names if names is not None else layouts(tpl)
    asked = {a.lower() for a in plan.get("asked_for", [])}
    slides = plan.get("slides") or []
    if not slides:
        return ["ERROR the plan has no slides"], []
    E = lambda n, m: errs.append("ERROR slide %d: %s" % (n, m))
    W = lambda n, m: warns.append("WARN  slide %d: %s" % (n, m))
    uses = []
    for n, s in enumerate(slides, 1):
        use = str(s.get("use", "")).strip()
        uses.append(use)
        if use.startswith("pattern:"):
            if use[8:] not in PATTERNS:
                E(n, "unknown pattern %r (use one of %s)" % (use, ", ".join(sorted("pattern:" + p for p in PATTERNS))))
        elif use not in names:
            E(n, "layout %r is not in the %s template" % (use, tpl))
        if len(str(s.get("why", ""))) < 25 or not s.get("content"):
            E(n, "state the slide's content and why %r fits it (a sentence, not a label)" % use)
        if SOURCES.match(str(s.get("title", ""))):
            E(n, "no sources, references or appendix slide: sources go in each slide's 6 pt source line")
        if DARK.search(use) and "dark" not in asked:
            E(n, "%r is a dark slide; use a light layout unless the person asked for dark" % use)
        if DIVIDER.search(use) and "divider" not in asked:
            E(n, "no section dividers unless asked: the Agenda slide carries the structure")
        f, items, charts, tables = (int(s.get(k) or 0) for k in ("figures", "items", "charts", "tables"))
        if use == "Key Metrics" and f != 7:
            E(n, "Key Metrics has seven tiles; %d figures leave tiles empty or crowd them (use pattern:stat_columns or ScoreCard Tables)" % f)
        if use == "pattern:stat_columns" and not 2 <= f <= 4:
            E(n, "stat_columns shows 2 to 4 figures, the plan says %d" % f)
        if use == "pattern:ranked_bars" and not 1 <= charts <= 2:
            E(n, "ranked_bars draws 1 or 2 charts, the plan says %d" % charts)
        if use == "pattern:matrix" and items > 14:
            E(n, "matrix places at most 14 points, the plan says %d" % items)
        if TEXT_ONLY.search(use) and not use.startswith("pattern:") and f >= 3 and not tables:
            W(n, "%d headline figures on a text layout: pattern:stat_columns (2 to 4) or a scorecard shows them better" % f)
        if charts and not use.startswith("pattern:") and "chart" not in use.lower() and use not in (
                "ScoreCard", "Performance Against Plan", "Performance Against Plan 2", "Customers & Markets",
                "People Dashboard", "Summary Financial Metrics", "Balance Sheet & Dividend Review", "Overall Highlights"):
            E(n, "%d chart(s) on %r, which has no chart placeholder" % (charts, use))
        if items > 12 and tables:
            W(n, "%d rows: over 12 rows reads as a data dump; split the table or keep the 8 pt dense style" % items)
    big = len(slides) >= 3
    if big:
        if "cover" not in uses[0].lower():
            errs.append("ERROR slide 1: a deck opens with a cover layout")
        if len(uses) > 1 and uses[1] not in ("Agenda", "Agenda Image", "Purpose"):
            errs.append("ERROR slide 2: Agenda (the purpose as one statement without \"and\", then the contents) comes second")
        if "thank you" not in uses[-1].lower() and "q&a" not in uses[-1].lower():
            errs.append("ERROR slide %d: a deck closes on Thank you Opt 1" % len(uses))
        agenda = slides[1] if len(slides) > 1 else {}
        if uses[1:2] == ["Agenda"] and re.search(r"\band\b", str(agenda.get("purpose", "")), re.I):
            errs.append("ERROR slide 2: the purpose statement must not contain \"and\"")
    content = list(range(2, len(uses) - 1)) if big else list(range(len(uses)))
    for a, b in zip(content, content[1:]):
        if uses[a] == uses[b] and not uses[a].startswith("Title Sub and Content"):
            warns.append("WARN  slides %d and %d: %r twice in a row; vary the layout unless the second continues the first" % (a + 1, b + 1, uses[a]))
    if len(content) >= 6 and len({uses[i] for i in content}) < 4:
        errs.append("ERROR variety: %d content slides use only %d layouts or patterns; use at least four" % (len(content), len({uses[i] for i in content})))
    return errs, warns


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    with open(sys.argv[1], encoding="utf-8") as f:
        plan = json.load(f)
    errs, warns = check(plan)
    for line in errs + warns:
        print(line)
    print("PLAN %s: %d error(s), %d warning(s)%s" % ("FAIL" if errs else "OK", len(errs), len(warns),
          "; fix every ERROR, then rerun" if errs else "; build it"))
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
