import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
HERE = os.environ.get("OUT_DIR", os.path.dirname(os.path.abspath(__file__)))
os.environ["NEWMONT_BRAND_LOG"] = os.path.join(HERE, "requests.jsonl")
from newmont_deck import Deck

NAME = "Newmont – Country Strategy and Stakeholders"
d = Deck("executive_summary", NAME, date="November 2026", request="country strategy and stakeholder analysis (rebuild of the reviewed deck)",
         routing={"reason": "Matched Executive Summary cues: strategy.", "template": "executive_summary"}, activation_path="direct: deck/presentation/slides")

d.add("1_Cover slide Opt 1", title="Country strategy and stakeholders", subtitle="November 2026")
d.add("Agenda", title="Agenda", head1="PURPOSE", col1="Show where Newmont's strategy depends on its host-country relationships.",
      col2=["Country strategy", "Stakeholders", "Implications"])
d.add("Two Column Comparison", title="Newmont has narrowed to fewer, larger mines and now has to hold them for decades",
      lead="Twelve managed operations in eight countries now carry the company, so each host relationship matters more.",
      source="Source: Newmont investor presentation and Q3 2026 results, November 2026; press coverage in Ghana and Mexico, 2026.",
      head1="Country strategy", head2="Stakeholder pressure",
      col1=[("Tier 1 portfolio only", 0), "Six non-core mines sold in 2024–25 for up to $4.3B; what remains is long-life gold and copper.",
            ("Growth from within", 0), "Expansions in Australia, PNG, Argentina and Canada replace acquisitions as the growth engine.",
            ("Cash back to owners", 0), "More than 80% of 2026 free cash flow returned through dividends and buybacks."],
      col2=[("Governments are resetting terms", 0), "Ghana ended its stability pact and raised royalties; Mexico tightened land and water access.",
            ("Communities want visible safety", 0), "Seismic events at Cadia and water standards at Yanacocha test local trust.",
            ("Partnership is the growth model", 0), "Red Chris rests on Tahltan consent and Canadian funding; Nevada on a reset with Barrick."]) if "Two Column Comparison" in d.layouts else None
d.add("Title Sub and Content", title="Australia and PNG anchor the portfolio; Canada and Argentina carry the next growth",
      lead="Managed and non-managed operations by country, with each one's role in the strategy.",
      source="Source: Newmont investor presentation, November 2026; 2026 outlook as of 19 February 2026, attributable ounces.",
      body={"title": "Operations by country", "header": ["Country", "Operations (2026 gold outlook)", "Strategic role"], "rows": [
          ["Australia", "Cadia, Tanami, Boddington (1,215 koz)", "Growth engine: copper and long-life underground expansions"],
          ["Ghana", "Ahafo South, Ahafo North (755 koz)", "Cash generator under a fiscal reset; leases run to 2031"],
          ["Papua New Guinea", "Lihir (560 koz)", "Long-life anchor; Nearshore Barrier unlocks over 5 Moz from 2028"],
          ["Peru", "Yanacocha (460 koz)", "Harvest and remediate: three-year reserve life, $1.8B water plants"],
          ["Canada", "Brucejack, Red Chris (295 koz)", "Next major gold-copper growth: Red Chris Block Cave"],
          ["Suriname", "Merian, 75% (225 koz)", "Partnership with the state: Staatsolie holds 25%"],
          ["Argentina", "Cerro Negro (220 koz)", "Life extension through the US$800M CNE1 expansion"],
          ["Mexico", "Peñasquito (185 koz, 32 Moz silver)", "Co-product cash flow under a tighter mining law"],
          ["US, DR, Ecuador", "NGM 38.5%, Pueblo Viejo 40%, Fruta del Norte 32%", "Non-managed value; Nevada governance reset with Barrick"]]})
