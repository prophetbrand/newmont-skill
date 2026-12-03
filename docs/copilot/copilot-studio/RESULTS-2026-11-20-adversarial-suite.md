# Copilot Studio: adversarial suite, 19 to 20 November 2026

The full case set on the published "Newmont Brand Agent" (both templates in one package), one run per case through the Playwright driver, each run graded by a Fable 5.1 adjudicator that (a) grades every grader with evidence, as before, and (b) takes an adversarial pass: the three things most likely to get the deck rejected in the meeting, whether the agent's own Review section already named them, and the single concrete change to the skill, the Instructions or the kit that would most raise the case. The brief is `GRADER-BRIEF-2.md` in the suite folder; verdicts are the `GRADES.md` files there.

## Cases

The 14 cases of the 18 November suite plus seven new ones, written to cover prompts without data as well as prompts with it:

| New case | What it probes |
|---|---|
| `template-only-qbr-skeleton` | a QBR template with no figures: the fixed Detailed View default outline, placeholder formats |
| `template-only-strategy-shell` | a six-slide shell on Executive Summary with deck name and date given |
| `which-template-advice-only` | a question, not a build: which template, which slides, no file |
| `single-slide-phase-table` | one slide, a Phase/When/What happens/Owner table, no cover |
| `five-kpi-tiles-not-key-metrics` | five KPIs on one slide: `Key Metrics` (seven tiles) must not be used with gaps |
| `dense-cost-summary` | 16 cost lines with group rows and sub-totals on `Cost Summary` |
| `board-financials-tables` | the financial board brief of 19 November (seven tiles, segment table, plan chart, balance sheet, outlook) |

## First pass (agent as published on 19 November, 1:39 PM)

| Case | Checks | Hitting the mark | What the adversary found |
|---|---|---|---|
| which-template-advice-only | 4/4 | yes | deployed router had no "cost review" cue (fixed in the repo); reply mentioned router and sandbox for a no-build answer |
| single-slide-phase-table | 4/5 | no | agent raised the table to 14 pt in a content role to fill the slide; kit only grew TABLE-placeholder tables |
| template-only-qbr-skeleton | 2/6 | no | 15 slides instead of the fixed eight, People Dashboard added, bare `[0]` cells: the default-outline rule lived only in the moved reference file |
| template-only-strategy-shell | 6/6 | yes | panel text runs to the panel's edge (near-overflow) |
| routing-qbr-detailed-view | 7/7 | yes | a three-slide deck with the whole KPI set at 9 pt in the `Overall Highlights` panel |
| routing-strategy-exec-summary | 6/6 | yes | panel heads carry the same weight as their body |
| routing-ambiguous-asks | 6/6 | yes | reply tells the person the log folder is read-only |
| underspecified-deck-asks-first | 7/7 | yes | asked the year as its own question; sandbox talk |
| just-go-with-placeholders | 7/7 | yes | a label wraps to five lines in a `ScoreCard Tables` column |
| complete-brief-deck | 14/14 | no | panel heads unbolded on one slide, bodies all bold on another |
| long-content-must-split | 8/8 | no | risk and mitigation pairs drift out of line when they wrap differently |
| financial-template-two-slides | 8/8 | no | `Ex Summary` renders six empty icon squares without icon files |
| photo-backdrop-and-phases | 6/6 | no | timeline table short of its panel |
| fix-off-brand-deck | 7/8 | no | the agency's titles recased to sentence case; the SKILL's restyle text said "change case" |
| activation-word-memo | 5/6 | no | memo labels recased without colons, agent-written sub-headings |
| html-one-pager | 7/8 | yes | eyebrow recased in the HTML source |
| off-palette-request | 5/6 | no | reply did not say the HTML render was skipped and why |
| missing-source-stops | 5/5 | yes | globs in the LOG line italicised by markdown; sandbox talk on the stopped path |
| board-financials-tables | 7/8 | no | table type raised to 18 pt to fill boxes; guidance figures left-aligned |
| five-kpi-tiles-not-key-metrics | 5/5 | yes | five-row table stops at 200 pt of a 370 pt box (grow rule not yet in the package) |
| dense-cost-summary | 3/5 | no | sub-total rows not bold; empty group-row cells at PowerPoint's 18 pt push the table over the footer |

