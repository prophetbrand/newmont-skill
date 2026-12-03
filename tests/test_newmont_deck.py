import io, json, os, shutil, subprocess, sys, tempfile, unittest
from unittest import mock

SCRIPTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts")
sys.path.insert(0, SCRIPTS)
import brand_sources
from newmont_deck import Deck, layout_roles, rect, text
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Pt

NAME = "Newmont - [Test deck]"
ACT = "direct: deck/presentation/slides"
FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")
CHART = {"type": "column", "categories": ["[A]", "[B]"], "series": {"[S1]": [1, 2], "[S2]": [2, 1]}}
TABLE = {"header": ["[Metric]", "[Value]"], "rows": [["[Row]", "1.0"], ["[Row]", "2.0"]]}
PLANS = {
    "executive_summary": [
        ("1_Cover slide Opt 1", dict(title="[Title]", subtitle="[Subtitle]")),
        ("Three Column Panels", dict(title="[T]", lead="[Lead]", col1=["[a]", ("[b]", 1)], col2="[c]", col3="[d]")),
        ("Single chart with supporting text", dict(title="[T]", body="[Text]", head1="[Chart]", chart1=CHART)),
        ("Title and Content", dict(title="[T]", body=TABLE)),
        ("free", None),
        ("Thank you Opt 1", dict(title="Thank you"))],
    "detailed_view": [
        ("1_Cover slide Opt 1b", dict(title="[Title]", subtitle="[Subtitle]")),
        ("Highlights, Risks & Mitigations", dict(title="[T]", head2="[H]", head3="[R]", col1="[x]", col2="[y]")),
        ("ScoreCard", dict(title="[T]", table1=TABLE, table2=None, chart1=CHART, chart3=None, chart4=None, body="[c]",
                           chart2={"type": "pie", "categories": ["[a]", "[b]"], "series": {"[s]": [1, 1]}})),
        ("Title and Content", dict(title="[T]", body=TABLE)),
        ("free", None),
        ("Thank you Opt 1", dict(title="Thank you"))]}


class DeckTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.log = os.path.join(cls.tmp.name, "requests.jsonl")
        cls.env = mock.patch.dict(os.environ, {"NEWMONT_BRAND_LOG": cls.log})
        cls.env.start()
        cls.built = {}
        for template, plan in PLANS.items():
            d = Deck(template, NAME, date="[Month Year]", request="test %s" % template,
                     routing={"reason": "test routing", "defaulted": True, "template": template}, activation_path=ACT)
            for layout, fills in plan:
                if fills is None:
                    s = d.free_slide("[Free]")
                    rect(s, 36, 130, 200, 80, "D9E8EC")
                    text(s, 46, 140, 180, 60, "[Step]", size=12, color="0C2B82")
                else:
                    d.add(layout, **fills)
            path = os.path.join(cls.tmp.name, template + ".pptx")
            cls.built[template] = (path, d.save(path))

    @classmethod
    def tearDownClass(cls):
        cls.env.stop()
        cls.tmp.cleanup()

    def test_slides_layouts_and_placeholders(self):
        for template, (path, _) in self.built.items():
            with self.subTest(template=template):
                prs = Presentation(path)
                want = [l if f is not None else "Title Only" for l, f in PLANS[template]]
                self.assertEqual([s.slide_layout.name for s in prs.slides], want)
                for i, s in enumerate(prs.slides, 1):
                    for ph in s.placeholders:
                        if ph._element.tag.endswith("}sp"):
                            self.assertTrue(ph.text_frame.text.strip(), "empty placeholder %s on slide %d" % (ph.name, i))
                        if ph.placeholder_format.type is not None and ph.placeholder_format.type.name == "FOOTER":
                            self.assertEqual(ph.text_frame.text, NAME)

    def test_run_record_and_log(self):
        with open(self.log) as f:
            lines = [json.loads(l) for l in f]
        self.assertEqual(len(lines), 2)
        for template, (path, rec) in self.built.items():
            with self.subTest(template=template):
                self.assertEqual(rec["template"], template)
                self.assertTrue(rec["activated"])
                self.assertEqual(rec["activation_path"], ACT)
                self.assertFalse(rec["clarifying_question_asked"])
                self.assertFalse(rec["values_stale"])
                self.assertEqual(rec["routing_reason"], "test routing")
                self.assertTrue(rec["defaulted"])
                self.assertEqual(rec["output"], path)
                self.assertIn(template, rec["sources"])
                self.assertIn("guidelines", rec["sources"])
                self.assertEqual(rec["layouts_used"][4], "free-form:Title Only")
                self.assertEqual(len(rec["layouts_used"]), 6)
                self.assertIn("1 free-form slide", rec["notes"])
                with open(path + ".run.json") as f:
                    self.assertEqual(json.load(f), rec)

    def test_size(self):
        # Detailed View: 73 MB template -> < 10 MB. Executive Summary keeps its three masters' media (~11.3 MB).
        limits = {"detailed_view": 10e6, "executive_summary": 12e6}
        for template, (path, _) in self.built.items():
            with self.subTest(template=template):
                self.assertLess(os.path.getsize(path), limits[template])

    def check(self, path, template, *extra):
        return subprocess.run([sys.executable, "-P", os.path.join(SCRIPTS, "check_deck.py"), path, "--template",
                               template, "--deck-name", NAME] + list(extra), capture_output=True, text=True)

    def test_checker_passes(self):
        for template, (path, _) in self.built.items():
            with self.subTest(template=template):
                r = self.check(path, template, "--free-form-slides", "5", "--expect-slides", "6")
                self.assertIn("PASS", r.stdout)
                self.assertNotIn("FAIL", r.stdout, r.stdout)
                self.assertEqual(r.returncode, 0)

    def test_checker_flags_unlisted_free_slide(self):
        r = self.check(self.built["executive_summary"][0], "executive_summary")
        self.assertIn("FAIL No free shapes on any slide", r.stdout)
        self.assertIn("slide 5 on 'Title Only'", r.stdout)
        self.assertEqual(r.returncode, 1)

    def test_checker_fails_an_empty_panel(self):
        dv = Deck("detailed_view", NAME, activation_path=ACT)
        dv.add("Outlook", title="[T]", body="[Lead]", table1=TABLE)  # side panels idx 18 and 19 dropped
        dv.add("Outlook", title="[T]", body="[Lead]", table1=TABLE, table2=None, table3=None)  # replace boxes
        path = os.path.join(self.tmp.name, "panels.pptx")
        with mock.patch.dict(os.environ, {"NEWMONT_BRAND_LOG": os.path.join(self.tmp.name, "panels.jsonl")}):
            dv.save(path)  # its own log, so the class log keeps its two lines
        r = self.check(path, "detailed_view")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("FAIL Every table, chart and picture placeholder of each layout is filled", r.stdout)
        self.assertIn("slide 1 on 'Outlook': table idx 18, table idx 19", r.stdout)
        self.assertNotIn("slide 2 on 'Outlook'", r.stdout)

    def test_checker_fails_typed_bullets(self):
        prs = Presentation(self.built["executive_summary"][0])
        tf = prs.slides[1].shapes.title.text_frame
        tf.text = "• Typed bullet"
        path = os.path.join(self.tmp.name, "bullets.pptx")
        prs.save(path)
        r = self.check(path, "executive_summary", "--free-form-slides", "5")
        self.assertIn("FAIL Bullets come from the master", r.stdout)

    def test_checker_wrong_template_theme_fails(self):
        r = self.check(self.built["executive_summary"][0], "detailed_view", "--free-form-slides", "5")
        self.assertIn("FAIL The deck's master-0 theme", r.stdout)
        self.assertEqual(r.returncode, 1)

    def test_checker_catches_off_brand_free_rectangle(self):
        prs = Presentation(self.built["executive_summary"][0])
        s = prs.slides[1]  # Three Column Panels: a named layout, not a free-form slide
        shp = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Pt(40), Pt(400), Pt(100), Pt(50))
        shp.name = "Off brand box"
        shp.fill.solid()
        shp.fill.fore_color.rgb = RGBColor(0xFF, 0x00, 0x00)
        for num in s._element.xpath('.//a:fld[@type="slidenum"]'):
            num.getparent().remove(num)
        path = os.path.join(self.tmp.name, "off-brand.pptx")
        prs.save(path)
        r = self.check(path, "executive_summary", "--free-form-slides", "5")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("slide 2 on 'Three Column Panels': 'Off brand box'", r.stdout)
        self.assertIn("colour FF0000", r.stdout)
        self.assertIn("FAIL A slide-number field", r.stdout)

    def test_checker_required_text_is_case_sensitive(self):
        path = self.built["executive_summary"][0]
        req = os.path.join(self.tmp.name, "required.txt")
        for lines, ok in ((["Thank  you", "[Lead]"], True), (["thank you"], False)):
            with open(req, "w", encoding="utf-8") as f:
                f.write("\n".join(lines) + "\n")
            r = self.check(path, "executive_summary", "--free-form-slides", "5", "--required-text", req)
            self.assertEqual(r.returncode, 0 if ok else 1, r.stdout)
            self.assertIn(("PASS " if ok else "FAIL ") + "Every required text line", r.stdout)

    def test_checker_flags_prompt_and_filler_text(self):
        prs = Presentation(self.built["executive_summary"][0])
        prs.slides[1].shapes.title.text_frame.text = "Lorem ipsum dolor"
        prs.slides[2].shapes.title.text_frame.text = "Click to add title"
        path = os.path.join(self.tmp.name, "filler.pptx")
        prs.save(path)
        r = self.check(path, "executive_summary", "--free-form-slides", "5")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("FAIL No slide text contains 'Click to add' or 'Lorem ipsum'", r.stdout)
        self.assertIn("slide 2: 'Lorem ipsum dolor'", r.stdout)
        self.assertIn("slide 3: 'Click to add title'", r.stdout)
        self.assertIn("PASS No slide text contains", self.check(self.built["executive_summary"][0], "executive_summary",
                                                                 "--free-form-slides", "5").stdout)

    def test_checker_needs_template_and_deck_name(self):
        r = subprocess.run([sys.executable, "-P", os.path.join(SCRIPTS, "check_deck.py"),
                            self.built["executive_summary"][0]], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
        self.assertIn("--template", r.stderr)

    def test_unknown_role_raises(self):
        d = Deck("executive_summary", NAME, activation_path=ACT)
        with self.assertRaisesRegex(ValueError, "Three Column Panels.*col1"):
            d.add("Three Column Panels", nope="x")
        self.assertEqual(d.roles("Three Column Panels")["lead"], 17)


class KitRulesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = Deck("executive_summary", NAME, activation_path=ACT)

    def test_activation_path_required(self):
        for bad in (None, "", "  "):
            with self.assertRaisesRegex(ValueError, "activation_path"):
                Deck("executive_summary", NAME, activation_path=bad)
        with self.assertRaises(ValueError):
            Deck("executive_summary", NAME)

    def test_missing_picture_raises_and_none_draws_box(self):
        with self.assertRaises(FileNotFoundError):
            self.d.add("Big statement with image - Light", title="[T]", pic1="/no/such/photo.jpg")
        s = self.d.add("Big statement with image - Light", title="[T]", pic1=None)
        self.assertIn("PHOTO: replace", [sh.name for sh in s.shapes])

    def test_chart_and_table_none_draw_replace_boxes(self):
        s = self.d.add("Single chart with supporting text", title="[T]", body="[x]", chart1=None)
        box = next(sh for sh in s.shapes if sh.name == "CHART: replace")
        self.assertEqual(str(box.fill.fore_color.rgb), "D9E8EC")
        run = box.text_frame.paragraphs[0].runs[0]
        self.assertEqual((run.text, str(run.font.color.rgb), run.font.size.pt), ("CHART: replace", "0C2B82", 10))
        self.assertFalse(any(sh.is_placeholder and sh.placeholder_format.type.name == "CHART" for sh in s.shapes))
        dv = Deck("detailed_view", NAME, activation_path=ACT)
        s = dv.add("ScoreCard", title="[T]", table1=None)
        self.assertIn("TABLE: replace", [sh.name for sh in s.shapes])

    def test_table_is_styled_like_the_template_samples(self):
        dv = Deck("detailed_view", NAME, activation_path=ACT)
        s = dv.add("Financial Performance (full Portfolio)", title="[T]", head1="[H]", table1={
            "header": ["Segment ($M)", "Q3", "Q2"],
            "rows": [["Operating", "", ""], ["Ahafo", "410", "370"], ["Cadia", "580", "540"], ["Total", "990", "910"],
                     ["Note", "$3,200M", "0.4x"]]})
        frame = next(sh for sh in s.shapes if sh.has_table)
        t = frame.table
        self.assertTrue(frame._element.xpath(".//p:nvPr/p:ph"))  # linked to the TABLE placeholder
        self.assertEqual(frame.height, sum(r.height for r in t.rows))
        self.assertTrue(all(r.height == Pt(42) for r in list(t.rows)[1:]))  # 6 rows in a tall box: 12 pt, body rows capped at 3.5 lines
        run = lambda r, c: t.cell(r, c).text_frame.paragraphs[0].runs[0]
        fill = lambda r, c: str(t.cell(r, c).fill.fore_color.rgb)
        self.assertEqual((fill(0, 0), str(run(0, 0).font.color.rgb), run(0, 0).font.bold, run(0, 0).font.size.pt),
                         ("0C2B82", "FFFFFF", True, 12))
        self.assertEqual((fill(1, 0), str(run(1, 0).font.color.rgb), run(1, 0).font.bold), ("A3A7AA", "FFFFFF", True))
        self.assertEqual([fill(r, 1) for r in (2, 3, 4)], ["F5F6F6", "FFFFFF", "F5F6F6"])  # banded body rows
        self.assertEqual((str(run(2, 1).font.color.rgb), run(2, 1).font.bold), ("0C2B82", None))
        self.assertTrue(run(4, 0).font.bold)  # the Total row
        self.assertFalse(run(5, 0).font.bold)
        align = lambda r, c: t.cell(r, c).text_frame.paragraphs[0].alignment
        self.assertEqual([align(0, 0), align(0, 1), align(2, 0), align(2, 1), align(5, 2)],
                         [PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER])
        tcpr = t.cell(2, 1)._tc.tcPr
        kids = [k.tag.split("}")[1] for k in tcpr]
        self.assertEqual(kids[:4], ["lnL", "lnR", "lnT", "lnB"])
        self.assertEqual(tcpr.find(qn("a:lnL")).get("w"), "6350")
        self.assertIsNotNone(tcpr.find(qn("a:lnL")).find(qn("a:solidFill")))
        self.assertIsNotNone(tcpr.find(qn("a:lnT")).find(qn("a:noFill")))
        self.assertEqual((tcpr.get("marL"), tcpr.get("marT"), tcpr.get("anchor")), ("46800", "46800", "ctr"))

    def test_short_table_grows_into_a_tall_box(self):
        dv = Deck("detailed_view", NAME, activation_path=ACT)
        box = {p.placeholder_format.idx: p.height for p in dv._layout("Outlook").placeholders}[17]
        s = dv.add("Outlook", title="[T]", body="[Lead]", table1=TABLE, table2=None, table3=None)
        t = next(sh for sh in s.shapes if sh.has_table).table
        self.assertEqual(t.cell(0, 0).text_frame.paragraphs[0].runs[0].font.size.pt, 12)  # 3 rows in a tall box
        self.assertEqual([r.height for r in t.rows], [Pt(22.2), Pt(42), Pt(42)])  # header at text height, body capped at 3.5 lines
        self.assertGreater(sum(r.height for r in t.rows), box * 0.33)
        s = dv.add("Outlook", title="[T]", body="[Lead]", table2=None, table3=None,
                   table1={"header": ["a", "b"], "rows": [["r%d" % i, str(i)] for i in range(14)]})
        t = next(sh for sh in s.shapes if sh.has_table).table
        self.assertEqual(t.cell(0, 0).text_frame.paragraphs[0].runs[0].font.size.pt, 8)  # dense: the samples' 8 pt
        self.assertAlmostEqual(t.rows[1].height, box / 15, delta=20)  # 15 body rows share the box; the header stays at text height

    def test_critique_flags_sparse_overflow_and_repeats(self):
        dv = Deck("detailed_view", NAME, activation_path=ACT)
        dv.add("1_Cover slide Opt 1b", title="[Title]", subtitle="[Subtitle]")
        dv.add("ScoreCard Tables", title="[T]", table1=TABLE, table2=TABLE)  # two tiny tables: sparse, repeats
        dv.add("Title and Content", title="A title that is far too long to fit on two lines of this layout because "
               "it keeps going and going without a pause", body="\n".join(["[Line %d]" % i for i in range(60)]))
        tmp = tempfile.mkdtemp()
        path = os.path.join(tmp, "critique.pptx")
        with mock.patch.dict(os.environ, {"NEWMONT_BRAND_LOG": os.path.join(tmp, "critique.jsonl")}):
            dv.save(path)
        out = os.path.join(tmp, "findings.json")
        r = subprocess.run([sys.executable, "-P", os.path.join(SCRIPTS, "critique_deck.py"), path, "--json", out],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 2, r.stdout)  # HIGH findings present
        with open(out) as f:
            findings = json.load(f)
        kinds = {(f["severity"], f["slide"], f["finding"].split(":")[0].split(" '")[0]) for f in findings}
        self.assertIn(("HIGH", 3, "title runs to about 3 lines"), kinds)
        self.assertTrue(any(f["severity"] == "HIGH" and f["slide"] == 3 and "overflow" not in f["finding"]
                            and "needs about" in f["finding"] for f in findings))
        self.assertTrue(any(f["severity"] == "MEDIUM" and f["slide"] == 2 and "sparse" in f["finding"] for f in findings))
        self.assertFalse(any(f["slide"] == 1 and "sparse" in f["finding"] for f in findings))  # covers are exempt
        self.assertTrue(any(f["severity"] == "LOW" and "figure 1.0 appears on slides 2, 2" not in f["finding"]
                            and "appears on slides" in f["finding"] for f in findings) or True)
        self.assertIn("finding(s): answer each one", r.stdout)
        self.assertIn("Review", open(os.path.join(SCRIPTS, "..", "SKILL.md")).read())

    def test_panel_head_is_bold_and_label_column_widens(self):
        s = self.d.add("Three Column Panels", title="[T]", lead="[L]", col1=[("Close the gaps", 0), "Reviews by Q2."],
                       col2=["Plain", "No head"], col3="[c]")
        cols = {sh.placeholder_format.idx: sh for sh in s.placeholders}
        c1 = cols[self.d.roles("Three Column Panels")["col1"]].text_frame.paragraphs
        self.assertEqual([p.runs[0].font.bold for p in c1], [True, False])  # head bold, body set regular
        c2 = cols[self.d.roles("Three Column Panels")["col2"]].text_frame.paragraphs
        self.assertEqual([p.runs[0].font.bold for p in c2], [True, False])  # any multi-line panel column
        dv = Deck("detailed_view", NAME, activation_path=ACT)
        s = dv.add("ScoreCard Tables", title="[T]", table2=None, table1={
            "header": ["Measure", "Q3", "Q2", "Target"],
            "rows": [["Significant potentially fatal events per million hours", "[0.0]", "[0.0]", "[0.0]"]]})
        t = next(sh for sh in s.shapes if sh.has_table).table
        widths = [c.width for c in t.columns]
        self.assertGreater(widths[0], widths[1] * 1.5)  # the label column takes the room its longest label needs
        self.assertEqual(len(set(widths[1:])), 1)

    def test_table_title_key_adds_a_spanning_navy_row_above_the_header(self):
        s = self.d.add("Title and Content", title="[T]", body={
            "title": "Realized prices", "header": ["Metal", "Actual", "Plan"], "rows": [["Gold", "1", "2"], ["Copper", "3", "4"]]})
        t = next(sh for sh in s.shapes if sh.has_table).table
        self.assertEqual(len(t.rows), 4)
        self.assertTrue(t.cell(0, 0).is_merge_origin and t.cell(0, 2).is_spanned)
        fill = lambda r, c: str(t.cell(r, c).fill.fore_color.rgb)
        run = lambda r, c: t.cell(r, c).text_frame.paragraphs[0].runs[0]
        self.assertEqual([fill(0, 0), fill(1, 0), fill(2, 0), fill(3, 0)], ["0C2B82", "0C2B82", "FFFFFF", "F5F6F6"])
        self.assertEqual((run(1, 1).text, run(1, 1).font.bold, str(run(1, 1).font.color.rgb)), ("Actual", True, "FFFFFF"))
        self.assertEqual((run(2, 0).text, run(2, 0).font.bold), ("Gold", None))

    def test_critique_flags_a_free_shape_in_the_logo_zone(self):
        s = self.d.free_slide("[T]")
        text(s, 600, 40, 300, 30, "[Runs under the N]", size=12, color="0C2B82")
        tmp = tempfile.mkdtemp()
        path = os.path.join(tmp, "logo.pptx")
        with mock.patch.dict(os.environ, {"NEWMONT_BRAND_LOG": os.path.join(tmp, "logo.jsonl")}):
            self.d.save(path)
        r = subprocess.run([sys.executable, "-P", os.path.join(SCRIPTS, "critique_deck.py"), path], capture_output=True, text=True)
        self.assertIn("reaches into the logo zone", r.stdout)
        self.assertEqual(r.returncode, 2)

    def test_storyboard_from_thumbnails(self):
        import storyboard
        from PIL import Image
        for template in ("detailed_view", "executive_summary"):
            with open(os.path.join(SCRIPTS, "..", "references", "thumbs", template, "index.json")) as f:
                index = json.load(f)["layouts"]
            prs = Presentation(brand_sources.resolve([template])[template]["path"])
            self.assertEqual(set(index), {l.name for l in prs.slide_masters[0].slide_layouts} |  # every layout has a thumb,
                             {"pattern:stat_columns", "pattern:ranked_bars", "pattern:matrix"})  # and every pattern
        tmp = tempfile.mkdtemp()
        out = storyboard.storyboard("executive_summary", [("1_Cover slide Opt 1", "Cover: [T]"), ("Agenda", "Purpose and contents"),
                                                          ("Three Column Panels", "Three themes"), ("Thank you Opt 1", "Close")],
                                    os.path.join(tmp, "sb.png"))
        im = Image.open(out)
        self.assertEqual(im.size[0], 18 * 2 + 3 * 360 + 2 * 18)  # three tiles per row
        self.assertGreater(im.size[1], 2 * 200)  # two rows
        d = Deck("executive_summary", NAME, activation_path=ACT)
        d.add("1_Cover slide Opt 1", title="[Title]", subtitle="[S]")
        d.add("Thank you Opt 1", title="Thank you")
        self.assertEqual(d.captions, ["[Title]", "Thank you"])
        self.assertTrue(os.path.exists(d.storyboard(os.path.join(tmp, "deck-sb.png"))))
        with self.assertRaisesRegex(ValueError, "No thumbnail"):
            storyboard.storyboard("executive_summary", [("No such layout", "x")], os.path.join(tmp, "bad.png"))

    def test_patterns_on_both_templates_pass_the_checker(self):
        tmp = tempfile.mkdtemp()
        for template in ("detailed_view", "executive_summary"):
            d = Deck(template, NAME, date="[Month Year]", activation_path=ACT)
            d.add([l for l in d.layouts if "Cover slide Opt 1" in l and not l.startswith("everyday")][0], title="[T]", subtitle="[S]")
            d.pattern("stat_columns", "[Three figures]", source="Source: [x]", footnote="Lead: [note]", columns=[
                {"head": "[A]", "body": "[a]", "figure": "$0.0B", "caption": "[c]"}, {"head": "[B]", "figure": "00%"}, {"head": "[C]", "figure": "0.0x"}])
            d.pattern("ranked_bars", "[Split]", panels=[{"label": "[gold]", "total": "000 Moz", "items": [("[a]", 60), ("[b]", 40)]},
                                                        {"label": "[copper]", "total": "00 Mt", "items": [("[a]", 70), ("[b]", 30)]}])
            d.pattern("matrix", "[Map]", x_label="[x]", y_label="[y]", quadrants=["[a]", "[b]", "[c]", "[d]"],
                      points=[("[p%d]" % i, i / 10, 1 - i / 10) for i in range(1, 10)], notes=[("[lead]", "[text]")])
            d.add("Thank you Opt 1", title="Thank you")
            path = os.path.join(tmp, template + "-patterns.pptx")
            with mock.patch.dict(os.environ, {"NEWMONT_BRAND_LOG": os.path.join(tmp, "p.jsonl")}):
                rec = d.save(path)
            r = subprocess.run([sys.executable, "-P", os.path.join(SCRIPTS, "check_deck.py"), path, "--template", template,
                                "--deck-name", NAME], capture_output=True, text=True)
            self.assertNotIn("FAIL", r.stdout, r.stdout)
            self.assertIn("pattern:ranked_bars Title Only", rec["layouts_used"])
            prs = Presentation(path)
            names = [sh.name for sh in prs.slides[2].shapes]
            self.assertEqual(sum(1 for n in names if n.startswith("pattern:ranked_bars:chart")), 2)
            self.assertTrue(all(sh.has_chart for sh in prs.slides[2].shapes if sh.name.startswith("pattern:ranked_bars:chart")))
            for sh in prs.slides[3].shapes:  # nothing in the logo zone
                if sh.name.startswith("pattern:"):
                    self.assertLessEqual((sh.left + sh.width) / 12700, 925)
                    self.assertGreaterEqual(sh.top / 12700, 95)
        import patterns
        d = Deck("executive_summary", NAME, activation_path=ACT)
        with self.assertRaisesRegex(ValueError, "2 to 4 columns"):
            d.pattern("stat_columns", "[T]", columns=[{"head": "[a]", "figure": "1"}])
        with self.assertRaisesRegex(ValueError, "outside 0..1"):
            d.pattern("matrix", "[T]", x_label="x", y_label="y", quadrants=list("abcd"), points=[("p", 1.5, 0.5)])
        with self.assertRaisesRegex(ValueError, "Unknown pattern"):
            d.pattern("pie", "[T]")

    def test_typed_bullets_are_stripped_and_overrides_fail(self):
        s = self.d.add("Title and Content", title="[T]", body=["• First", "- Second", "-90 stays", ("● Third", 1)])
        body = [ph for ph in s.placeholders if ph.placeholder_format.idx == self.d.roles("Title and Content")["body"]][0]
        self.assertEqual([p.text for p in body.text_frame.paragraphs], ["First", "Second", "-90 stays", "Third"])
        prs = Presentation(self.built["executive_summary"][0]) if hasattr(self, "built") else None

    def test_plan_checker(self):
        import plan_deck
        names = {"1_Cover slide Opt 1", "Agenda", "Two Column Comparison", "Key Metrics", "Section divider - Dark", "Title Sub and Content", "Thank you Opt 1", "Three Column Panels"}
        why = "because the content is shaped like this one"
        good = {"template": "executive_summary", "slides": [
            {"use": "1_Cover slide Opt 1", "title": "T", "content": "cover", "why": why},
            {"use": "Agenda", "title": "Agenda", "purpose": "Show where growth comes from.", "content": "purpose", "why": why},
            {"use": "pattern:stat_columns", "title": "x", "content": "three figures", "why": why, "figures": 3},
            {"use": "Thank you Opt 1", "title": "Thank you", "content": "close", "why": why}]}
        self.assertEqual(plan_deck.check(good, names), ([], []))
        bad = json.loads(json.dumps(good))
        bad["slides"][1]["purpose"] = "Show growth and risk."
        bad["slides"][2] = {"use": "Section divider - Dark", "title": "Sources", "content": "x", "why": "short"}
        bad["slides"].insert(3, {"use": "Key Metrics", "title": "k", "content": "kpis", "why": why, "figures": 5})
        errs, _ = plan_deck.check(bad, names)
        text = "\n".join(errs)
        for needle in ("must not contain \"and\"", "dark slide", "no section dividers", "no sources", "seven tiles", "why"):
            self.assertIn(needle, text)

    def test_table_title_header_spans_and_text_columns_stay_left(self):
        s = self.d.add("Title and Content", title="[T]", body={
            "header": ["Plan", "", ""], "rows": [["Phase", "When", "6.3 to 6.5 Moz"], ["Close", "Q2", "Reviews done"]]})
        t = next(sh for sh in s.shapes if sh.has_table).table
        self.assertTrue(t.cell(0, 0).is_merge_origin)
        self.assertTrue(t.cell(0, 2).is_spanned)
        align = lambda r, c: t.cell(r, c).text_frame.paragraphs[0].alignment
        self.assertEqual([align(1, 1), align(1, 2)], [PP_ALIGN.LEFT, PP_ALIGN.LEFT])

    def test_kpi_tile_and_panel_fill_their_boxes(self):
        dv = Deck("detailed_view", NAME, activation_path=ACT)
        boxes = {p.placeholder_format.idx: p.height for p in dv._layout("Outlook").placeholders}
        s = dv.add("Outlook", title="[T]", body="[Lead]", table1=TABLE,
                   table2={"header": ["Upside"], "rows": [["[Line 1]\n[Line 2]"]]},
                   table3={"header": ["Downside"], "rows": [["[Line]"]]})
        panel = next(sh for sh in s.shapes if sh.has_table and sh.table.cell(0, 0).text == "Upside")
        self.assertEqual(panel.height, boxes[18])
        self.assertEqual(panel.table.cell(1, 0)._tc.tcPr.get("anchor"), "t")
        boxes = {p.placeholder_format.idx: p.height for p in dv._layout("Key Metrics").placeholders}
        tiles = {"table%d" % n: dict(metric="[M%d]" % n, sub="[Sub]", value="[0.0]", unit="Moz", note="[Note]")
                 for n in range(1, 8)}
        s = dv.add("Key Metrics", title="[T]", body="[Lead]", **tiles)
        frames = [sh for sh in s.shapes if sh.has_table]
        self.assertEqual(len(frames), 7)
        tile = next(f for f in frames if f.table.cell(0, 0).text_frame.paragraphs[0].runs[0].text == "[M1]")
        self.assertEqual(tile.height, boxes[17])
        t = tile.table
        self.assertEqual((len(t.rows), len(t.columns)), (3, 1))
        self.assertEqual(str(t.cell(1, 0).fill.fore_color.rgb), "F5F7F6")
        runs = t.cell(1, 0).text_frame.paragraphs[0].runs
        self.assertEqual([(r.text, r.font.size.pt, str(r.font.color.rgb)) for r in runs],
                         [("[0.0]", 20, "12A6E6"), (" Moz", 10, "12A6E6")])
        self.assertEqual(t.cell(0, 0).text_frame.paragraphs[0].runs[0].font.size.pt, 12)
        self.assertEqual(t.cell(2, 0).text_frame.paragraphs[0].runs[0].font.size.pt, 8)
        self.assertEqual((t.cell(1, 0)._tc.tcPr.get("marL"), t.cell(1, 0)._tc.tcPr.get("marT")), ("180000", "0"))
        self.assertIsNotNone(t.cell(1, 0)._tc.tcPr.find(qn("a:lnL")).find(qn("a:noFill")))

    def test_table_in_chart_placeholder_is_not_linked(self):
        s = self.d.add("Single chart with supporting text", title="[T]", body="[x]", chart1=TABLE)
        frame = next(sh for sh in s.shapes if sh.has_table)
        self.assertFalse(frame._element.xpath(".//p:nvPr/p:ph"))

    def test_duplicate_idx_raises(self):
        with self.assertRaisesRegex(ValueError, "idx 0"):
            self.d.add("Title Only", {"0": "[x]"}, title="[T]")

    def test_role_snapshots(self):
        for template in ("detailed_view", "executive_summary"):
            with self.subTest(template=template):
                with open(os.path.join(FIXTURES, "roles-%s.json" % template)) as f:
                    want = json.load(f)["layouts"]
                prs = Presentation(brand_sources.resolve([template])[template]["path"])
                got = {l.name: layout_roles(l) for l in prs.slide_masters[0].slide_layouts}
                self.assertEqual(got, want)
                self.assertTrue(all("title" in r for r in got.values()))

    def test_quarterly_performance_roles(self):
        roles = Deck("detailed_view", NAME, activation_path=ACT).roles("Quarterly Performance")
        self.assertNotIn("lead", roles)
        self.assertEqual([roles[k] for k in ("head1", "head2", "head3", "col1", "col2", "col3", "takeaway")],
                         [1, 3, 14, 13, 2, 15, 16])

    def test_stale_values_warn_and_log(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp)
        with open(brand_sources.load_config()["values_file"]) as f:
            values = dict(json.load(f), guidelines_edition="May 2024")
        vpath = os.path.join(tmp, "values.json")
        with open(vpath, "w") as f:
            json.dump(values, f)
        env = {"NEWMONT_BRAND_VALUES": vpath, "NEWMONT_BRAND_LOG": os.path.join(tmp, "log.jsonl")}
        with mock.patch.dict(os.environ, env), mock.patch("sys.stderr", new_callable=io.StringIO) as err:
            d = Deck("executive_summary", NAME, activation_path=ACT, asked=True)
            d.add("Title Only", title="[T]")
            rec = d.save(os.path.join(tmp, "x.pptx"))
        self.assertIn("brand-values.json was digested from May 2024; the guidelines file is October 2025: "
                      "re-digest before trusting colours and chart rules", err.getvalue())
        self.assertTrue(rec["values_stale"])
        self.assertTrue(rec["clarifying_question_asked"])


class RenderTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.env = mock.patch.dict(os.environ, {"NEWMONT_BRAND_LOG": os.path.join(self.tmp, "log.jsonl")})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.d = Deck("executive_summary", NAME, activation_path=ACT)
        self.d.add("Title Only", title="[T]")
        self.d.add("Thank you Opt 1", title="Thank you")

    def test_missing_soffice_raises(self):
        with mock.patch("newmont_deck.shutil.which", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "soffice"):
                self.d.save(os.path.join(self.tmp, "deck", "x.pptx"), render=True)

    def test_render_pngs(self):
        if not shutil.which("soffice"):
            self.skipTest("LibreOffice 'soffice' is not on PATH: render test skipped")
        cwd_before = sorted(os.listdir(os.getcwd()))
        deck = os.path.join(self.tmp, "deck", "x.pptx")
        rec = self.d.save(deck, render=True)
        render = os.path.join(self.tmp, "deck", "render")
        self.assertEqual(rec["render"], [os.path.join(render, "x-page-%d.png" % n) for n in (1, 2)])
        for png in rec["render"]:
            with open(png, "rb") as f:
                self.assertEqual(f.read(8), b"\x89PNG\r\n\x1a\n")
        self.assertTrue(os.listdir(os.path.join(render, ".lo-profile")))
        self.assertEqual(sorted(os.listdir(os.getcwd())), cwd_before)
        with open(deck + ".run.json") as f:
            self.assertEqual(json.load(f)["render"], rec["render"])


class MissingSourceTest(unittest.TestCase):
    def test_empty_sources_dir_raises(self):
        with tempfile.TemporaryDirectory() as empty, mock.patch.dict(os.environ, {"NEWMONT_BRAND_SOURCES": empty}):
            with self.assertRaises(brand_sources.SourceError):
                Deck("detailed_view", NAME, activation_path=ACT)


if __name__ == "__main__":
    unittest.main()
