#!/usr/bin/env python3
"""Render one small thumbnail per layout of each template into references/thumbs/<template>/<slug>.jpg, with an
index.json (layout name -> file). The thumbnail is the template's own sample slide for that layout (the last one
listed in references/template-sample-slides.md, since later samples carry real content rather than guidance pages);
a layout without a sample is rendered empty, with its placeholder prompts. storyboard.py composes these into a
preview of a proposed outline. Needs LibreOffice (soffice) and pymupdf; run from the repo root after a template
changes: python3 scripts/render_layout_thumbs.py [--width 360] [--quality 60]"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, pathlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brand_sources

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLES = os.path.join(ROOT, "references", "template-sample-slides.md")
OUT = os.path.join(ROOT, "references", "thumbs")
SKIP = re.compile(r"guidance|tips|welcome|how to|explaining|divider \"|template cover|do's|dont", re.I)


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def sample_map(section_title):
    """layout name -> sample slide number for one template's section of the reference."""
    text = open(SAMPLES, encoding="utf-8").read()
    parts = re.split(r"(?m)^## ", text)
    sec = next((p for p in parts if p.startswith(section_title)), "")
    found = {}
    for n, layout, desc in re.findall(r"(?m)^(\d+)\. `([^`]+)` — (.*)$", sec):
        if SKIP.search(desc) and layout in found:
            continue
        found[layout] = int(n)  # later samples win: they carry content, not guidance
    return found


def soffice():
    exe = shutil.which("soffice") or "/Applications/LibreOffice.app/Contents/MacOS/soffice"
    if not os.path.exists(exe):
        raise SystemExit("LibreOffice (soffice) not found")
    return exe


def to_pdf(pptx, workdir):
    profile = pathlib.Path(workdir, "lo-profile").as_uri()
    subprocess.run([soffice(), "-env:UserInstallation=" + profile, "--headless", "--convert-to", "pdf", "--outdir",
                    workdir, pptx], check=True, capture_output=True)
    return os.path.join(workdir, os.path.splitext(os.path.basename(pptx))[0] + ".pdf")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--width", type=int, default=360)
    ap.add_argument("--quality", type=int, default=60)
    a = ap.parse_args()
    import pymupdf
    from PIL import Image
    from pptx import Presentation
    for role in ("detailed_view", "executive_summary"):
        src = brand_sources.resolve([role])[role]
        path, fname = src["path"], src["file_name"]
        out = os.path.join(OUT, role)
        os.makedirs(out, exist_ok=True)
        samples = sample_map(fname)
        prs = Presentation(path)
        layouts = [l.name for l in prs.slide_masters[0].slide_layouts]
        with tempfile.TemporaryDirectory() as tmp:
            sample_pdf = to_pdf(path, tmp)
            # layouts without a sample: one empty slide each, in a second deck
            missing = [l for l in layouts if l not in samples]
            blank = Presentation(path)
            for sid in list(blank.slides._sldIdLst):  # drop the samples, keep the layouts
                blank.part.drop_rel(sid.rId); blank.slides._sldIdLst.remove(sid)
            for name in missing:
                blank.slides.add_slide(next(l for l in blank.slide_masters[0].slide_layouts if l.name == name))
            bpath = os.path.join(tmp, "blank.pptx"); blank.save(bpath)
            blank_pdf = to_pdf(bpath, tmp) if missing else None
            index = {}
            with pymupdf.open(sample_pdf) as sdoc, (pymupdf.open(blank_pdf) if blank_pdf else pymupdf.open()) as bdoc:
                for name in layouts:
                    if name in samples:
                        page, source = sdoc[samples[name] - 1], "sample %d" % samples[name]
                    else:
                        page, source = bdoc[missing.index(name)], "empty layout"
                    pix = page.get_pixmap(dpi=72)
                    img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
                    img = img.resize((a.width, round(pix.height * a.width / pix.width)), Image.LANCZOS)
                    f = slug(name) + ".jpg"
                    img.save(os.path.join(out, f), "JPEG", quality=a.quality, optimize=True)
                    index[name] = {"file": f, "source": source}
        with open(os.path.join(out, "index.json"), "w", encoding="utf-8") as fh:
            json.dump({"template": role, "file": fname, "version": src["version"], "layouts": index}, fh, indent=1, ensure_ascii=False)
        size = sum(os.path.getsize(os.path.join(out, f)) for f in os.listdir(out))
        print("%s: %d layouts, %d from samples, %.1f KB" % (role, len(index), sum(1 for v in index.values() if v["source"].startswith("sample")), size / 1e3))


if __name__ == "__main__":
    main()
