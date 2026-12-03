# Planning the slides: content shape first, then the layout or pattern

Read this before writing `plan.json`. Every slide is chosen for the shape of its content, and the plan says why. Think slide by slide: what does this slide have to make the reader believe, what is the evidence (figures, a list, a comparison, positions, a process), and which layout or pattern shows that evidence most directly. Then run `python3 scripts/plan_deck.py plan.json` and fix every ERROR before building. Rework the plan rather than the rules when a check fails.

## The decision, by content shape

| The slide's content is… | Use | Not |
|---|---|---|
| The purpose of the work and the contents | `Agenda`: `head1` = `PURPOSE`, `col1` = one statement without "and", `col2` = the contents, one item per line. Always slide 2. | items typed into the purpose box |
| Two to four headline numbers, each needing a sentence of context | `pattern:stat_columns` | a text layout with numbers in sentences; `Key Metrics` with empty tiles |
| Exactly seven KPIs as tiles (Detailed View) | `Key Metrics` with seven tile dicts | `Key Metrics` with fewer |
| A KPI set against prior period and target | `ScoreCard Tables` | prose |
| How one or two totals split by category (regions, segments, sites) | `pattern:ranked_bars`, one or two panels | a pie; a table of shares |
| Things placed on two dimensions (stakeholders by influence and alignment, risks by likelihood and impact, options by value and effort) | `pattern:matrix` with a notes column | a table of ratings |
| One chart with commentary | `Single chart with supporting text` | a chart drawn as shapes |
| A time series against plan | `Performance Against Plan 2` (Detailed View) or `Single chart with lead-in text` | |
| Two sides set against each other (strategy and pressure, focus and replicate, before and after) | `Two Column Comparison`, heads as `(text, 0)`, bodies as plain lines | two text boxes |
| Three or four parallel profiles with the same structure (countries, sites, options) | `Three Column Comparison` / `Four Column Comparison`; a plain intro line, sub-heads as `(text, 0)`, points as `(text, 1)` (14 pt squares) or `(text, 2)` (12 pt squares) when the column is full | three slides |
| A reference list with three or more attributes per row | `Title Sub and Content` with a table: lead-in in `lead`, table `title` inside the table | text above the table |
| Phases or a timeline | `Title Sub and Content` with a Phase, When, What happens, Owner table | a drawn process |
| Financial results | `Financial Performance (full Portfolio)`; costs `Cost Summary` | |
| Highlights with risks | `Overall Highlights` or `Highlights, Risks & Mitigations` | |
| Guidance | `Outlook` with both side panels | |
| The close | `Thank you Opt 1` | a sources slide |

## Patterns: what each draws

All three sit on the template's `Title Only` layout: the master gives the title, footer, date, slide number and the 6 pt source line (`source=`), and the kit draws the body inside the content box the layouts use (left of the title to the right of the source line, below the title to above the source line), so nothing reaches the logo. Fonts come from the theme (Open Sans); colours are navy `#0C2B82` for text and figures, the templates' bright blue `#12A6E6` for heads and labels.

`d.pattern("stat_columns", title, columns=[{"head", "body", "figure", "caption"}, ...], footnote="Lead: text", lead=None, source=...)`
- 2 to 4 columns, thin navy rules between. Head 14 pt bold bright blue; body 11 pt (≤ 200 characters); figure 40 pt bold navy (32 pt at four columns, ≤ 12 characters: `$4.3B`, `80%+`, `1.42 Moz`); caption 11 pt (≤ 90 characters). The brand's KPI style: a big number with a small label.
- Figures are the person's own; no figure, no column.

`d.pattern("ranked_bars", title, panels=[{"label", "total", "items": [(name, share), ...], "colour"}], lead=None, source=...)`
- 1 or 2 panels, a rule between. Caps label 11 pt bold bright blue tracked; total 40 pt bold navy; a native horizontal bar chart, largest first, value labels (`30%`), no gridlines or value axis. Panel 1 navy, panel 2 bright blue (the guidelines' paired bars). Up to 7 bars a panel; shares are numbers, not text.

`d.pattern("matrix", title, points=[(name, x, y)], quadrants=[top-left, top-right, bottom-left, bottom-right], x_label, y_label, highlight=0, notes=[(bold lead, sentence)], notes_head="What the map shows", source=...)`
- x and y run 0 to 1 (right and up are high). Up to 14 points; the kit places labels clear of each other and of the quadrant names. One quadrant shaded `#E7F6FC` (the priority). Up to 4 notes in the column on the right, which stops at the content box's right edge.
- Positions are a judgement: say whose in the source line ("an assessment from public sources, not Newmont's own view").

## Text levels

The kit maps the person's structure onto each placeholder's own template levels: `(text, 0)` is a head (bold, bright blue), a plain line is body text (navy), `(text, 1)` a point with the master's bright-blue square bullet (14 pt), `(text, 2)` a compact point (12 pt). Never type bullet characters; the checker fails them.

## Rules the plan checker enforces

- Slide 1 a cover, slide 2 `Agenda`, last slide `Thank you Opt 1` (decks of three or more slides).
- No section dividers and no dark slide (`Section divider - Dark`, `Statement`, `Big statement with image - Dark Blue`) unless the person asked: Newmont rarely uses navy content slides, and the Agenda carries the structure.
- No sources, references or appendix slide.
- Variety: no layout or pattern twice in a row (consecutive tables excepted), at least four different ones across six or more content slides.
- Fit: `Key Metrics` only with seven figures; `stat_columns` 2 to 4 figures; `ranked_bars` 1 or 2 charts; charts only on layouts with chart placeholders or on a pattern.
- Every slide names its content and why the choice fits it.

## plan.json

```json
{"template": "executive_summary", "deck_name": "Newmont – Country Strategy and Stakeholders", "asked_for": [],
 "slides": [
  {"use": "1_Cover slide Opt 1", "title": "Country strategy and stakeholders", "content": "cover", "why": "every deck opens on the template's cover"},
  {"use": "Agenda", "title": "Agenda", "purpose": "Show where Newmont's strategy depends on its host-country relationships.", "content": "purpose and three contents items", "why": "the standard purpose-and-contents slide"},
  {"use": "pattern:ranked_bars", "title": "Reserves sit in established jurisdictions", "content": "gold and copper reserves split by region", "why": "two totals each split into regional shares", "charts": 2, "figures": 2},
  {"use": "pattern:stat_columns", "title": "Three choices define the strategy", "content": "three choices, one headline figure each", "why": "three parallel ideas each proved by one number", "figures": 3},
  {"use": "pattern:matrix", "title": "Influence is highest where Newmont is least aligned", "content": "14 stakeholders by influence and alignment", "why": "positions on two dimensions with a priority quadrant", "items": 14},
  {"use": "Thank you Opt 1", "title": "Thank you", "content": "close", "why": "every deck closes on the Thank you slide"}]}
```

The storyboard for a question reply can be made from the plan: `python3 scripts/storyboard.py --plan plan.json storyboard.png`.
