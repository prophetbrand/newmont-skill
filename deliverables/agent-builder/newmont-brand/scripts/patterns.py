"""Slide patterns: richer slides the templates' layouts do not carry, drawn by the kit on the template's own
`Title Only` layout (title, footer, date, slide number and the 6 pt source line all come from the master) inside
the content box the layouts use (left and right edges of the title and source placeholders, from below the title
to above the source line). Every shape is named `pattern:<kind>:<part>`; the checker accepts such shapes on a
`Title Only` slide and still checks their fonts and colours. Use them through `Deck.pattern(kind, title, **spec)`.

Patterns (limits are enforced, a spec outside them raises ValueError naming the limit):
- stat_columns: 2 to 4 columns, each a head, a short body, one big figure and its caption, thin rules between;
  an optional footnote line with a bold lead. For a handful of headline numbers that each need a sentence of context.
- ranked_bars: 1 or 2 panels, each a caps label, a big total and a native horizontal bar chart of up to 7 shares,
  sorted largest first with value labels; panel 1 navy, panel 2 bright blue. For "how a total splits by category".
- matrix: a 2x2 map of up to 14 named points on two axes (0 to 1), quadrant names, one highlighted quadrant, and
  a notes column of up to 4 bold-led sentences. For positioning stakeholders, options or risks on two dimensions.

Brand (October 2025 guidelines and the templates): Open Sans from the theme (no font is set), navy #0C2B82 text and
figures, the templates' bright blue #12A6E6 for heads and labels, #E7F6FC for a highlighted area, 0.75 pt rules,
flat shapes, native charts with value labels and no gridlines. Big figures follow the fact sheet's KPI style: a big
number with a small label."""
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_TICK_MARK
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Pt
from lxml import etree

NAVY, BRIGHT, PALE_HI, WHITE = "0C2B82", "12A6E6", "E7F6FC", "FFFFFF"
KINDS = ("stat_columns", "ranked_bars", "matrix")


def _rgb(h):
    return RGBColor.from_string(h)


def _strip_style(shape):
    for st in shape._element.findall(qn("p:style")):
        shape._element.remove(st)
    return shape


def _box(slide, name, x, y, w, h, paras, anchor=MSO_ANCHOR.TOP, align=PP_ALIGN.LEFT):
    """A text box at pt coordinates. paras: [[(text, size, bold, colour, spacing_or_None), ...], ...] one list of runs
    per paragraph."""
    tb = slide.shapes.add_textbox(Pt(x), Pt(y), Pt(w), Pt(h))
    tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    for n, runs in enumerate(paras):
        p = tf.paragraphs[0] if n == 0 else tf.add_paragraph()
        p.alignment = align
        if n:
            p.space_before = Pt(6)
        for text, size, bold, colour, spc in runs:
            r = p.add_run()
            r.text = text
            r.font.size, r.font.bold = Pt(size), bold
            r.font.color.rgb = _rgb(colour)
            if spc:
                r._r.get_or_add_rPr().set("spc", str(spc))
    return tb


def _line(slide, name, x1, y1, x2, y2, colour=NAVY, width=0.5, dash=False, arrow=False):
    c = _strip_style(slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Pt(x1), Pt(y1), Pt(x2), Pt(y2)))
    c.name = name
    c.line.color.rgb = _rgb(colour)
    c.line.width = Pt(width)
    if dash:
        c.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    if arrow:
        ln = c.line._get_or_add_ln()
        etree.SubElement(ln, qn("a:tailEnd"), type="triangle", w="med", len="med")
    return c


def _shape(slide, name, kind, x, y, w, h, fill):
    s = _strip_style(slide.shapes.add_shape(kind, Pt(x), Pt(y), Pt(w), Pt(h)))
    s.name = name
    s.fill.solid()
    s.fill.fore_color.rgb = _rgb(fill)
    s.line.fill.background()
    return s


def content_box(slide):
    """(left, top, right, bottom) in pt: the title's left edge, below the title, the source line's right edge, above
    the source line, as the template places them."""
    title = next(p for p in slide.placeholders if p.placeholder_format.idx == 0)
    src = next((p for p in slide.placeholders if p.placeholder_format.idx == 16), None)
    left = title.left / 12700
    right = (src.left + src.width) / 12700 if src is not None else 924
    top = max(119.0, (title.top + title.height) / 12700 + 4)
    bottom = (src.top / 12700 - 8) if src is not None else 490
    return left, top, right, bottom