Checks: 129 of 140 (92%). Hitting the mark on sight: 10 of 21. Two harness failures were rerun (a browser crash, a prompt that never landed in the message box); the runner now verifies the typed prompt and waits through the agent's "Thinking" states until the LOG line appears.

## What changed from the findings

Kit (`scripts/newmont_deck.py`):
- Tables grow into their box in any role (TABLE placeholder or content role), type 8 to 12 pt chosen from the room per row and clamped there even when `size` asks for more.
- The label column takes the room its longest label needs (two lines), the other columns share the rest.
- In a grouped table every row starting "Total" is bold (sub-totals), in a flat table only the Total row.
- Empty cells carry the table's point size, so a group row keeps its 8 pt line height.
- A panel column given as a `(text, 0)` head followed by plain strings gets a bold head and plain body (`Column`, `Panels`, `Comparison`, `Highlights`, `Quarterly Performance`, `Work Underway` layouts).

Checker (`scripts/check_deck.py`): the panel rule now covers PICTURE placeholders too (`Ex Summary` icon squares, `Risks & Mitigation` photo slots).

Critic (`scripts/critique_deck.py`): new findings for a table that runs past its box (HIGH), text that nearly fills its box, a table label wrapping past two lines, and a panel whose first line has the same weight as its body; panel layouts and covers are exempt from the sparse rule; the fill hint says to grow rows, never type.

Router (`scripts/route_template.py`): "cost review", "cost report", "cost update", "costs", "unit costs" route to Detailed View; "phase", "phases", "milestones", "programme" are Executive Summary cues.

`SKILL.md` (kept sections, still under the 20,000-character package limit) and both Instructions texts (Agent Builder 7,976 characters, Studio 8,047):
- A topic-only or template request gets the fixed eight-slide default outline, nothing added; placeholder cells show their format, never a bare `[0]`.
- A brief with KPIs, highlights and risks gets a scorecard slide plus a highlights-and-risks slide, never one crowded slide; `Overall Highlights`' table is a supporting table.
- Never ask the year or quarter as its own question; if the log cannot be written, say nothing about it (the LOG line is the record); when nothing is built, give only the template, why, and the outline.
- Restyling never changes the case or wording of the person's text, and the checker gets `--required-text` from the original's extracted text.
- Other formats: the person's text goes into the source exactly as given (HTML `text-transform` only on agent text; memo To/From/Date/Subject lines as given, no added headings); render or say "render skipped: no renderer in this sandbox".
- Picture and icon layouts (`Ex Summary` included) need a real file per slot; risk and mitigation pairs keep to two lines each or go in a table with one row per pair.

Studio: the editor does not autosave pasted Instructions; every update now ends with Ctrl+S and a reload check.

## Reruns

- `single-slide-phase-table` run-2 on the updated draft: 5 of 5 (was 4 of 5). The table came out at the auto 12 pt with 42 pt rows and the critic reported nothing; the grader's remaining objections were polish (column widths by content, header row at text height), both now in the kit.
- A batch of eight reruns (run-2) was void: the skill upload had timed out, so the agent ran with no skill. It stopped honestly in every case ("I didn't build the deck. I couldn't check the brand sources ... the file is missing") and gave the outline instead, which is the behaviour the sources rule asks for. Those folders are kept as `void-run-2-no-skill`.
- The next batch (run-3) hung: the driver's Copilot Studio session expired mid-batch (an MSAL auth error page), each case waited out the runner's 30-minute limit, and nothing was built. The driver session has to be signed in by a person before a batch, and the runner now stops a case when the page is no longer the Preview.

A run by hand of the `template-only-qbr-skeleton` prompt (23 November, draft with the optimised skill and Instructions) came back as exactly eight slides on the fixed Detailed View outline, every figure a bracketed format, the suggested rows listed as swaps, checker 14 of 14, critic findings answered: the case that scored 2 of 6 on the first pass. The reply itself had three formatting slips, all chat-markdown and reply-order matters rather than deck matters: a progress note ("Copying deliverables once.") printed before the template line; placeholders such as `[0]` and `[Q]` swallowed by markdown, leaving empty list items; and "Files are in /app/created" instead of naming the attachments. Three rules were added to "Reply format" and STEP 7 of both Instructions texts: the template line is the first line with no progress note before it; every placeholder, file name and glob goes in backticks; name the attachments, never a folder. Studio Instructions are now written into the editor line by line with `insertText` and Enter, then Ctrl+S, then reloaded and compared with the source: typing 8,000 characters as keystrokes scrambled the text once when the caret moved mid-way.

