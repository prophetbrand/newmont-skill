#!/usr/bin/env python3
"""Build Newmont decks from the approved template's NAMED layouts (free-form slides only when no layout fits).
Usage:  d = Deck("executive_summary", "Newmont - [Deck]", date="[Month Year]", request=text, routing=route_result,
                 activation_path="direct: deck/presentation/slides", asked=False)   # activation_path is required
        d.roles("Three Column Panels")   # role -> idx, resolved live from the layout's placeholders
        d.add("Three Column Panels", title="..", lead="..", col1=["point", ("sub-point", 1)], col2="..", col3="..")
        d.add("Single chart with supporting text", title="..", body="..", chart1={"type": "column",
              "categories": [..], "series": {"name": [..]}})   # tables: {"header": [..], "rows": [[..]]}
        # picN=None / chartN=None / tableN=None draw a "PHOTO|CHART|TABLE: replace" box; a missing picture file raises
        s = d.free_slide("..");  rect(s, x, y, w, h, "D9E8EC");  text(s, x, y, w, h, "..")   # pt units
        record = d.save("out/deck.pptx")   # logs via brand_log.log_request and writes out/deck.pptx.run.json
        record = d.save("out/deck.pptx", render=True)   # also out/render/deck-page-N.png (60 dpi), record["render"]
CLI:    python3 newmont_deck.py executive_summary --roles "Three Column Panels"
Roles: title subtitle lead body colN headN tagN picN chartN tableN source sourceN date footer, or a bare idx.
The template comes from brand_sources.resolve() (SourceError when missing: no fallback). Every sample slide is
deleted on open (sldId, section entries and the presentation rels); python-pptx writes only parts reachable through
relationships, so no orphaned sample media is saved. Layouts are looked up by name on master 0; the Executive
Summary file's Everyday-master layouts are exposed as "everyday:<name>" and logged as cross-template.
Palette, chart series, fonts and chart rules come from brand-values.json (brand_sources.load_values); when the
guidelines PDF is a different edition, Deck() warns on stderr and the log entry carries values_stale: true."""
import argparse, json, os, pathlib, re, shutil, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from copy import deepcopy

from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

import brand_log, brand_sources, catalog_layouts

VALUES = brand_sources.load_values()  # SourceError when unreadable: no built-in fallback values
SERIES = VALUES["chart_series"]
NAVY, PHOTO_FILL = VALUES["palette"]["primary"][0]["hex"], "D9E8EC"
TABLE_PT, TABLE_BAND, TABLE_GROUP = 8, "F5F6F6", "A3A7AA"  # the template's sample tables (slides 29, 55, 60)
TILE_FILL, TILE_VALUE = "F5F7F6", "12A6E6"  # the Key Metrics sample (slide 65)
FONT, ACCENT_FONT = VALUES["fonts"]["deck"], VALUES["fonts"]["accent"]
CHART_TYPES = {"bar": XL_CHART_TYPE.BAR_CLUSTERED, "column": XL_CHART_TYPE.COLUMN_CLUSTERED,
               "line": XL_CHART_TYPE.LINE, "pie": XL_CHART_TYPE.PIE}
AXIS_PT, AXIS_RULE_PT = VALUES["chart_axis_label_pt"], VALUES["chart_axis_rule_pt"]  # 6 pt print minimum is unreadable on screen
FURNITURE = {"DATE": "date", "FOOTER": "footer", "SLIDE_NUMBER": "number"}
BULLET_GLYPH = re.compile(r"^\s*[•●▪■◦‣∙·]\s*|^\s*[-–]\s+")  # typed bullets: the master draws them
PANEL_LAYOUTS = re.compile(r"Column|Panels|Comparison|Highlights|Quarterly Performance|Work Underway")
EVERYDAY = "everyday:"
SLIDENUM = ('<a:p xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:fld type="slidenum" '
            'id="{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}"><a:rPr lang="en-US"/><a:t>&#8249;#&#8250;</a:t></a:fld></a:p>')


def _rgb(hexstr):
    return RGBColor.from_string(hexstr.upper())


def _drop(shape):
    shape._element.getparent().remove(shape._element)


def _reading_order(infos):
    """Group into rows (tops within 20 pt), each row left to right, rows top to bottom."""
    rows = []
    for i in sorted(infos, key=lambda i: i["top"]):
        if rows and i["top"] - rows[-1][0]["top"] <= 20:
            rows[-1].append(i)
        else:
            rows.append([i])
    return [i for r in rows for i in sorted(r, key=lambda i: i["left"])]


