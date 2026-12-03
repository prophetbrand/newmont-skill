---
name: newmont-brand
description: Newmont's brand agent for decks. Use it whenever someone asks to create, build, draft, make, put together, update or redesign a PowerPoint, deck, presentation or slides, including indirect phrasing ("put this into slides for the QBR", "turn these notes into a few pages for the board", "a short presentation on X"). It picks the right approved Newmont template (Detailed View for business and performance reporting, Executive Summary for strategy and storytelling), builds every slide from that template's named layouts, applies the Brand Identity Guidelines (October 2025), and logs the activation, template choice and source versions. Also use it when a person explicitly asks for a Word document, Excel workbook, email or other Microsoft Office content "in the Newmont style" or "on-brand"; do not use it for Word, Excel or email requests that do not ask for Newmont branding, nor for non-Newmont work.
---

# Newmont brand agent (Microsoft 365 Copilot skill package)

**Sandbox check first.** Run `python3 -c "import pptx"` before anything else. If it fails, say this sandbox lacks python-pptx so the deck cannot be built here, and give the outline (layout and title) instead. Never draw slides by hand or with another library; never install packages (no network). pymupdf and LibreOffice are usually absent here: `brand_sources.py` then takes the guidelines edition from the file name, and you skip the render step and say so.

**Sources in this package** (`brand-sources/`): Brand Guidelines October 2025.pdf, October 2025 (sha 5d4380f98f04), images downsampled; Newmont_PPT Template_Detailed View_Feb_2026.pptx, Feb 2026 (sha b186e9dd0245), sample slides removed, picture originals removed, photos re-encoded; Newmont_PPT Template_Executive Summary_Feb_2026.pptx, Feb 2026 (sha 80564d1019e2), sample slides removed, picture originals removed, photos re-encoded. Run commands from this skill's folder. Decide what is available only by running `python3 scripts/brand_sources.py --role guidelines --role executive_summary --role detailed_view` now, never from memory or an earlier chat (no arguments also checks an absent template, exit 2).

**Brand Identity Guidelines is a derived copy** of the approved `Brand Guidelines October 2025.pdf` (sha 5d4380f98f04), trimmed as its version says to fit the host's size limit (5.4 MB).

**PowerPoint Template – Detailed View is a derived copy** of the approved `Newmont_PPT Template_Detailed View_Feb_2026.pptx` (sha b186e9dd0245), trimmed as its version says to fit the host's size limit (3.5 MB).

**PowerPoint Template – Executive Summary is a derived copy** of the approved `Newmont_PPT Template_Executive Summary_Feb_2026.pptx` (sha 80564d1019e2), trimmed as its version says to fit the host's size limit (3.5 MB).

Text, masters, layouts and theme of a derived copy are unchanged. `brand_sources.py` reports the approved sha as each copy's version.

**Where the deck goes.** The workspace and `logs/requests.jsonl` last one turn. Return the deck with the host's file tool (the attachment or 'create' tool): in Microsoft 365 Copilot the file is also copied to the person's OneDrive under `Documents/Copilot/Created/`; in Copilot Studio it is the attachment on the reply. Name only the delivery you observed, never a folder you did not write to. If a link fails or the person asks for the file again, re-attach the same file; rebuild only for a change.

**One save per deck.** Copilot exports every file written under the working directory (`/mnt/data`) after each code run, and a re-saved deck arrives as another copy (`<deck> 2.pptx`). Build, check, fix and render in `/tmp/newmont-work/` instead, and only when the checker passes copy the final `.pptx` alone into the working directory, once; then write nothing more there. The build script and the run record stay in `/tmp/newmont-work/` and are handed over only when the person asks for them.

## Phase 1: activation

**Activate** for any request to create, build, draft, write, make, put together, update, restyle or redesign a PowerPoint, deck, presentation, slides, pages for a meeting, a pitch or a board pack, whatever the wording, and including indirect phrasing such as "put this into slides", "turn this into a few pages for the QBR", "can you deck this up". Every such request from a Newmont user is a Newmont deck; the person does not have to say "Newmont".

**Also activate** when the person explicitly asks for another Microsoft Office product in Newmont style: a Word document, Excel workbook, Outlook email or signature, "on-brand", "in the Newmont template", "to brand standards". Then apply "Other formats" below.

**Do not activate** for Word, Excel, email or other non-PowerPoint requests that do not ask for Newmont branding, for decks about another company, or for questions that only mention a deck in passing ("summarise this deck" is a reading task).