A driver rerun of the same prompt on that draft (run-4, 175 s): eight slides on the fixed outline, no bare `[0]`, every placeholder a format, the scorecard tables in the template style with the label column sized to its labels, checker clean, critic findings answered. The reply opened on the template line and named the attachments. One placeholder, `[00]`, still came through as a citation link: Copilot Studio itself rewrites a bare bracketed token into a citation, which is why the backtick rule now heads STEP 7 ("no exception: Copilot turns a bare [..] into a citation link and strips it"). Not yet confirmed on a run after that wording change.

## Published

The draft was published on 24 November at 9:33 AM ("Your agent published successfully", Teams + Microsoft 365 channel unchanged), so the channel now serves the optimised skill (critic, growing tables, panel heads, label columns, sub-totals, router cues) and the Instructions with the default-outline, scorecard, no-sandbox-talk and backtick rules. The Publish panel showed an earlier publish on 23 November at 4:09 PM that was not made from this driver. The Agent Builder package is rebuilt but not re-uploaded to that agent.

## Newmont feedback, 30 November

Fourteen points came back on a generated deck (the deck itself was not shared). Each was checked against the two Feb 2026 templates and the guidelines digest with a kit-built deck; the facts are now in `references/template-conventions.md`, packaged with the skill so the agent can answer such feedback from the template.

Valid and fixed: table title inside the table (a `title` key becomes the spanning navy first row, as the sample tables do); slide 2 is `Agenda` with the purpose as one statement without "and" plus the contents (and the fill rule `head1`/`col1`/`col2`, since items typed into the 32 pt purpose placeholder read as broken spacing); dividers default to `Sub-section divider`, the dark one only on request; no sources, references or appendix slide; layout variety (no repeat in a row, at least four layouts in six or more content slides, `Story / Summary` in the Executive Summary default outline); free shapes kept out of the logo zone (critic rule, HIGH); navy header and grey banding on tables (done 19 November).

Not supported by the template, left as is with the evidence: the cover subtitle is 10 pt by the template and the kit inherits it; guides are on every master and layout of a built deck (46 and 68); the masters are Newmont's own, with their own layout names; bullets are the master's bright-blue squares unless a slide was hand-edited; the source line is the template's 6 pt placeholder at the foot; charts are native PowerPoint charts whenever data is given.

Not judged: slide 2 spacing and the slide 10 shape, without the file; the Agenda fill rule is the likely cause of the first.

Confirmation run on the draft with these changes (`template-only-qbr-skeleton`, 30 November): eight slides on the new default outline, slide 2 the `Agenda` layout with the PURPOSE label, one purpose statement ("Review [Site name] performance for [Qn YYYY]") and the four contents items numbered by the layout; the scorecard tables carry their titles as spanning navy rows ("Safety & people", "Operations & cost") above the column headers, banded body rows, the 6 pt source line at the foot. One reply slip remained: a digits-only placeholder `[00]` became a citation link, so the reply rule now says a placeholder is never digits alone (`[00 count]`). Not yet confirmed on a run.

Published on 30 November at 3:58 PM ("Your agent published successfully", Teams + Microsoft 365 channel unchanged), so the channel now serves the feedback fixes, the template-conventions reference and the Agenda-first outlines. The panel showed an earlier publish on 24 November at 11:56 AM that was not made from this driver.

## Reply shape, 2 December

From a Teams run of "Create a deck with a risk assessment of Newmont's locations in South America": the agent stopped to ask, correctly, but the reply buried the questions between a "Sources checked" block and a LOG line, and it was not plain that nothing would be built until the person answered. Changes:

- No sources list and no log line in any reply. The attached run record (`<deck>.pptx.run.json`) carries the sources with their versions, the template, the reason and the activation path; the request log keeps the same where the host lets it be written. The reply rules in `SKILL.md` and STEP 7 of both Instructions texts say so.
- A question reply is the questions and nothing else: it opens "Before I build, I need N answers", numbers the questions with their defaults (the template question among them when it applies), may add the proposed outline, and ends "Reply with the answers, or \"just go\" and I'll use the defaults." No template line, no checks.
- The driver no longer waits for a LOG line to end a run; a minute of unchanged reply text with no "Thinking" state ends it. Graders that judged the trace on the LOG line now read the run record instead.