def layout_roles(layout):
    """Role -> placeholder idx, worked out from the layout's live placeholder list."""
    infos = [catalog_layouts.placeholder_info(ph) for ph in layout.placeholders]
    roles, rest = {}, []
    for i in infos:
        t = i["type"]
        if t in ("TITLE", "CENTER_TITLE") and "title" not in roles:
            roles["title"] = i["idx"]
        elif t == "SUBTITLE" and "subtitle" not in roles:
            roles["subtitle"] = i["idx"]
        elif t in ("DATE", "FOOTER"):
            roles[t.lower()] = i["idx"]
        elif t in ("BODY", "OBJECT", "PICTURE", "CHART", "TABLE"):
            rest.append(i)
    src = sorted([i for i in rest if i["type"] == "BODY" and i["name"].startswith("Source")], key=lambda i: -i["top"])
    for n, i in enumerate(src):
        roles["source" if n == 0 else "source%d" % (n + 1)] = i["idx"]
    rest = [i for i in rest if i not in src]
    if "title" not in roles:  # covers, dividers, thank-you: the big BODY text is the title
        big = [i for i in rest if i["type"] == "BODY" and (i.get("size") or 0) >= 24]
        if big:
            top = max(big, key=lambda i: i["size"])
            roles["title"] = top["idx"]
            rest.remove(top)
    lead = [i for i in rest if i["type"] == "BODY" and i.get("size") == 14 and 110 <= i["top"] <= 130
            and (i.get("width") or 0) >= 600]  # a 14 pt column header at the lead's height is not the lead
    if lead:
        roles["lead"] = lead[0]["idx"]
        rest.remove(lead[0])
    takeaway = [i for i in rest if i["type"] == "BODY" and i.get("bold") and 10 <= (i.get("size") or 0) < 12
                and (i.get("width") or 0) >= 600 and i["top"] >= 400]  # full-width bold bar near the bottom
    if takeaway:
        roles["takeaway"] = takeaway[0]["idx"]
        rest.remove(takeaway[0])
    groups = {g: [] for g in ("head", "tag", "col", "pic", "chart", "table")}
    for i in rest:  # bold BODY = header, < 9 pt BODY = tag, other BODY/OBJECT = content column
        body = i["type"] == "BODY"
        groups[{"PICTURE": "pic", "CHART": "chart", "TABLE": "table"}.get(i["type"]) or (
            "head" if body and i.get("bold") else "tag" if body and (i.get("size") or 99) < 9 else "col")].append(i)
    for g, items in groups.items():
        for n, i in enumerate(_reading_order(items), 1):
            roles["%s%d" % (g, n)] = i["idx"]
    if len(groups["col"]) == 1:
        roles["body"] = groups["col"][0]["idx"]
    if "title" not in roles:  # a replaced template that loses its title placeholder must fail loudly
        raise LookupError("Layout %r yields no title role (placeholders: %s)" % (
            layout.name, ", ".join("%s idx %s" % (i["type"], i["idx"]) for i in infos)))
    return roles


def strip_sample_slides(prs):
    """Drop every slide (sldId, its relationship and the stale section list) from an open Presentation. python-pptx
    writes only parts reachable through relationships, so the sample slides' media, charts and embedded workbooks
    are not saved either; masters, layouts and the theme are untouched."""
    pres = prs.part._element
    lst = pres.find(qn("p:sldIdLst"))
    for sld in list(lst) if lst is not None else []:  # a blank presentation has no sldIdLst at all
        rid = sld.get(qn("r:id"))
        lst.remove(sld)
        prs.part.drop_rel(rid)
    for sec in list(pres.iter("{http://schemas.microsoft.com/office/powerpoint/2010/main}sectionLst")):
        sec.getparent().getparent().remove(sec.getparent())  # the p:ext holding the stale section list