d.pattern("ranked_bars", "Reserves sit in established jurisdictions, with copper weighted to the Americas and Australia",
          source="Reserves as of 31 December 2025 at $2,000/oz gold. Source: Newmont investor presentation, November 2026.",
          panels=[{"label": "Gold reserves by region", "total": "118 Moz", "items": [("North America", 30), ("Australia", 25), ("South America", 20), ("Papua New Guinea", 18), ("Ghana", 7)]},
                  {"label": "Copper reserves by region", "total": "13 Mt", "items": [("South America", 45), ("Australia", 27), ("Papua New Guinea", 19), ("North America", 9)]}])
d.pattern("stat_columns", "Three choices define the strategy: a Tier 1 portfolio, disciplined capital and organic growth",
          footnote="Leadership: Natascha Viljoen CEO since 1 January 2026; Brian Tabolt CFO since 1 July 2026.",
          source="Source: Newmont Q1 and Q2 2025 earnings releases (divestments); Q3 2026 results and November 2026 investor presentation.",
          columns=[{"head": "1. A Tier 1 portfolio", "body": "Six non-core operations and Havieron sold in 2024–25: Telfer, Musselwhite, Éléonore, CC&V, Akyem and Porcupine.", "figure": "Up to $4.3B", "caption": "gross proceeds from the divestment programme"},
                   {"head": "2. Disciplined capital", "body": "Sustaining capital and the dividend come first, then projects, a net cash target and buybacks under a $6B authorization.", "figure": "80%+", "caption": "of 2026 free cash flow returned to shareholders year to date"},
                   {"head": "3. Organic gold-copper growth", "body": "Underground expansions at Cadia and Tanami now, Lihir and Cerro Negro next, then the Red Chris Block Cave.", "figure": "$1.40B", "caption": "2026 development capital, rising about $0.5B in 2027"}])
d.add("Title Sub and Content", title="Seven projects in six countries carry the growth and the obligations",
      lead="Projects in execution or awaiting a decision, with timing and capital.",
      source="Source: Newmont Q3 2026 results and November 2026 investor presentation; Santa Cruz government and press (Cerro Negro).",
      body={"title": "Growth projects", "header": ["Project", "Country", "Status and timing", "Capital"], "rows": [
          ["Cadia Panel Caves", "Australia", "PC2-3 complete by end-2026; PC1-2 advancing", "$1.7–1.8B total"],
          ["Tanami Expansion 2", "Australia", "Commercial production by end of H1 2027", "$2.0–2.4B total"],
          ["Lihir Nearshore Barrier", "PNG", "Mobilising; over 5 Moz accessible from 2028", "$500–550M"],
          ["Cerro Negro Expansion 1", "Argentina", "Spending under way; output rises from 2028", "~US$800M"],
          ["Red Chris Block Cave", "Canada", "Decision early 2027; production 2033", "$4.2–4.8B, net of C$500M grant"],
          ["Yanacocha water treatment", "Peru", "Commissioning; completion in 2027", "~$1.8B ($1.3B spent)"],
          ["Nevada Gold Mines amendment", "United States", "Fourmile, Fiberline and Mike into the JV", "$1.95B to Barrick, Q4 2026"]]})
d.add("Title Sub and Content", title="Six stakeholder groups shape Newmont's licence to operate",
      lead="What each group wants and where Newmont stands with it today.",
      source="Source: Newmont filings and investor materials; press coverage in Ghana, Mexico, PNG and Australia, 2026.",
      body={"title": "Stakeholder groups", "header": ["Group", "Who", "What they want", "Newmont's current position"], "rows": [
          ["Host governments", "Ghana, Mexico, PNG, Argentina, Canada, Suriname", "A larger fiscal share, local content and investment", "Seeking fiscal certainty; co-funding growth where terms are stable"],
          ["Communities and Indigenous peoples", "Tahltan Nation, Lihir landowners, Mazapil ejidos, Cajamarca, Orange", "Safety, clean water, consent and shared benefit", "Consent at Red Chris; water and land agreements; $97M community investment in 2025"],
          ["Partners and state co-owners", "Barrick, Staatsolie, Imperial Metals, Lundin Gold", "Clear governance and fair value", "Nevada dispute settled in August 2026 with equal committee seats"],
          ["Regulators", "NSW EPA, Peru's MINAM, BC Environmental Assessment Office", "Compliance and transparency", "Staged restarts at Cadia; new water plants at Yanacocha"],
          ["Employees and unions", "Workforce at 12 sites; Peñasquito miners' union", "Safety, pay and profit share", "Zero-fatality target; Peñasquito profit share up to MX$1.5M"],
          ["Investors", "Shareholders, rating agencies", "Predictable returns and ESG performance", "$6B buyback; top gold miner in DJSI nine years running"]]})