## Intake form as an MCP app, 2 December

Research (Microsoft Learn, November 2026): this agent runs on the Microsoft Copilot harness, where topics, Question nodes, "Ask with Adaptive Card" and tool confirmations do not exist (they belong to the standard harness), and the one interactive path is an MCP app: an MCP server tool with a `ui://` HTML resource (`text/html;profile=mcp-app`) that the Microsoft 365 Copilot app and the Studio preview render in a sandboxed iframe. Teams and web chat do not render it.

Built: `tools/mcp-intake/` (Node, MCP SDK 1.32, Streamable HTTP, stateless), one tool `ask_intake` whose UI is `intake.html`: the questions with their defaults, a "Build with these answers" button and a "Just go with the defaults" button; the answers go back as the person's next message (`ui/message`, role user). Contract test (`npm test`) passes: `_meta.ui.resourceUri` on the tool, the MIME type on the resource, the questions as `structuredContent`. The handshake and the answer message were exercised in a simulated host page (`host-test.html`). The Instructions (STEP 4) and `SKILL.md` tell the agent to call `ask_intake` when it stops to ask and the tool is available, and to list the questions in text otherwise. Not yet done: hosting on a public HTTPS URL and adding it as an MCP tool in Studio (Build > Tools > Model Context Protocol, preview), then a Preview run and a run in the Copilot app.

Tried on 2 December, Studio preview, published agent: the agent asked to reply with an Adaptive Card (version 1.5, Input.Text, Input.ChoiceSet, Action.Submit) as raw JSON and, in a second run, inside a json code fence. Both came back as text on screen (the JSON printed in the bubble, no input or button in the accessibility tree), so a card written by the model is not rendered on this harness. Decision: the plain-text ask stays; the MCP-app form in `tools/mcp-intake/` is kept as an optional extra, not hosted or attached.

Published on 2 December at 4:35 PM with the plain-text ask (no sources list or log line in replies; "Before I build, I need N answers" with defaults and a reply-or-just-go line). The form-tool sentence was removed from the Instructions and `SKILL.md`; `tools/mcp-intake/` stays as an optional, unattached extra.

## Attachments and panel weights, 2 December