class Deck:
    def __init__(self, template, deck_name, date=None, request="", routing=None, *, activation_path=None, asked=False):
        if not (activation_path or "").strip():
            raise ValueError("Deck() needs activation_path, e.g. 'direct: deck/presentation/slides' or "
                             "'indirect: put into slides'")
        srcs = brand_sources.resolve([template, "guidelines"])  # SourceError propagates: never fall back
        src = srcs[template]
        self.template, self.deck_name, self.date = template, deck_name, date
        self.request, self.routing, self.source = request, routing or {}, src
        self.activation_path, self.asked = activation_path, bool(asked)
        warning = brand_sources.stale_warning(brand_sources.load_values(), srcs["guidelines"])
        self.values_stale = bool(warning)
        if warning:
            print("WARNING: " + warning, file=sys.stderr)
        self.prs = Presentation(src["path"])
        self._delete_samples()
        masters = list(self.prs.slide_masters)
        self.layouts = {l.name: l for l in masters[0].slide_layouts}
        for m in masters[1:]:
            if "everyday" in catalog_layouts.theme_info(m)["theme"].lower():
                self.layouts.update({EVERYDAY + l.name: l for l in m.slide_layouts})
        self.used, self.free, self.captions, self.patterns = [], set(), [], {}

    def _delete_samples(self):
        strip_sample_slides(self.prs)

    def _layout(self, name):
        if name not in self.layouts:
            raise ValueError("No layout named %r in the %s template (master 0%s)." % (
                name, self.template, " or everyday:" if any(k.startswith(EVERYDAY) for k in self.layouts) else ""))
        return self.layouts[name]

    def roles(self, layout_name):
        return layout_roles(self._layout(layout_name))

    def add(self, layout_name, fills=None, size=None, **kw):
        layout = self._layout(layout_name)
        roles, fills = layout_roles(layout), dict(fills or {}, **kw)
        lay_ph = {p.placeholder_format.idx: p for p in layout.placeholders}
        targets, keys = {}, {}
        for key, value in fills.items():
            idx = roles.get(key, int(key) if str(key).isdigit() else None)
            if idx is None or idx not in lay_ph:
                raise ValueError("Layout %r has no role %r; available roles: %s (or a placeholder idx: %s)" % (
                    layout_name, key, ", ".join(sorted(roles)), ", ".join(str(i) for i in sorted(lay_ph))))
            if idx in keys:
                raise ValueError("Layout %r: %r and %r both fill placeholder idx %d" % (layout_name, keys[idx], key, idx))
            targets[idx], keys[idx] = value, key
        slide = self.prs.slides.add_slide(layout)
        self._furniture(slide, layout, targets)
        for idx, value in targets.items():
            ph = next(p for p in slide.placeholders if p.placeholder_format.idx == idx)
            _fill(slide, ph, value, size, head_first=bool(PANEL_LAYOUTS.search(layout_name)) and
                  str(keys.get(idx, "")).startswith(("col", "body")))
        for ph in list(slide.placeholders):  # no "Click to add" prompts may remain
            el = ph._element
            if el.tag == qn("p:sp") and (ph.placeholder_format.type is not None and
                                         ph.placeholder_format.type.name in ("PICTURE", "CHART", "TABLE")
                                         or not ph.text_frame.text.strip()):
                _drop(ph)
        self.used.append(layout_name)
        self.captions.append(str(fills.get("title") or fills.get("subtitle") or fills.get("body") or "")[:80])
        return slide

    def storyboard(self, path, captions=None):
        """A PNG preview of the deck's slides as layout thumbnails with captions (plain words and the title): the
        same picture `scripts/storyboard.py` makes for a proposed outline before the build. Attach it with the deck."""
        import storyboard
        caps = captions or self.captions
        names = ["pattern:" + self.patterns[n] if n in self.patterns else name for n, name in enumerate(self.used, 1)]
        return storyboard.storyboard(self.template, list(zip(names, caps)), path)

    def _furniture(self, slide, layout, targets):
        """python-pptx does not clone DATE/FOOTER/SLIDE_NUMBER; copy them from the layout and fill them."""
        for ph in layout.placeholders:
            kind = FURNITURE.get(ph.placeholder_format.type.name if ph.placeholder_format.type else "")
            if not kind:
                continue
            el = deepcopy(ph._element)
            el.find(qn("p:nvSpPr")).find(qn("p:cNvPr")).set("id", str(slide.shapes._next_shape_id))
            sppr, body = el.find(qn("p:spPr")), el.find(qn("p:txBody"))
            for child in list(sppr) + body.findall(qn("a:p")):
                child.getparent().remove(child)
            body.append(etree.fromstring(SLIDENUM) if kind == "number" else etree.Element(qn("a:p")))
            slide.shapes._spTree.append(el)
            default = {"footer": self.deck_name, "date": self.date}.get(kind)
            if default and ph.placeholder_format.idx not in targets:
                targets[ph.placeholder_format.idx] = default

    def pattern(self, kind, title, source=None, **spec):
        """A pattern slide (scripts/patterns.py: stat_columns, ranked_bars, matrix) on the template's Title Only
        layout: the master gives the title, footer, date, number and 6 pt source line; the kit draws the body
        inside the layouts' content box. Logged as `pattern:<kind>`; the checker accepts its `pattern:` shapes."""
        import patterns
        if kind not in patterns.DRAW:
            raise ValueError("Unknown pattern %r; choose one of %s" % (kind, ", ".join(patterns.KINDS)))
        fills = {"title": title}
        if source:
            fills["16"] = source
        slide = self.add("Title Only", **fills)
        patterns.DRAW[kind](slide, **spec)
        self.patterns[len(self.used)] = kind
        return slide

    def free_slide(self, title=None):
        slide = self.add("Title Only", **({"title": title} if title else {}))
        self.free.add(len(self.used))
        return slide

    def save(self, path, render=False):
        path = os.path.abspath(path)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.prs.save(path)
        pngs = {"render": render_pages(path)} if render else {}
        used = [("free-form:" if n in self.free else "pattern:%s " % self.patterns[n] if n in self.patterns else "") + name
                for n, name in enumerate(self.used, 1)]
        cross = [u for u in used if u.startswith(EVERYDAY)]
        notes = ["%d free-form slide%s" % (len(self.free), "" if len(self.free) == 1 else "s")]
        if cross:
            notes.append("%d cross-template layout(s) from the Everyday master" % len(cross))
        r = self.routing
        if getattr(self, "_record", None):   # a second save of the same deck updates the run record, not the log
            self._record.update(output=path, layouts_used=used, slides=len(self.used), notes="; ".join(notes), **pngs)
            with open(path + ".run.json", "w", encoding="utf-8") as f:
                json.dump(self._record, f, indent=2, ensure_ascii=False)
            return self._record
        self._record = record = brand_log.log_request(
            request=self.request, activated=True, activation_path=self.activation_path,
            template=self.template, routing_reason=r.get("reason") or r.get("routing_reason") or "",
            clarifying_question_asked=self.asked, values_stale=self.values_stale,
            defaulted=bool(r.get("defaulted", False)) and r.get("template") == self.template, output=path, layouts_used=used, notes="; ".join(notes),
            template_file=self.source["file_name"], template_version=self.source["version"],
            cross_template_layouts=cross, slides=len(self.used))
        record.update(pngs)
        with open(path + ".run.json", "w", encoding="utf-8") as f:
            json.dump(record, f, indent=2, ensure_ascii=False)
        return record


