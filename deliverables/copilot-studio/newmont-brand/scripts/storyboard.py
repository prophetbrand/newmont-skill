#!/usr/bin/env python3
"""Compose a storyboard PNG of a proposed or built outline from the layout thumbnails in references/thumbs/: one
tile per slide, numbered, with the slide's plain-words description and title under it. Attach it to the question
reply beside the outline so the person sees the shape of each slide before answering, and to the delivery reply.
Usage: python3 scripts/storyboard.py <detailed_view|executive_summary> <out.png> "<Layout name>|<what it is: title>" ...
       python3 scripts/storyboard.py --plan plan.json <out.png>   (pattern slides use pattern:<kind>)
From the kit: d.storyboard(path) after the slides are added. Needs Pillow only."""
import json, os, sys, textwrap

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THUMBS = os.path.join(ROOT, "references", "thumbs")
COLS, GAP, PAD, BAND = 3, 18, 18, 58
NAVY, PALE, GREY = (12, 43, 130), (217, 232, 236), (163, 167, 170)


def _font(size):
    from PIL import ImageFont
    for p in ("/Library/Fonts/Open Sans.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Helvetica.ttc",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                pass
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def storyboard(template, items, out):
    """items: [(layout_name, caption)]; caption is the plain-words description and title. Returns the PNG path."""
    from PIL import Image, ImageDraw
    folder = os.path.join(THUMBS, template)
    with open(os.path.join(folder, "index.json"), encoding="utf-8") as f:
        index = json.load(f)["layouts"]
    missing = [name for name, _ in items if name not in index]
    if missing:
        raise ValueError("No thumbnail for layout(s): %s (run scripts/render_layout_thumbs.py)" % ", ".join(missing))
    first = Image.open(os.path.join(folder, index[items[0][0]]["file"]))
    tw, th = first.size
    rows = -(-len(items) // COLS)
    W = PAD * 2 + COLS * tw + (COLS - 1) * GAP
    H = PAD * 2 + rows * (th + BAND) + (rows - 1) * GAP
    img = Image.new("RGB", (W, H), "white")
    draw = ImageDraw.Draw(img)
    f_num, f_cap = _font(13), _font(12)
    for k, (name, caption) in enumerate(items):
        r, c = divmod(k, COLS)
        x = PAD + c * (tw + GAP)
        y = PAD + r * (th + BAND + GAP)
        thumb = Image.open(os.path.join(folder, index[name]["file"])).convert("RGB")
        img.paste(thumb, (x, y))
        draw.rectangle([x, y, x + tw - 1, y + th - 1], outline=GREY, width=1)
        draw.rectangle([x, y + th, x + tw - 1, y + th + BAND - 1], fill=PALE)
        draw.text((x + 8, y + th + 6), "%d" % (k + 1), fill=NAVY, font=f_num)
        lines = textwrap.wrap(caption, width=max(18, int(tw / 7.2)))[:3]
        for i, line in enumerate(lines):
            draw.text((x + 28, y + th + 6 + i * 15), line, fill=NAVY, font=f_cap)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    img.save(out, "PNG", optimize=True)
    return out


def main():
    if len(sys.argv) == 4 and sys.argv[1] == "--plan":  # storyboard.py --plan plan.json out.png
        plan = json.load(open(sys.argv[2], encoding="utf-8"))
        items = [(s["use"], ("%s: %s" % (s.get("content", ""), s.get("title", ""))).strip(": ")) for s in plan["slides"]]
        print(storyboard(plan["template"], items, sys.argv[3]))
        return
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    template, out = sys.argv[1], sys.argv[2]
    items = []
    for arg in sys.argv[3:]:
        layout, _, caption = arg.partition("|")
        items.append((layout.strip(), caption.strip() or layout.strip()))
    print(storyboard(template, items, out))


if __name__ == "__main__":
    main()