d.pattern("matrix", "Influence is highest where Newmont is least aligned: host governments and neighbouring communities",
          source="Positions are an assessment from public sources, November 2026, not Newmont's own view.",
          x_label="Alignment with Newmont today", y_label="Influence on licence to operate",
          quadrants=["Engage first", "Partner and co-invest", "Monitor and inform", "Keep involved"], highlight=0,
          points=[("Government of Ghana", 0.12, 0.95), ("Mexican federal government", 0.36, 0.80), ("Cajamarca communities", 0.40, 0.71),
                  ("Orange community and NSW EPA", 0.30, 0.62), ("Barrick (Nevada JV)", 0.62, 0.93), ("Government of Canada", 0.80, 0.82),
                  ("Shareholders", 0.94, 0.71), ("Lihir landowners", 0.57, 0.62), ("Tahltan Nation", 0.86, 0.60),
                  ("Peñasquito union", 0.42, 0.40), ("Santa Cruz province", 0.70, 0.40), ("Staatsolie (Suriname)", 0.62, 0.30),
                  ("NGOs and activists", 0.10, 0.25), ("Local and Indigenous suppliers", 0.80, 0.16)],
          notes=[("Fiscal and regulatory resets", "in Ghana and Mexico sit in the priority quadrant: high influence, low current alignment."),
                 ("Neighbouring communities", "at Cadia and Yanacocha shape the licence day to day, through seismic and water concerns."),
                 ("Growth partners are aligned:", "Canada, the Tahltan Nation, Santa Cruz and Barrick back the next projects.")])