def render_pages(path, dpi=60):
    """Render a saved deck to <deck dir>/render/<stem>-page-N.png via soffice (profile in render/.lo-profile, so no
    profile folders land in the working directory) and pymupdf. Returns the PNG paths in page order."""
    soffice = shutil.which("soffice")
    if not soffice:
        raise RuntimeError("Cannot render %s: LibreOffice 'soffice' is not on PATH (install it or add it to PATH)." % path)
    out = os.path.join(os.path.dirname(path), "render")
    profile = os.path.join(out, ".lo-profile")
    os.makedirs(profile, exist_ok=True)
    stem = os.path.splitext(os.path.basename(path))[0]
    pdf, started = os.path.join(out, stem + ".pdf"), time.time()
    r = subprocess.run([soffice, "-env:UserInstallation=" + pathlib.Path(profile).as_uri(), "--headless",
                        "--convert-to", "pdf", "--outdir", out, path], cwd=out, capture_output=True, text=True)
    if r.returncode or not os.path.exists(pdf) or os.path.getmtime(pdf) < started - 2:  # no stale PDF reuse
        raise RuntimeError("soffice could not convert %s to PDF (exit %d): %s" % (path, r.returncode,
                                                                                   (r.stderr or r.stdout).strip()))
    import pymupdf
    pngs = []
    with pymupdf.open(pdf) as doc:
        for n, page in enumerate(doc, 1):
            pngs.append(os.path.join(out, "%s-page-%d.png" % (stem, n)))
            page.get_pixmap(dpi=dpi).save(pngs[-1])
    return pngs


def _fill(slide, ph, value, size, head_first=False):
    kind = ph.placeholder_format.type.name if ph.placeholder_format.type else "BODY"
    if kind == "PICTURE":
        if value is None:
            _replace_box(slide, ph, "PHOTO")
        elif not os.path.exists(str(value)):
            raise FileNotFoundError("Picture for placeholder idx %d not found: %s" % (ph.placeholder_format.idx, value))
        else:
            ph.insert_picture(str(value))
    elif value is None and kind in ("CHART", "TABLE"):
        _replace_box(slide, ph, kind)
    elif isinstance(value, dict) and "series" in value:
        _chart(slide, ph, value, kind)
    elif isinstance(value, dict) and "rows" in value:
        _table(slide, ph, value, kind)
    elif isinstance(value, dict) and "value" in value:
        _tile(slide, ph, value, kind)
    elif kind in ("CHART", "TABLE"):
        raise ValueError("Placeholder idx %d is %s: pass a chart or table dict" % (ph.placeholder_format.idx, kind))
    else:
        listy = isinstance(value, (list, tuple)) or (isinstance(value, str) and "\n" in value)
        content = kind in ("BODY", "OBJECT") and ph.placeholder_format.idx not in (16, 17)
        _set_text(ph.text_frame, value, size, head_first=head_first,
                  levels=_level_map(slide, ph) if listy and content else None)  # lists only; titles, leads, footers keep their own style


