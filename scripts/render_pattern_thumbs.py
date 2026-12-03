#!/usr/bin/env python3
"""Render a thumbnail of each slide pattern on each template into references/thumbs/<template>/pattern-<kind>.jpg
and add `pattern:<kind>` to that folder's index.json, so storyboards can show pattern slides. Run after
render_layout_thumbs.py, from the repo root. Needs LibreOffice and pymupdf."""
import json, os, shutil, subprocess, sys, tempfile, pathlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from newmont_deck import Deck

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEMO = {
    "stat_columns": dict(title="[Three choices define the strategy]", columns=[
        {"head": "1. [First choice]", "body": "[One sentence of context for the first figure.]", "figure": "$0.0B", "caption": "[what the figure measures]"},
        {"head": "2. [Second choice]", "body": "[One sentence of context for the second figure.]", "figure": "00%", "caption": "[what the figure measures]"},
        {"head": "3. [Third choice]", "body": "[One sentence of context for the third figure.]", "figure": "$0.00B", "caption": "[what the figure measures]"}]),
    "ranked_bars": dict(title="[Reserves by region]", panels=[
        {"label": "[Gold reserves by region]", "total": "000 Moz", "items": [("[Region A]", 30), ("[Region B]", 25), ("[Region C]", 20), ("[Region D]", 18), ("[Region E]", 7)]},
        {"label": "[Copper reserves by region]", "total": "00 Mt", "items": [("[Region A]", 45), ("[Region B]", 27), ("[Region C]", 19), ("[Region D]", 9)]}]),
    "matrix": dict(title="[Stakeholders by influence and alignment]", x_label="[Alignment]", y_label="[Influence]",
                   quadrants=["[Engage first]", "[Partner]", "[Monitor]", "[Keep involved]"], highlight=0,
                   points=[("[Group A]", 0.15, 0.9), ("[Group B]", 0.35, 0.7), ("[Group C]", 0.7, 0.85), ("[Group D]", 0.85, 0.6),
                           ("[Group E]", 0.3, 0.3), ("[Group F]", 0.75, 0.25)],
                   notes=[("[Finding one]", "[what it means]"), ("[Finding two]", "[what it means]")]),
}


def main():
    import pymupdf
    from PIL import Image
    soffice = shutil.which("soffice") or "/Applications/LibreOffice.app/Contents/MacOS/soffice"
    for template in ("detailed_view", "executive_summary"):
        with tempfile.TemporaryDirectory() as tmp:
            os.environ["NEWMONT_BRAND_LOG"] = os.path.join(tmp, "log.jsonl")
            d = Deck(template, "Newmont – [Deck name]", activation_path="direct: deck/presentation/slides")
            for kind, spec in DEMO.items():
                spec = dict(spec)
                d.pattern(kind, spec.pop("title"), **spec)
            path = os.path.join(tmp, "patterns.pptx")
            d.save(path)
            subprocess.run([soffice, "-env:UserInstallation=" + pathlib.Path(tmp, "lo").as_uri(), "--headless", "--convert-to",
                            "pdf", "--outdir", tmp, path], check=True, capture_output=True, timeout=600)
            out = os.path.join(ROOT, "references", "thumbs", template)
            index_path = os.path.join(out, "index.json")
            index = json.load(open(index_path, encoding="utf-8"))
            with pymupdf.open(os.path.join(tmp, "patterns.pdf")) as doc:
                for page, kind in zip(doc, DEMO):
                    pix = page.get_pixmap(dpi=72)
                    im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
                    im = im.resize((360, round(pix.height * 360 / pix.width)), Image.LANCZOS)
                    f = "pattern-%s.jpg" % kind.replace("_", "-")
                    im.save(os.path.join(out, f), "JPEG", quality=60, optimize=True)
                    index["layouts"]["pattern:" + kind] = {"file": f, "source": "kit pattern"}
            with open(index_path, "w", encoding="utf-8") as fh:
                json.dump(index, fh, indent=1, ensure_ascii=False)
            print(template, "patterns:", ", ".join(DEMO))


if __name__ == "__main__":
    main()