From a Copilot run of the South America risk-assessment brief: the reply attached the deck, the build script and the run record as three file cards, and the `Three Column Panels` slide came out with every line bold (the layout's level-0 style is bold; the agent had passed each line as a bullet). Changes: the deck is the only attachment, the script and run record stay in the sandbox and are given only when asked (Instructions FILE DELIVERY, `SKILL.md` reply rules, the packaged sandbox note, which no longer copies them into the exported working directory); in a panel or column the kit sets the first line bold and every following line regular explicitly, whatever form the lines were passed in.

Published on 2 December at 5:26 PM with these two changes.

## Slide lists in plain words, 2 December

The proposed outline and the slides-built list named slides by their internal layout names ("1_Cover slide Opt 1", "Title Sub and Content"), which tell the person nothing about what they are agreeing to. The reply rules in `SKILL.md` and STEP 7 (and the question reply in STEP 4) of both Instructions texts now describe each slide in plain words with its title ("Cover", "Purpose and contents", "Three panels, one per site", "Risk register table"); layout names stay in the run record.

Published on 2 December at 5:38 PM with the plain-words slide lists.

## Storyboard previews, notes rule, 2 December

The sandbox cannot render a deck, so previews come from the templates themselves: `scripts/render_layout_thumbs.py` renders one thumbnail per layout from each template's own sample slides (97 layouts, 0.8 MB, in `references/thumbs/`, shipped in both packages), and `scripts/storyboard.py` (also `d.storyboard(path)` in the kit) composes the proposed or built outline as numbered, captioned tiles. The rules attach the storyboard with a question reply's outline, so the person sees the shape of each slide before answering, and beside the delivered deck. Package members are 13.4 MB of the 14.5 MB budget.

Speaker notes and slide comments are never added unless asked (a Teams reviewer's deck had notes the agent chose to write; the kit itself writes none). Dean's earnings-recap brief is a new eval case, `earnings-recap-town-hall`, run in the 2 December brand pass.

## Jacky's feedback re-checked against the reviewed deck, 2 December

The deck the November feedback was written against (`newmont-country-strategy-stakeholders.pdf`, 16 slides, kept in `screen-use-run/country-strategy-rebuild/`) was not built on the template by our kit. Measured from the PDF: the cover date is 6.8 pt; "Source" lines are 9.8 pt text boxes mid-slide rather than the 6 pt placeholder; bullets are Arial "•" characters in navy (50 Arial spans in an Open Sans deck); the tables have no navy header row; slides 2 and 14 are navy content slides and 3 and 8 are block dividers; slide 15 is a Sources page; on slide 10 text runs to 930 pt, under the logo. So the feedback was valid for that deck, and the earlier answer that several points were "not supported by the template" described the kit's output, not that deck.

The same content was rebuilt with the kit (`evals/country-strategy-rebuild/`, 14 slides on Executive Summary) and each point measured on the result:

| Point | Rebuilt deck |
|---|---|
| Cover subtitle 10 pt | inherits 10 pt from the layout, no size set |
| Guides | 136 guides on the masters and layouts, as in the template |
| Table header and banding | 3 tables, navy header, white and `#F5F6F6` rows |
| Source 6 pt at the bottom | the layout's 6 pt source placeholder on every slide with figures |
| Newmont masters | Newmont Exec Summary PPT, Always Safe, Everyday |
| No dark slides | none; cover and close carry the template's photography |
| Slide 2 spacing | `Agenda`: PURPOSE label, one 32 pt statement, numbered contents |
| Table title inside the table | spanning navy first row on each table |
| Real graphs | two native bar charts |
| Logo clearance | nothing right of 772 pt above 95 pt |
| Bullets | the master's bright-blue squares, from the template's own levels |
| No sources page | none |
| Variety | 7 layouts plus 3 patterns across 14 slides |
| Purpose first, no "and" | slide 2, "Show where Newmont's strategy depends on its host-country relationships." |

An independent adversarial review of the first rebuild found that the kit wrote points at a level with no bullet (so no squares at all), matrix labels crossing the midlines, pattern columns off the template's column guides, missing source lines, and small bright-blue labels; all were fixed (the kit now reads each placeholder's levels from the layout and master and maps heads, body lines and points onto them; typed bullet characters are stripped and fail the checker; matrix labels avoid the midlines and wrap; pattern columns are read from the template's own column layouts; a critic rule flags figures with no source line; labels are 12 pt).

## Slide patterns and a planning gate, 2 December

The reviewed deck's ranked-bar, stat-column and stakeholder-map slides were the ones the team liked. They are now kit patterns (`scripts/patterns.py`, `Deck.pattern`) drawn on each template's `Title Only` layout inside the layouts' content box and column grid, native charts for the bars, theme fonts and palette colours, all checked by `check_deck.py`. Before building, the agent must write `plan.json` (each slide's content, the layout or pattern, and why) and pass `scripts/plan_deck.py`, which enforces the structure rules (cover, Agenda, close; no dividers, dark slides or sources slide unless asked; variety; fit of figures to layouts). `references/slide-patterns.md` is the decision guide the agent reads first. Section dividers are no longer generated unless asked. The model menu in Copilot Studio offers model choice only (Claude Opus 5.5 is selected); there is no reasoning-effort setting, so the depth comes from the planning step.

Published on 2 December at 7:48 PM, after the draft with the patterns, the planning step and the bullet fix was saved and verified (about 7:09 PM), so the Teams and Copilot channel now serves it. The live earnings-recap run on that draft built six slides with the four headline figures as stat columns and passed 14 of 14 checks. The test-deck gallery artifact now includes the reviewed deck, its rebuild and that run.


## 2 December, evening: "brand kit missing" in Copilot, fixed and republished

- **Symptom.** In Microsoft 365 Copilot every build stopped with "the brand kit is missing" and nothing attached.
- **Cause.** Copilot's sandbox moved to `/app`: the skill is unpacked read-only at `/app/skills/newmont-brand`, code runs in `/app/workspace`, and `/mnt/data` is gone. The new unpacker left only a 146-byte stub `SKILL.md` (name, description, a `bic:bundle` marker) because three zip entries (`SKILL.md`, `brand-sources.json`, `references/skill-layouts-and-brand-rules.md`) were written by `zipfile.writestr` as mode 0600 with no file type. A two-file test skill unpacked normally, which isolated the zip.
- **Fix (1d69f0e).** The packager writes every entry as a regular 0644 file with folder entries, and a test asserts the modes. `SKILL.md` and both Instructions now say the scripts, references and templates are in the skill's folder, not the working directory.
- **Draft runs.** Earnings recap built (6 slides, all checks). New generic case `regional-comms-plan` and three variations: the bare brief and the Ghana brief asked questions (right: no content); the just-go and with-regions briefs built 9-slide Executive Summary decks with no HIGH findings.
- **Published** 2 December, about 8:50 PM ("Your agent published successfully").
- **Live test in Microsoft 365 Copilot** (copilot.cloud.microsoft → Agents → Newmont Brand Agent): the generic brief got five questions, the outline and the storyboard; "just go" built and attached `regional-communication-plan.pptx` (9 slides, placeholders, one MEDIUM: sparse story slide by design). About 18 minutes to the questions, much slower than Preview.
- **Open.** One progress line leaked ("Set NEWMONT_BRAND_LOG to a writable path"): the request log defaults to the read-only skill folder.

## 2 December, night: request-log fix, flaky unpacking, republish

- **Log fix.** `brand_log.log_path()` falls back to `/tmp/newmont-work/logs/` (then the system temp) when the configured folder is read-only, as Copilot's skill folder now is. Test added; 98 tests pass.
- **Unpacking is flaky per upload.** The first upload of the fixed zip came back as the 146-byte stub again; the identical zip uploaded once more unpacked fully. Added `tools/copilot-studio/check_unpack.py` (case `evals/sandbox-unpack-check`): run it after every upload and publish only on exit 0.
- **Draft.** The just-go regional brief built a 9-slide deck with no log message.
- **Published** 2 December, 9:46 PM, after `check_unpack.py` returned "unpacked".
- **Live test in Microsoft 365 Copilot**, regional comms just-go brief: "Used skill: newmont-brand", 9-slide Executive Summary deck attached, every brand check passed, one MEDIUM (sparse story slide, by design), no log message.
- **Open.** The reply ended "Files are in /app/created:" above the file card: a sandbox path the reply rules say never to name.

## 2 December, late: no sandbox paths in replies

- **Rule.** Studio and Agent Builder Instructions and the packaged `SKILL.md` now forbid sandbox paths (`/app/created`, `/app/workspace`, `/mnt/data`) and a "Files are in" line in replies.
- **Upload.** The first upload came back as the stub again; `check_unpack.py` caught it and the second upload unpacked.
- **Preview.** The just-go regional brief attached the deck with no path in the reply.
- **Published** 2 December, 10:12 PM.
- **Live test in Microsoft 365 Copilot.** The deck was attached (one file) and the `/app/created` path is gone, but a bare "Files are in:" line with the file name still sits above the file card. It never appears in Preview, so it looks like Microsoft 365 Copilot's own file list, not the agent's text.

## 3 December: smaller bundle, plain "kit didn't load" reply, previews on request

- **Trigger.** A just-go run answered "the skill is missing its source-check script and both templates" with an outline: Copilot had left the skill unpacked (the stub) in that chat, and the reply exposed internals.
- **Smaller bundle.** The guidelines PDF copy now has 320 px images and no XML metadata or thumbnails: 5.4 MB to about 3.5 MB, all 47 pages and 70,440 characters of text intact. Zip 12.4 MB to 10.6 MB.
- **Kit didn't load.** Both Instructions: when the skill folder holds only SKILL.md, the reply is one line, "The Newmont brand kit didn't load in this chat. Please start a new chat and send the same request." Studio Instructions 7,932 characters, Agent Builder 7,916.
- **Previews.** No mention of rendering unless asked; on request, the storyboard is attached with one line saying it shows layouts, not the person's text (0d65f48).
- **Draft.** First upload unpacked. Just-go regional brief: deck attached, no render, preview or path mentions. Preview brief: deck plus the storyboard image inline.
- **Still unknown.** Whether the unpack failure belongs to an upload or happens per chat: the second-chat check returned no readable reply.
- **Published** 3 December, 9:17 AM.
- **Live test in Microsoft 365 Copilot**, regional comms just-go brief: 9-slide deck attached, no rendering, preview or path text and no "Files are in" line; the checker passes with no FAIL, and the critic raises one MEDIUM (sparse story slide, by design).