def _replace_box(slide, ph, label):
    """A D9E8EC box with a navy 10 pt '<LABEL>: replace' at the placeholder's box, in place of the placeholder."""
    s = rect(slide, *[v / 12700 for v in (ph.left, ph.top, ph.width, ph.height)], PHOTO_FILL)
    s.name = "%s: replace" % label
    _set_text(s.text_frame, s.name, 10, color=NAVY)
    _drop(ph)
    return s


def _level_map(slide, ph):
    """Where this placeholder's head, body, bullet and sub-bullet text sit, read from the template: each outline
    level's style comes from the layout placeholder's own list style, else the master's body style. The head is the
    first bold level without a bullet, the body the first plain level without a bullet, the bullets the levels with
    a bullet character (the masters' bright-blue squares). Returns None for placeholders the kit leaves alone."""
    A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
    P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
    try:
        base = ph._base_placeholder
    except Exception:
        base = None
    master = slide.slide_layout.slide_master._element.find(".//" + P + "bodyStyle")
    styles = []
    for k in range(1, 6):
        e = base._element.find(".//" + A + "lstStyle/" + A + "lvl%dpPr" % k) if base is not None else None
        m = master.find(A + "lvl%dpPr" % k) if master is not None else None
        styles.append((e, m))

    def look(k, tag):
        for e in styles[k]:
            if e is not None:
                hit = e.find(".//" + A + tag) if tag.startswith("bu") else e.find(A + "defRPr")
                if hit is not None:
                    return hit
        return None
    info = []
    for k in range(5):
        bu = next((x for x in (look(k, "buChar"), look(k, "buNone"), look(k, "buAutoNum")) if x is not None), None)
        bullet = bu is not None and bu.tag == A + "buChar"
        rpr = look(k, "defRPr")
        info.append((bullet, rpr is not None and rpr.get("b") == "1"))
    head = next((k for k, (bu, b) in enumerate(info) if b and not bu), 0)
    body = next((k for k, (bu, b) in enumerate(info) if not b and not bu), 0)
    bullets = [k for k, (bu, b) in enumerate(info) if bu]
    return {"head": head, "body": body, "bullet": bullets[0] if bullets else body,
            "sub": bullets[1] if len(bullets) > 1 else (bullets[0] if bullets else body)}


def _set_text(tf, value, size=None, bold=False, color=None, head_first=False, levels=None):
    """Paragraphs from a string (split on newlines) or a list of strings, (text, level) bullets or run lists.
    With head_first, a panel column given as a (text, 0) head followed by plain strings gets a bold head and plain
    body paragraphs (the templates' panels set their heading in weight, not size)."""
    items = value.split("\n") if isinstance(value, str) else list(value)
    head = head_first and len(items) > 1  # a panel column: heads bold in the layout's colour, the rest body
    marked = [isinstance(i, tuple) and len(i) == 2 and i[1] == 0 for i in items]
    is_head = marked if head and any(marked) else [head and n == 0 for n in range(len(items))]
    tf.text = ""
    for n, item in enumerate(items):
        p = tf.paragraphs[0] if n == 0 else tf.add_paragraph()
        runs, p.level = item if isinstance(item, tuple) and len(item) == 2 and isinstance(item[1], int) else (item, 0)
        if levels:  # the person's structure mapped onto the template's own levels: (text, 0) head, plain line body,
            api = item[1] if isinstance(item, tuple) and len(item) == 2 and isinstance(item[1], int) else None
            p.level = {0: levels["head"], 1: levels["bullet"]}.get(api, levels["sub"] if api else levels["body"])  # (text, 1) point, (text, 2) sub-point
        if head and is_head[n] and n:
            p.space_before = Pt(8)  # a head opens its group: air above it, none below
        body = head and not is_head[n] and p.level == 0  # level-0 body text in a panel: regular navy, explicitly,
        if isinstance(runs, str):                        # since the layouts' level-0 style is bold bright blue
            runs = [(BULLET_GLYPH.sub("", runs), True if (bold or is_head[n]) else (False if head else None), False)]
        elif runs:  # a typed bullet glyph would sit beside the master's own square bullet
            runs = [(BULLET_GLYPH.sub("", runs[0][0]),) + tuple(runs[0][1:])] + list(runs[1:])
        for text_, b, i in runs:  # run lists keep the weights they state
            r = p.add_run()
            r.text, r.font.bold, r.font.italic = text_, (None if b is None else b) if head else (b or None), i or None
            if size:
                r.font.size = Pt(size)
            if color:
                r.font.color.rgb = _rgb(color)
            elif body:
                r.font.color.rgb = _rgb(NAVY)