COLUMN_LAYOUTS = {2: ("Two Column Comparison", "Highlights, Risks & Mitigations"), 3: ("Three Column Comparison", "Quarterly Performance"),
                  4: ("Four Column Comparison",)}


def grid_columns(slide, n, L, R):
    """[(x, w)] for n columns, read from the heads of the template's own n-column layout so pattern columns sit on
    the template's column guides; computed with the layouts' 23 pt gutter when the template has no such layout."""
    by_name = {l.name: l for l in slide.slide_layout.slide_master.slide_layouts}
    for name in COLUMN_LAYOUTS.get(n, ()):
        lay = by_name.get(name)
        if lay is None:
            continue
        boxes = sorted({(p.left / 12700, p.width / 12700) for p in lay.placeholders
                        if p.placeholder_format.type is not None and p.placeholder_format.type.name in ("BODY", "OBJECT")
                        and p.placeholder_format.idx not in (0, 16, 17) and p.height / 12700 < 60 and p.width / 12700 < (R - L) / n + 40})
        if len(boxes) >= n:
            return [(round(x, 1), round(w, 1)) for x, w in boxes[:n]]
    gut = 23
    w = (R - L - gut * (n - 1)) / n
    return [(L + k * (w + gut), w) for k in range(n)]


def _need(cond, msg):
    if not cond:
        raise ValueError(msg)