for title, lead, src, cols in [
    ("Ghana, Australia and Peru carry the most immediate stakeholder risk", "Three host relationships are under active strain in 2026.",
     "Source: Ghana Mining Review and Mining Weekly, 2026; ABC News and NSW EPA, 2026; Newmont Q3 2026 results.", [
        ("Ghana: a fiscal reset at Ahafo", "The stability agreement expired on 31 December 2025 and was not renewed. Royalties moved to a 5–12% sliding scale on 10 March 2026.",
         ["A doré shipment was held in July 2026 pending regulator engagement", "Mining Act overhaul pending; leases expire 2031"],
         ["CEO: \u201cWe need certainty in order for us to invest\u201d", "Ahafo North in commercial production since Q4 2025"]),
        ("Australia: seismic events at Cadia", "A magnitude-4.5 quake in April and a second event in June paused underground work; Q2 output fell to 34 koz from 94 koz.",
         ["Orange residents worry about a link between mining and quakes", "A 2023 EPA dust conviction still shapes trust"],
         ["Staged restarts after regulator approval", "PC2-3 cave on track to finish by end-2026"]),
        ("Peru: water at Yanacocha", "Stricter water standards applied from June 2026. Two new treatment plants are commissioning, with completion in 2027.",
         ["Long-term water treatment costs remain uncertain", "Three-year reserve life limits future leverage"],
         ["~$1.8B plant programme, $1.3B spent", "Evaluating opportunities in surrounding regions"])]),
    ("In Mexico, Argentina and Canada, terms are clearer and partnerships are funding growth", "Where the rules are settled, partnerships carry the growth.",
     "Source: Mexico Business News and mining.com, 2026; iProfesional and Bloomberg Línea, 2026; Newmont investor presentation, November 2026.", [
        ("Mexico: tighter law, steady site", "The 2023 Mining Law reform made land and water rights harder to secure. A 2026 decree cut 42 mining procedures.",
         ["Concessions and water access under closer federal control", "Ejido land agreements must be renewed"],
         ["Collective agreement with profit share of up to MX$1.5M", "30-year water deal with San Juan de Cedros"]),
        ("Argentina: expansion with the province", "Newmont and Santa Cruz announced the US$800M Cerro Negro Expansion 1 in February 2026; output rises from 2028.",
         ["Mine life depends on the expansion delivering", "Applying for the RIGI incentive regime was under review"],
         ["US$93M spent with local suppliers so far", "Productivity programme since 2025 safety pause"]),
        ("Canada: consent-based growth", "Red Chris has full, prior and informed consent from the Tahltan Nation and a C$500M Government of Canada contribution.",
         ["Final grant terms due before end-2026", "Investment decision expected early 2027"],
         ["Amended BC environmental certificate through a consent-based process", "Up to 70-year mine life potential"])]),
    ("PNG, Suriname and Nevada depend on long-standing partners rather than new terms", "Here the relationship is the asset: partners, not new terms, decide the outcome.",
     "Source: Business Advantage PNG, September 2026; Rio Times and Creamer Media, 2026; Newmont filings, 2026.", [
        ("Papua New Guinea: Lihir", "Rights rest on agreements with the State, local government and customary landowners. The Nearshore Barrier extends life past 2040.",
         ["Landowner groups are planning for life after the mine", "El Niño drought could affect water and cost"],
         ["$500–550M barrier approved February 2026", "Contracts awarded to start the work"]),
        ("Suriname: Merian with the state", "Staatsolie owns 25%. Merian marked ten years and its four-millionth ounce in October 2026.",
         ["2025 layoffs of 10–15% as output declined", "State expanding gold interests with other miners"],
         ["US$4.74B of US$6.6B earned stayed in Suriname", "Low-cost ounces added from 2027"]),
        ("United States: Nevada Gold Mines", "Newmont holds 38.5% of the JV with Barrick. An August 2026 amendment settled all outstanding disputes.",
         ["Newmont does not operate its largest JV", "Safety and performance at NGM need to improve"],
         ["Equal seats on technical and finance committees", "A Newmont appointee embedded in NGM leadership"])]),
]:
    kw = {"title": title, "lead": lead, "source": src}
    for k, (head, intro, pressure, position) in enumerate(cols, 1):
        kw["head%d" % k] = head
        kw["col%d" % k] = [intro, ("Pressure points", 0)] + [(p, 2) for p in pressure] + [("Newmont's position", 0)] + [(p, 2) for p in position]
    d.add("Three Column Comparison", **kw)
d.add("Two Column Comparison", title="Implications: Newmont's next decade depends on the strength of a few host relationships",
      lead="With fewer, bigger mines, the company cannot walk away from a difficult jurisdiction.",
      source="Source: Newmont 2025 economic contribution data; Newmont filings and investor materials, 2026.",
      head1="Where to focus", head2="What to replicate",
      col1=[("Make the in-country value case visible", 0), "Lead with local spend and taxes: $17.8B of direct contributions in 2025, $3.2B to governments.",
            ("Treat fiscal resets as relationship moments", 0), "In Ghana and Mexico, pair negotiation with visible local commitments.",
            ("Earn trust where operations touch daily life", 0), "Share seismic data at Cadia and water results at Yanacocha."],
      col2=[("The Red Chris model", 0), "Indigenous consent and government co-funding agreed before the investment decision.",
            ("Shared ownership with the state", 0), "Merian shows how a state partner keeps value and support in-country.",
            ("Governance reset with partners", 0), "The Nevada amendment turns a dispute into joint oversight."])
d.add("Thank you Opt 1", title="Thank you")
out = os.path.join(HERE, "rebuilt-country-strategy.pptx")
d.save(out)
print(out)
print(d.roles("Story / Summary"), d.roles("Three Column Comparison"), d.roles("Two Column Comparison") if "Two Column Comparison" in d.layouts else None)