def _adopt(frame, ph, link=True):
    """Link a frame added at a placeholder's box to that placeholder (as PowerPoint does), then drop the placeholder.
    A chart in a TABLE placeholder or a table in a CHART placeholder is not linked (type mismatch); it stays a
    free frame at the box."""
    nvpr = frame._element.find(qn("p:nvGraphicFramePr")).find(qn("p:nvPr"))
    if link:
        nvpr.insert(0, deepcopy(ph._element.find(qn("p:nvSpPr")).find(qn("p:nvPr")).find(qn("p:ph"))))
    _drop(ph)
    return frame


def _chart(slide, ph, spec, kind):
    ctype = CHART_TYPES[spec["type"]]
    data = CategoryChartData(number_format=spec.get("number_format", "General"))
    data.categories = spec["categories"]
    for name, vals in spec["series"].items():
        data.add_series(name, vals)
    if kind == "CHART":
        chart = ph.insert_chart(ctype, data).chart
    else:  # Detailed View draws charts in TABLE placeholders: add at the box, drop the placeholder
        chart = _adopt(slide.shapes.add_chart(ctype, ph.left, ph.top, ph.width, ph.height, data), ph, link=kind != "TABLE").chart
    chart.font.size, chart.font.name = Pt(AXIS_PT), FONT
    chart.has_title = bool(spec.get("title"))
    if spec.get("title"):  # guideline p21: Montserrat Bold caps, 8 pt minimum
        chart.chart_title.text_frame.text = spec["title"].upper()
        f = chart.chart_title.text_frame.paragraphs[0].runs[0].font
        f.name, f.bold, f.size = ACCENT_FONT, True, Pt(9)
    chart.has_legend = len(spec["series"]) > 1 or spec["type"] == "pie"
    if chart.has_legend:
        chart.legend.position, chart.legend.include_in_layout = XL_LEGEND_POSITION.BOTTOM, False
    plot = chart.plots[0]
    if spec["type"] == "pie":
        plot.has_data_labels = True
        dl = plot.data_labels
        dl.show_value, dl.position = True, XL_LABEL_POSITION.OUTSIDE_END  # outside: readable on every slice colour
        dl.font.size, dl.font.color.rgb = Pt(AXIS_PT), _rgb(NAVY)
        for n, point in enumerate(plot.series[0].points):
            point.format.fill.solid()
            point.format.fill.fore_color.rgb = _rgb(SERIES[n % len(SERIES)])
            point.format.line.color.rgb, point.format.line.width = _rgb("FFFFFF"), Pt(1.5)  # slice gaps
        return
    for n, s in enumerate(plot.series):
        c = _rgb(SERIES[n % len(SERIES)])
        if spec["type"] == "line":
            s.format.line.color.rgb, s.format.line.width, s.smooth = c, Pt(2), False
        else:
            s.format.fill.solid()
            s.format.fill.fore_color.rgb = c
    chart.value_axis.has_major_gridlines = False
    for ax in (chart.category_axis, chart.value_axis):
        ax.format.line.color.rgb, ax.format.line.width = _rgb("000000"), Pt(AXIS_RULE_PT)  # p15: black rules
        ax.tick_labels.font.size, ax.tick_labels.font.name = Pt(AXIS_PT), FONT


def _is_number(s):
    """A figure with its sign, currency and a short unit: 1,250  -90  +7%  $3,200M  0.4x  ~$1,480/oz  (12.5)"""
    return bool(re.fullmatch(r"[\s$€£(+\-–−~]*\d[\d,]*(\.\d+)?\s*[%A-Za-z/]{0,4}\)?\s*", str(s)))