def stat_columns(slide, columns, footnote=None, lead=None):
    _need(2 <= len(columns) <= 4, "stat_columns takes 2 to 4 columns, got %d" % len(columns))
    L, T, R, B = content_box(slide)
    for c in columns:
        _need(c.get("head") and c.get("figure"), "each stat column needs a head and a figure")
        _need(len(str(c["figure"])) <= 12, "a figure is at most 12 characters: %r" % c["figure"])
        _need(len(c.get("body", "")) <= 200, "a column body is at most 200 characters: %r" % c.get("body", "")[:40])
        _need(len(c.get("caption", "")) <= 90, "a figure caption is at most 90 characters")
    if lead:
        _box(slide, "pattern:stat_columns:lead", L, T, R - L, 36, [[(lead, 14, False, NAVY, None)]])
        T += 44
    if footnote:
        B -= 26
        bold, _, rest = footnote.partition(":")
        runs = [(bold + ":", 10, True, NAVY, None), (rest, 10, False, NAVY, None)] if rest else [(footnote, 10, False, NAVY, None)]
        _box(slide, "pattern:stat_columns:footnote", L, B + 8, R - L, 18, [runs])
    n = len(columns)
    cols = grid_columns(slide, n, L, R)
    figure_size = 40 if n <= 3 else 32
    est = lambda text, w, size: max(1, -(-int(len(text) * size * 0.52) // int(w))) * size * 1.3
    has_body = any(c.get("body") for c in columns)
    body_h = max(est(c.get("body", "") or "x", w, 11) for c, (x, w) in zip(columns, cols)) if has_body else 0
    cap_h = max(est(c.get("caption", "") or "x", w, 11) for c, (x, w) in zip(columns, cols))
    block = 34 + (body_h + 26 if has_body else 8) + figure_size * 1.45 + cap_h  # head, body, figure, caption
    T += max(0.0, (B - T - block) * 0.38)  # a short block sits a little above the middle, not stuck to the top
    B = min(B, T + block + 28)             # rules run the height of the block
    fy = T + 34 + (body_h + 26 if has_body else 8)  # figures line up across columns
    for k, (c, (x, w)) in enumerate(zip(columns, cols)):
        _box(slide, "pattern:stat_columns:head%d" % (k + 1), x, T, w, 30, [[(c["head"], 14, True, BRIGHT, None)]])
        if c.get("body"):
            _box(slide, "pattern:stat_columns:body%d" % (k + 1), x, T + 34, w, body_h + 4, [[(c["body"], 11, False, NAVY, None)]])
        _box(slide, "pattern:stat_columns:figure%d" % (k + 1), x, fy, w, figure_size * 1.35, [[(str(c["figure"]), figure_size, True, NAVY, None)]])
        if c.get("caption"):
            _box(slide, "pattern:stat_columns:caption%d" % (k + 1), x, fy + figure_size * 1.45, w, 44, [[(c["caption"], 11, False, NAVY, None)]])
        if k:
            gap_x = (cols[k - 1][0] + cols[k - 1][1] + x) / 2
            _line(slide, "pattern:stat_columns:rule%d" % k, gap_x, T, gap_x, B)
    return slide


def _bar_chart(slide, name, x, y, w, h, items, colour):
    items = sorted(items, key=lambda it: -float(it[1]))
    data = CategoryChartData(number_format='0"%"')
    data.categories = [str(n) for n, _ in items]
    data.add_series("share", [float(v) for _, v in items])
    gf = slide.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Pt(x), Pt(y), Pt(w), Pt(h), data)
    gf.name = name
    ch = gf.chart
    ch.has_legend = False
    ch.has_title = False
    plot = ch.plots[0]
    plot.gap_width = 70
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.number_format, dl.number_format_is_linked = '0"%"', False
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    dl.font.size, dl.font.bold = Pt(10), True
    dl.font.color.rgb = _rgb(NAVY)
    s = plot.series[0]
    s.format.fill.solid()
    s.format.fill.fore_color.rgb = _rgb(colour)
    ca, va = ch.category_axis, ch.value_axis
    ca.reverse_order = True
    ca.major_tick_mark = XL_TICK_MARK.NONE
    ca.format.line.fill.background()
    ca.tick_labels.font.size = Pt(9)
    ca.tick_labels.font.color.rgb = _rgb(NAVY)
    va.visible = False
    va.has_major_gridlines = False
    va.minimum_scale, va.maximum_scale = 0, max(float(v) for _, v in items) * 1.18
    return gf


def ranked_bars(slide, panels, lead=None):
    _need(1 <= len(panels) <= 2, "ranked_bars takes 1 or 2 panels, got %d" % len(panels))
    L, T, R, B = content_box(slide)
    if lead:
        _box(slide, "pattern:ranked_bars:lead", L, T, R - L, 36, [[(lead, 14, False, NAVY, None)]])
        T += 44
    cols = grid_columns(slide, len(panels), L, R)
    for k, (p, (x, w)) in enumerate(zip(panels, cols)):
        items = p.get("items") or []
        _need(1 <= len(items) <= 7, "a ranked_bars panel takes 1 to 7 items, got %d" % len(items))
        _need(p.get("label"), "each ranked_bars panel needs a label")
        _box(slide, "pattern:ranked_bars:label%d" % (k + 1), x, T, w, 16, [[(p["label"].upper(), 12, True, BRIGHT, 100)]])
        if p.get("total"):
            _box(slide, "pattern:ranked_bars:total%d" % (k + 1), x, T + 16, w, 54, [[(str(p["total"]), 40, True, NAVY, None)]])
        cy = T + 86
        ch = min(B - cy, 30 + 38 * len(items))
        _bar_chart(slide, "pattern:ranked_bars:chart%d" % (k + 1), x, cy, w, ch, items, p.get("colour") or (NAVY if k == 0 else BRIGHT))
        if k:
            gap_x = (cols[k - 1][0] + cols[k - 1][1] + x) / 2
            _line(slide, "pattern:ranked_bars:rule", gap_x, T, gap_x, B)
    return slide


def matrix(slide, points, quadrants, x_label, y_label, notes=None, notes_head="What the map shows", highlight=0):
    """quadrants: [top-left, top-right, bottom-left, bottom-right] names; points: [(name, x, y)] with x, y in 0..1
    (x = the horizontal axis, y = the vertical axis, up is high); highlight: index of the quadrant to shade or None;
    notes: [(bold lead, sentence)]."""
    _need(len(quadrants) == 4, "matrix takes four quadrant names")
    _need(1 <= len(points) <= 14, "matrix takes 1 to 14 points, got %d" % len(points))
    _need(not notes or len(notes) <= 4, "matrix takes at most 4 notes")
    for nm, px, py in points:
        _need(0 <= float(px) <= 1 and 0 <= float(py) <= 1, "point %r is outside 0..1" % nm)
    L, T, R, B = content_box(slide)
    map_r = L + (R - L) * (0.62 if notes else 1.0)
    ax, ay, ab, ar = L + 18, T + 22, B - 30, map_r - 12            # plot box: left, top, bottom, right
    mx, my = (ax + ar) / 2, (ay + ab) / 2
    _box(slide, "pattern:matrix:ylabel", L, T, map_r - L, 16, [[(y_label, 10, True, NAVY, None)]])
    _box(slide, "pattern:matrix:xlabel", ax, ab + 10, ar - ax, 16, [[(x_label, 10, True, NAVY, None)]], align=PP_ALIGN.CENTER)
    boxes = [(ax, ay, mx, my), (mx, ay, ar, my), (ax, my, mx, ab), (mx, my, ar, ab)]
    if highlight is not None:
        x1, y1, x2, y2 = boxes[highlight]
        _shape(slide, "pattern:matrix:highlight", MSO_SHAPE.RECTANGLE, x1, y1, x2 - x1, y2 - y1, PALE_HI)
    _line(slide, "pattern:matrix:yaxis", ax, ab, ax, ay - 6, arrow=True)
    _line(slide, "pattern:matrix:xaxis", ax, ab, ar + 6, ab, arrow=True)
    _line(slide, "pattern:matrix:xmid", ax, my, ar, my, colour="A3A7AA", dash=True)
    _line(slide, "pattern:matrix:ymid", mx, ay, mx, ab, colour="A3A7AA", dash=True)
    for k, (q, (x1, y1, x2, y2)) in enumerate(zip(quadrants, boxes)):
        _box(slide, "pattern:matrix:quadrant%d" % (k + 1), x1 + 8, y1 + 6, x2 - x1 - 16, 16, [[(q.upper(), 12, True, BRIGHT, 100)]])
    pw, ph = ar - ax, ab - ay
    taken = [(x1 + 6, y1 + 4, x1 + 8 + len(q) * 8.2, y1 + 24) for q, (x1, y1, x2, y2) in zip(quadrants, boxes)]
    taken += [(mx - 2, ay, mx + 2, ab), (ax, my - 2, ar, my + 2)]  # labels never cross the dashed midlines
    dots = []
    for nm, px, py in points:
        cx, cy = ax + float(px) * pw, ab - float(py) * ph
        dots.append((cx, min(max(cy, ay + 28), ab - 10)))               # keep clear of the quadrant names and the axis
    taken += [(cx - 5, cy - 5, cx + 5, cy + 5) for cx, cy in dots]
    hit = lambda a, b: a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
    for k, ((nm, px, py), (cx, cy)) in enumerate(zip(points, dots)):
        _shape(slide, "pattern:matrix:dot%d" % (k + 1), MSO_SHAPE.OVAL, cx - 4, cy - 4, 8, 8, NAVY)
        lw = len(nm) * 5.6 + 6                                           # 9.5 pt bold Open Sans, about 0.59 em a glyph
        lw2 = max(70, lw * 0.56)                                           # the same label wrapped onto two lines
        options = []                                                     # beside the dot, centred on it, first
        for dy in (0, -9, 9, -16, 16):
            options += [(cx + 8, cy - 7 + dy, True, lw, 14), (cx - 8 - lw, cy - 7 + dy, False, lw, 14)]
        options += [(cx + 8, cy - 13, True, lw2, 26), (cx - 8 - lw2, cy - 13, False, lw2, 26)]
        def cost(o):
            r = (o[0], o[1], o[0] + o[3], o[1] + o[4])
            inside = o[0] >= ax + 2 and o[0] + o[3] <= ar - 2 and o[1] >= ay and o[1] + o[4] <= ab
            return (0 if inside else 1, sum(1 for t in taken if hit(r, t)))
        lx, ly, right, lw, lh = min(options, key=lambda o: (cost(o), options.index(o)))
        taken.append((lx, ly, lx + lw, ly + lh))
        _box(slide, "pattern:matrix:point%d" % (k + 1), lx, ly, lw, lh, [[(nm, 9.5, True, NAVY, None)]],
             align=PP_ALIGN.LEFT if right else PP_ALIGN.RIGHT)
    if notes:
        nx = map_r + 24
        paras = [[(notes_head.upper(), 12, True, BRIGHT, 100)]] + [[(lead + " ", 11, True, NAVY, None), (text, 11, False, NAVY, None)] for lead, text in notes]
        _box(slide, "pattern:matrix:notes", nx, T + 22, R - nx, B - T - 22, paras)
    return slide


DRAW = {"stat_columns": stat_columns, "ranked_bars": ranked_bars, "matrix": matrix}