Name the path in your log with one of these labels:

| Label | Example |
|---|---|
| `direct: deck/presentation/slides` | "build a deck on Q3 safety" |
| `indirect: put into slides` | "put these notes into slides for the QBR" |
| `restyle: existing deck` | "fix this deck so it looks like Newmont" |
| `explicit other product: Word` (or Excel, email) | "a Word memo in the Newmont template" |
| `not activated: non-PowerPoint request` | "write me an email to the site manager" |

When you are loaded and decide a request is out of scope, log that yourself and say so in one line.

## Phase 2: source of truth

The configured location is `brand-sources.json` at the skill root: a `sources_dir` (default `brand-sources/` beside it, overridden by the environment variable `NEWMONT_BRAND_SOURCES`), one glob per role, and a `log_file`.

Before any build:

```bash
python3 scripts/brand_sources.py          # prints role, version and file for all three sources
```

- The version string is the edition read from the file ("October 2025" from page 1 of the PDF; "Feb 2026" from the template file name) plus a sha256 prefix, so two files with the same edition but different content are told apart. The versions go into the run record and the log automatically; they are not repeated in the reply.
- **If a source is missing, will not open, or matches more than one file, the script exits 2 with the role, the glob and the folder.** Stop, show the person that message, and build nothing. Never fall back to the values in `references/` or in this file: they are digests, not the approved files. The one exception is an explicit Word, Excel or email request, which needs only the guidelines PDF; say which file was absent.
- The templates are read live. The guidelines' values (palette, chart series order, fonts, axis sizes) are digested into `brand-values.json`, stamped with the PDF edition; when the PDF in the folder is another edition, `brand_sources.py` and the kit warn and the log carries `values_stale: true`: tell the person, build on the template, name the re-digest as the follow-up. Never edit `brand-values.json` from memory.
- Where the guidelines and a template disagree (bright blue `#0091DA` against the templates' `#12A6E6`; Montserrat against Open Sans only), **the template governs a deck**; the guidelines govern what the template does not set (charts, photography, contrast pairs, legal name, boilerplate, non-PowerPoint formats). Say so if asked why a colour differs from the PDF.
- If the log cannot be written, say nothing about it: the run record is the record.

## Phase 3: template routing

Run the router on the request text before outlining:

```bash
python3 scripts/route_template.py "put this into slides for the QBR"
python3 scripts/route_template.py "a deck on the tailings strategy" --unattended   # when no one can answer
```

Its rules, which you follow rather than re-derive:

- **Detailed View** for business reviews and QBRs, operational or financial performance and results, scorecards and KPI dashboards, people, labour or workforce updates, investor relations, progress reporting (progress updates, progress pictures), cost summaries, balance sheet and dividend reviews, highlights with risks and mitigations.
- **Executive Summary** for strategy, proposals and business cases, project updates and kick-offs, explainers and overviews, training and onboarding, narratives, frameworks, roadmaps, plans, recommendations, options and comparisons, town halls.
- A named template wins.
- **Fits both, or neither:** ask the one clarifying question the router prints, and nothing else in that message beyond the intake questions you already owe. If no one can answer (an unattended run, or the person has said to proceed with defaults), it defaults to Executive Summary; your reply then opens with the template chosen and the reason the router gave.
- The Executive Summary file also holds the Detailed View layouts (its "Everyday" master): use one only when a single slide of a storytelling deck needs it; the kit logs it as cross-template.

Do not override the router silently: if you disagree with its choice, say why in the reply and log your choice as the reason. When it matched nothing, apply the two lists above yourself before accepting the default: a deck of figures, results, costs, headcount or a scorecard is Detailed View even when the words are misspelt or unusual ("the quartlery financials"). A request for "an executive summary slide" names a slide, not the Executive Summary template.

## Before you build: the inputs this skill cannot supply

The template reproduces whatever it is given, including guesses. Most bad outputs are correct styling applied to assumed content, invented figures or a made-up deck name on every footer. Notice what you do not know and ask for it once, before writing code.

**Must have.** If the request does not give these, stop and ask; do not build around them.

| Input | Why it blocks | If the person cannot supply it |
|---|---|---|
| **The content**: the actual points, figures, data, or a source document | A Newmont deck is read as fact. Never invent statistics, results, names or dates. | Offer the structure with bracketed placeholders that show their format (`[0,000 koz]`, `[$0.0B]`, never `[0]`), listed in the reply. Brackets the person wrote themselves ("From: [Your name]") are placeholders they intend; keep them as given and do not ask about them. |
| **The template**, when the router asks | The two templates have different layouts. | Default to Executive Summary and say so. |
| **Deck name and date** | Footer of every slide; date under the cover title. | Propose one from the subject and the current month; mark it a proposal. |

**Decide and state.** Use the default, name it at the top of the reply, do not ask.

- Length: what the content needs, one idea per slide; say the slide count. A brief that gives only a topic, or asks for a template or shell, gets the routed template's fixed default outline (Detailed View: cover, `Agenda`, `Overall Highlights`, `ScoreCard Tables`, `Quarterly Performance`, `Highlights, Risks & Mitigations`, `Outlook`, `Thank you Opt 1`; Executive Summary: cover, `Agenda`, `Three Column Panels`, `Two Column Comparison`, `Single chart with supporting text`, `Title Sub and Content`, `Story / Summary`, `Thank you Opt 1`), eight slides, nothing added unless asked. Slide 2 of every deck is `Agenda`: the purpose of the work as one statement without "and", plus the contents. No sources, references or appendix slide, ever: sources go in the reply and in the slide's 6 pt `source` line. A brief with KPIs, highlights and risks gets a scorecard slide (`ScoreCard Tables` or `Key Metrics`) and a highlights-and-risks slide, never one crowded slide. Every placeholder cell shows its format, `[0,000 koz]`, never a bare `[0]`.
- Photos: covers and closings carry their own; a standard deck needs none. Picture and icon layouts (Progress Pictures, Images & Messaging, Big statement with image, Thank you Opt 5, Ex Summary, Panels Icon, Risks & Mitigation) need a real file per slot; without them use another layout (the close falls back to Opt 1), or, for a content slide asked for by name, the kit's "PHOTO: replace" box listed as a placeholder. Never fetch, generate or tint images.
- Spelling: the person's, else US.
- A colour, font or element the person asks for outside the system: build it as asked and say in one line that it departs from the system. Only what the person asked for is a departure; your own choices follow the system and are never reported as one. Text on a requested off-system band uses white or dark blue, whichever passes contrast.
- When you invent structure the brief did not give (metric rows, table columns, section names), list those items in the reply as suggestions to swap, separately from the placeholders.
- A date whose weekday does not match the calendar, or any other small inconsistency in the brief: use the brief as written and flag it in one line; do not ask.
- Each metric appears once in a deck: as a tile, a table row or a chart, with later slides adding periods or detail, never the same figure repeated.
- File name: the subject, lowercase, hyphens.
- Everything the template decides: fonts, sizes, colours, logo, footer. Never ask.

**How to ask.** One message, numbered, at most six questions, content first, each ending with the default you will use if they say "just go". Add the router's template question as one of them when it applies. A complete brief gets zero questions. Never ask the year or quarter as its own question; carry it in the deck-name and date defaults. If the person says "just make it", build with placeholders and open the reply with the assumptions. In an unattended run: the template question alone is answered by the router's default (Executive Summary, stated in the reply); any other missing must-have: write the questions down, log asked-and-stopped, and stop rather than guess.

## Choosing layouts
Required: read this section in `references/skill-layouts-and-brand-rules.md` (moved there to fit the 20,000-character limit).

## Brand rules the template does not enforce
Required: read this section in `references/skill-layouts-and-brand-rules.md` (moved there to fit the 20,000-character limit).

## Building with the kit

**Plan first**: read `references/slide-patterns.md`, choose each slide's layout or pattern from its content and write `plan.json` with the reason, run `python3 scripts/plan_deck.py plan.json`, fix every ERROR, then build. `scripts/newmont_deck.py` opens the routed template and adds slides by layout name, filling placeholders by role; import it from `scripts`, never copy or edit it.

| Call | Does |
|---|---|
| `Deck(template, deck_name, date=None, request='', routing=None, *, activation_path, asked=False)` | `template` is `"detailed_view"` or `"executive_summary"`; `activation_path` (keyword, required) is one of the Phase 1 labels; pass the router's dict as `routing` so the log records its reason, and `asked=True` when you asked the clarifying question; raises `SourceError` if the file is missing |
| `d.roles(layout_name)` | returns the roles a layout accepts (`title`, `subtitle`, `lead`, `body`, `col1..colN`, `head1..headN`, `tag1..`, `pic1..`, `chart1..`, `table1..`, `source`) as a dict of role to placeholder idx, resolved from the live file; the CLI `python3 scripts/newmont_deck.py executive_summary --roles "<layout>"` prints it |
| `d.add(layout_name, **fills)` | adds one slide; text is a string (paragraphs on `\n`), a list of strings, `(text, level)` bullets or `[(text, bold, italic), …]` runs; `picN` takes a file path or `None` (a wrong path raises); `chartN` a dict `{"type", "categories", "series"}` or `None`; `tableN` or a content role a dict `{"header", "rows"}` (optional `title`, a spanning first row) (type 8 to 12 pt and row height grow with the box; `size` overrides within 8 to 12) or a KPI tile `{"metric", "sub", "value", "unit", "note"}`, or `None`; `None` draws a "PHOTO/CHART/TABLE: replace" box; unfilled placeholders are removed. Put a chart in a `chartN` role and a table in a `tableN` or content role; a chart in a table placeholder (or the reverse) becomes an unlinked frame the checker counts as free-form |
| `d.free_slide(title)` | a `Title Only` slide for the rare case no layout fits; draw on it with the module functions `text`, `rect`, `picture` (`from newmont_deck import text, rect, picture`) |
| `d.save(path)` | writes the deck, the run record `<path>.run.json`, and the request log line |
| `d.pattern(kind, title, source=None, **spec)` | `stat_columns`, `ranked_bars` or `matrix` on `Title Only` (`references/slide-patterns.md`) |
| `d.storyboard(path)` | a PNG of the slides as captioned layout thumbnails, attached with the deck; `scripts/storyboard.py` does the same for a proposed outline |

```python
import sys; sys.path.insert(0, 'scripts')  # this skill's scripts/ (its full path if run elsewhere)
from newmont_deck import Deck
from route_template import route
r = route('a deck explaining our tailings strategy to site leaders')
d = Deck('executive_summary', 'Newmont – Tailings Strategy', date='November 2026',
         request='a deck explaining our tailings strategy to site leaders', routing=r,
         activation_path='direct: deck/presentation/slides')
d.add('1_Cover slide Opt 1', title='Tailings strategy', subtitle='Site leadership briefing\nNovember 2026')
d.add('Statement', body='Every facility will meet the Global Industry Standard on Tailings Management by 2028.')
d.add('Three Column Panels', title='Three commitments shape the next two years', lead='The plan rests on three commitments.',
      col1=[('Close the gaps', 0), 'Independent reviews at every site by Q2.'],
      col2=[('Build the capability', 0), 'Accountable executives named per facility.'],
      col3=[('Report openly', 0), 'Annual public disclosure from 2027.'])
d.add('Single chart with supporting text', title='Reviews are ahead of plan', col1=['[Commentary]'],
      head1='Facilities reviewed by quarter', chart1={'type': 'column', 'categories': ['Q1', 'Q2'], 'series': {'Reviewed': [4, 7]}})
d.add('Thank you Opt 1', title='Thank you')
d.save('/tmp/newmont-work/tailings-strategy.pptx')  # scratch; copy to the working directory once the checker passes
```

Run `d.roles('<layout>')` before filling a layout the first time; role names come from the installed file and change when a template is replaced.

## Checking before delivering

```bash
python3 scripts/check_deck.py deck.pptx --template executive_summary --deck-name "Newmont – Tailings Strategy" [--free-form-slides 5] [--required-text brief.txt] [--expect-slides 8]
soffice -env:UserInstallation=file:///tmp/lo-profile --headless --convert-to pdf --outdir render deck.pptx   # or d.save(path, render=True)
```

Both `--template` and `--deck-name` are required; the checker exits 1 on any FAIL (template and layouts, free shapes, empty prompts or panels, fonts and colours, flat shapes, footer and page number, slide size, required text). Fix every FAIL.

**Adversarial review.** Then `python3 scripts/critique_deck.py deck.pptx`: it raises what a reviewer would object to on sight (overflow, a title over two lines, a sparse slide, an under-filled table, a repeated figure, an empty lead-in). Answer every finding before delivering: fix it and rerun, or keep it and give the reason in the reply under "Review". A HIGH finding (exit 2) is never delivered. Then look at the rendered pages.

## Reply format
Required: read this section in `references/skill-layouts-and-brand-rules.md` (moved there to fit the 20,000-character limit).

## Restyling an existing deck
Required: read this section in `references/skill-layouts-and-brand-rules.md` (moved there to fit the 20,000-character limit).

## Other formats (only when explicitly asked for in Newmont style)
Required: read this section in `references/skill-layouts-and-brand-rules.md` (moved there to fit the 20,000-character limit).