def _table(slide, ph, spec, kind):
    """A table styled as the template's own sample tables: 8 pt, navy header with white bold text, white and F5F6F6
    banded rows in navy text, 0.5 pt white column rules and no row rules, compact rows, first column left and
    figures centred. A row with only its first cell filled is a grey group row; a row starting "Total" is bold;
    a header with only its first cell filled spans the table."""
    header, rows = spec["header"], spec["rows"]
    if spec.get("title"):  # the table's title is its own spanning first row, as the template's sample tables do
        header, rows = [str(spec["title"])] + [""] * (len(header) - 1), [list(header)] + [list(r) for r in rows]
    heads = 2 if spec.get("title") else 1  # rows styled as header: the title row and the column-header row
    nr, nc, box_h = len(rows) + 1, len(header), ph.height
    per_row = box_h / nr / 12700  # pt of box per row: a short table in a tall box takes larger type and taller rows
    size = min(12, max(TABLE_PT, spec.get("size") or (12 if per_row >= 40 else 10 if per_row >= 26 else TABLE_PT)))
    row_h = Pt(max(14, size * 1.85))  # rows sized to the text, as in the dense samples; wrapped text grows a row
    if kind != "CHART" and nc > 1:  # a sparse table grows into its box, as the Outlook sample does, up to 3.5 lines
        row_h = Emu(int(min(box_h / nr, Pt(size * 3.5))) if box_h / nr > row_h else row_h)
    if kind == "TABLE":
        frame = ph.insert_table(nr, nc)  # python-pptx sizes the frame by a fixed row height, not the box
    else:
        frame = _adopt(slide.shapes.add_table(nr, nc, ph.left, ph.top, ph.width, min(ph.height, row_h * nr)), ph,
                       link=kind != "CHART")
    table = frame.table
    table.first_row = table.horz_banding = False
    for n, w in enumerate(spec.get("col_widths") or []):
        table.columns[n].width = Pt(w)
    if nc > 1 and not spec.get("col_widths"):  # columns share the width in proportion to their longest cell text
        longest = [max(len(str(row[c])) for row in [header] + rows) for c in range(nc)]
        weights = [max(8, min(60, n)) for n in longest]
        total = sum(c.width for c in table.columns)
        shares = [max(0.12, w / sum(weights)) for w in weights]
        for col, share in zip(table.columns, shares):
            col.width = int(total * share / sum(shares))
    for row in table.rows:
        row.height = row_h
    table.rows[0].height = Pt(max(14, size * 1.85))  # the header band stays at text height; body rows take the room
    frame.height = sum(r.height for r in table.rows)
    if nc == 1 and nr == 2 and kind == "TABLE":  # a header-and-text panel fills its box, as the samples do
        table.rows[1].height = max(row_h, box_h - row_h)
        frame.height = box_h
        panel = True
    else:
        panel = False
    if nc > 1 and str(header[0]).strip() and not any(str(h).strip() for h in header[1:]):
        table.cell(0, 0).merge(table.cell(0, nc - 1))
    groups = [r >= heads and nc > 1 and bool(str(row[0]).strip()) and not any(str(v).strip() for v in row[1:])
              for r, row in enumerate([header] + rows)]
    figures = [c > 0 and all(_is_number(row[c]) for r, row in enumerate(rows, 1) if r >= heads and not groups[r]
                             and str(row[c]).strip()) for c in range(nc)]  # figure columns centred, text columns left
    grouped = any(groups)  # a grouped table has sub-totals ("Total operating"); a flat one only a "Total" row
    for r, row in enumerate([header] + rows):
        head = r < heads
        total = not head and bool(re.match(r"totals?\b" if grouped else r"totals?( \(.*\))?$", str(row[0]).strip(), re.I))
        for c, val in enumerate(row):
            cell = table.cell(r, c)
            if cell.is_spanned:
                continue
            fill = NAVY if head else TABLE_GROUP if groups[r] else TABLE_BAND if (r - heads) % 2 else "FFFFFF"
            _cell_style(cell, fill, Emu(46800), Emu(46800), rules=True)
            if panel and r == 1:
                cell.vertical_anchor = MSO_ANCHOR.TOP
            _set_text(cell.text_frame, str(val), size, bold=head or groups[r] or total,
                      color="FFFFFF" if head or groups[r] else NAVY)
            if not str(val).strip():  # an empty cell keeps the table's line height (else PowerPoint uses 18 pt)
                cell.text_frame.paragraphs[0]._p.get_or_add_endParaRPr().set("sz", str(int(size * 100)))
            centred = c > 0 and figures[c]  # a header sits over its column: centred over figures, left over text
            for p in cell.text_frame.paragraphs:
                p.alignment = PP_ALIGN.CENTER if centred else PP_ALIGN.LEFT


def _tile(slide, ph, spec, kind):
    """A KPI tile as in the template's Key Metrics sample: a three-row, one-column table on F5F7F6 with the metric
    (12 pt bold) and its sub-label, the value (20 pt bold, bright blue) with its unit (10 pt), and an 8 pt note."""
    box_h = ph.height
    if kind == "TABLE":
        frame = ph.insert_table(3, 1)
    else:
        frame = _adopt(slide.shapes.add_table(3, 1, ph.left, ph.top, ph.width, box_h), ph, link=kind != "CHART")
    table = frame.table
    table.first_row = table.horz_banding = False
    for row, share in zip(table.rows, (0.23, 0.6, 0.17)):
        row.height = int(box_h * share)
    frame.height = box_h  # the tile fills its box in the layout's grid
    cells = [table.cell(r, 0) for r in range(3)]
    for cell, anchor in zip(cells, (MSO_ANCHOR.BOTTOM, MSO_ANCHOR.MIDDLE, MSO_ANCHOR.TOP)):
        _cell_style(cell, TILE_FILL, Emu(180000), Emu(0), rules=False)
        cell.vertical_anchor = anchor
    head = [[(str(spec["metric"]), True, False)]] + ([[(str(spec["sub"]), False, False)]] if spec.get("sub") else [])
    _set_text(cells[0].text_frame, head, 12, color=NAVY)
    _set_text(cells[1].text_frame, [[(str(spec["value"]), True, False)] +
                                    ([(" " + str(spec["unit"]), True, False)] if spec.get("unit") else [])], 20,
              color=TILE_VALUE)
    for run in cells[1].text_frame.paragraphs[0].runs[1:]:
        run.font.size = Pt(10)
    _set_text(cells[2].text_frame, str(spec.get("note") or ""), 8, color=NAVY)
    for cell in cells:
        for p in cell.text_frame.paragraphs:
            p.alignment = PP_ALIGN.CENTER


def _cell_style(cell, fill, side, vert, rules):
    """Solid fill, side and vertical margins, middle anchor and, with rules, the samples' 0.5 pt white column rules
    (no row rules)."""
    cell.fill.solid()
    cell.fill.fore_color.rgb = _rgb(fill)
    cell.margin_left = cell.margin_right = side
    cell.margin_top = cell.margin_bottom = vert
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    tcpr = cell._tc.get_or_add_tcPr()
    for tag in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
        for old in tcpr.findall(qn(tag)):
            tcpr.remove(old)
    for n, (tag, on) in enumerate((("a:lnL", rules), ("a:lnR", rules), ("a:lnT", False), ("a:lnB", False))):
        ln = etree.SubElement(tcpr, qn(tag), w="6350" if on else "12700")
        if on:
            etree.SubElement(etree.SubElement(ln, qn("a:solidFill")), qn("a:srgbClr"), val="FFFFFF")
        else:
            etree.SubElement(ln, qn("a:noFill"))
        tcpr.remove(ln)
        tcpr.insert(n, ln)  # the ln* elements lead the tcPr sequence, before the fill


def _flat(shape):
    for style in shape._element.findall(qn("p:style")):
        shape._element.remove(style)  # python-pptx's default style carries the theme shadow and line
    return shape


def text(slide, x, y, w, h, paragraphs, size=None, bold=False, color=None):
    tb = slide.shapes.add_textbox(Pt(x), Pt(y), Pt(w), Pt(h))
    tb.text_frame.word_wrap = True
    _set_text(tb.text_frame, paragraphs, size, bold=bold, color=color)
    return tb


def rect(slide, x, y, w, h, fill, edge=None):
    s = _flat(slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Pt(x), Pt(y), Pt(w), Pt(h)))
    s.fill.solid()
    s.fill.fore_color.rgb = _rgb(fill)
    if edge:
        s.line.color.rgb, s.line.width = _rgb(edge), Pt(0.75)
    else:
        s.line.fill.background()
    return s


def picture(slide, path, x, y, w, h):
    return _flat(slide.shapes.add_picture(path, Pt(x), Pt(y), Pt(w), Pt(h)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("template", choices=["detailed_view", "executive_summary"])
    ap.add_argument("--roles", action="append", help="layout name (repeatable); default: all layouts")
    a = ap.parse_args()
    d = Deck(a.template, "roles", activation_path="cli: roles")
    for name in a.roles or list(d.layouts):
        print("%-45s %s" % (name, json.dumps(d.roles(name))))


if __name__ == "__main__":
    main()
