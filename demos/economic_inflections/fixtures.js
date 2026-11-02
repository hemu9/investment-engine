window.INFLECTION_FIXTURES = {
  "meta": {
    "title": "Economic Inflections",
    "status": "Illustrative concept demo. Every company is fictional, and all evidence, prices, assumptions and scenarios are synthetic.",
    "chain_status": "The economic-change-to-expectations chain is not implemented in the engine (design review §0; IMPLEMENTATION_PLAN §10.10). These fixtures show what the chain is meant to make inspectable; they are not engine output.",
    "order_note": "Inflections and companies appear in fixed fixture order. The order implies no priority.",
    "authored": "2026-11-02",
    "currency_note": "Monetary amounts are in synthetic units, not any real currency."
  },
  "statuses": {
    "SOURCED": {"label": "Sourced", "meaning": "Supported by a fixture evidence excerpt you can open."},
    "HYPOTHESIS": {"label": "Hypothesis", "meaning": "An authored interpretation. Not established by the evidence."},
    "UNKNOWN": {"label": "Unknown", "meaning": "The fixture evidence does not say."},
    "CONTRADICTED": {"label": "Contradicted", "meaning": "Fixture evidence points the other way."},
    "NONE_FOUND": {"label": "Searched, none found", "meaning": "A declared search of the fixture packet found nothing. This is not proof of absence."}
  },
  "evidence": {
    "E-G1": {"title": "North Valley Power, interconnection queue report", "source_type": "Regulatory filing", "publisher": "North Valley Power (fictional utility)", "public_date": "2027-02-14", "family": "NVP-QUEUE", "directness": "Primary observation", "excerpt": "Requests to connect large loads above 50 MW rose from 41 in 2025 to 118 in the twelve months to January 2027. Data-center projects account for 71 of the new requests. Twenty-three requests have signed facilities agreements."},
    "E-G2": {"title": "Grid equipment lead-time survey, spring 2027", "source_type": "Secondary reporting", "publisher": "Regional Grid Equipment Association (fictional)", "public_date": "2027-04-02", "family": "RGEA-SURVEY", "directness": "Primary observation", "excerpt": "Median quoted lead time for large power transformers: 131 weeks (2025 survey: 56 weeks). Seven test bays in the region can certify units above 100 MVA; Halvard operates three. Two domestic mills supply grain-oriented electrical steel, one of them Corvane."},
    "E-G3": {"title": "Halvard Transformer Works, annual report 2026, note 14 (backlog)", "source_type": "Company filing", "publisher": "Halvard Transformer Works (fictional)", "public_date": "2027-03-10", "family": "HTW-FILINGS", "directness": "Primary observation", "excerpt": "Order backlog at 31 December 2026 was 2,950 (2025: 1,240), equal to about 2.4 years of 2026 revenue of 1,230. Shipments grew 9%. Four framework agreements with utilities set pricing mechanics but do not commit volumes."},
    "E-G4": {"title": "Halvard Transformer Works, Q1 2027 earnings call", "source_type": "Earnings call (management statement)", "publisher": "Halvard Transformer Works (fictional)", "public_date": "2027-05-06", "family": "HTW-MANAGEMENT", "directness": "Management statement", "excerpt": "Chief executive: \"We are in advanced discussions with one of the largest hyperscale operators about a multi-year capacity reservation.\" No counterparty, volume or terms were disclosed."},
    "E-G5": {"title": "Halvard announces capacity expansion", "source_type": "Company release", "publisher": "Halvard Transformer Works (fictional)", "public_date": "2027-01-20", "family": "HTW-RELEASE-0120", "directness": "Management statement", "excerpt": "Halvard will invest 180 to add a fourth test bay and a second winding line, with first output expected in the second half of 2028. Funding sources were not specified."},
    "E-G6": {"title": "Wire story: \"Halvard to expand transformer output\"", "source_type": "Secondary reporting", "publisher": "Fictional newswire", "public_date": "2027-01-20", "family": "HTW-RELEASE-0120", "directness": "Derivative reporting", "excerpt": "Halvard Transformer Works said on Wednesday it would invest 180 to add a fourth test bay and a second winding line, with output from late 2028. (This story restates the company release E-G5. It is the same evidence family, not independent corroboration.)"},
    "E-G7": {"title": "Ridgeway Data Parks, quarterly report Q4 2026", "source_type": "Company filing", "publisher": "Ridgeway Data Parks (fictional developer)", "public_date": "2027-02-27", "family": "RDP-FILINGS", "directness": "Primary observation", "excerpt": "Energization of two campuses moved from 2027 to 2028 because substation transformers could not be delivered earlier. Equipment cost estimates for the campuses rose 18%."},
    "E-G8": {"title": "Halvard Transformer Works, annual report 2026, note 22 (contracts)", "source_type": "Company filing", "publisher": "Halvard Transformer Works (fictional)", "public_date": "2027-03-10", "family": "HTW-FILINGS", "directness": "Primary observation", "excerpt": "Two orders signed in 2026, from North Valley Power and from an undisclosed utility, together 620 of backlog, carry cancellation fees of 25% of contract value. Contracts signed since January 2026 include escalation clauses linked to an electrical-steel price index. Terms of earlier backlog are not described."},
    "E-G9": {"title": "Trade-press report of an overseas transformer plant", "source_type": "Secondary reporting", "publisher": "Fictional trade journal", "public_date": "2027-05-19", "family": "TRADE-PRESS-0519", "directness": "Derivative reporting", "excerpt": "An unnamed overseas manufacturer is said to be evaluating a plant in the region that could ship large units from 2029, according to people familiar with the plans. The report cites no filing or company statement."},
    "E-A1": {"title": "Manufacturing job openings and wages, Q1 2027", "source_type": "Government data", "publisher": "Fictional national statistics office", "public_date": "2027-04-25", "family": "STATS-OFFICE", "directness": "Primary observation", "excerpt": "Unfilled manufacturing positions stayed above 780,000 for the sixth consecutive quarter, near the highest level in a decade. Median hourly earnings for plant production workers rose 9.1% year on year (2019 to 2025 average: 3.2%)."},
    "E-A2": {"title": "Automation orders statistics, Q1 2027", "source_type": "Secondary reporting", "publisher": "Fictional automation industry association", "public_date": "2027-05-04", "family": "AUTOMATION-ASSOC", "directness": "Primary observation", "excerpt": "Orders for robot cells rose 31% year on year and orders for motion-control components 27%. Three component makers, including Tessaline, supply about 60% of the region's servo motors. Humanoid robots are not yet reported as a category; no commercial fleet deployments were recorded."},
    "E-A3": {"title": "Plant managers survey: automation plans", "source_type": "Secondary reporting", "publisher": "Fictional manufacturing trade association", "public_date": "2027-03-30", "family": "MFG-SURVEY", "directness": "Primary observation", "excerpt": "64% of responding plants plan automation spending in the next 18 months, citing hiring difficulty first. Respondents expect payback within three years. The association counts more than 400 independent integrators that install robot cells."},
    "E-A4": {"title": "Tessaline Motion, annual report 2026", "source_type": "Company filing", "publisher": "Tessaline Motion (fictional)", "public_date": "2027-02-20", "family": "TSM-FILINGS", "directness": "Primary observation", "excerpt": "Revenue 10,000; firm free-cash-flow margin 12% (average 2022 to 2026: 11.8%). Orders rose 28%. List-price increases of 4% held through the year. Net debt 2,000; diluted shares 500. Multi-year supply agreements with three robot-cell builders. Capital spending 3% of revenue."},
    "E-A5": {"title": "Tessaline Motion, investor day presentation", "source_type": "Company release", "publisher": "Tessaline Motion (fictional)", "public_date": "2027-03-15", "family": "TSM-MANAGEMENT", "directness": "Management statement", "excerpt": "Management presented a program to raise the free-cash-flow margin from 12% to 15% by 2029 through plant consolidation and a higher share of controller software."},
    "E-A6": {"title": "Brindle Automation Services, quarterly report Q1 2027", "source_type": "Company filing", "publisher": "Brindle Automation Services (fictional)", "public_date": "2027-05-12", "family": "BAS-FILINGS", "directness": "Primary observation", "excerpt": "Revenue rose 30% year on year. Gross margin was 17.8% (prior year 18.1%). Technician wages rose 11%. Working capital rose by 46 and was funded by an equity offering that increased shares outstanding by 8%."},
    "E-A7": {"title": "Brindle Automation Services, customer contract summary", "source_type": "Contract summary", "publisher": "Brindle Automation Services (fictional)", "public_date": "2027-05-12", "family": "BAS-FILINGS", "directness": "Primary observation", "excerpt": "Projects are fixed-price. The two largest customers, 31% of revenue, re-tender installation capacity every quarter among at least three integrators."},
    "E-A8": {"title": "Arvenna Robotics, quarterly report Q1 2027", "source_type": "Company filing", "publisher": "Arvenna Robotics (fictional)", "public_date": "2027-05-14", "family": "ARV-FILINGS", "directness": "Primary observation", "excerpt": "No revenue. Operating cash outflow 38 in the quarter; cash 112. Management has concluded that substantial doubt exists about the company's ability to continue as a going concern. Convertible notes of 150 mature in March 2028. The seed investor has sold most of its stake."},
    "E-A9": {"title": "Arvenna Robotics announces automaker pilot", "source_type": "Company release", "publisher": "Arvenna Robotics (fictional)", "public_date": "2027-04-08", "family": "ARV-RELEASE-0408", "directness": "Management statement", "excerpt": "Arvenna said a \"global automaker\" will pilot its humanoid robots at one plant. The company did not name the automaker or disclose scope, duration or payment, and said humanoids could \"address the entire labor gap\"."},
    "E-A10": {"title": "Tessaline Motion, share price around investor day", "source_type": "Market data", "publisher": "Synthetic price series", "public_date": "2027-03-16", "family": "SYNTHETIC-PRICES", "directness": "Market data", "excerpt": "Synthetic closing price 50.00 on 2027-03-14 and 60.00 on 2027-03-16 (+20%). This is an invented series, not an observed market price."},
    "E-R1": {"title": "Final rule R: certified components for equipment class E", "source_type": "Regulatory filing", "publisher": "Fictional equipment safety regulator", "public_date": "2027-03-01", "family": "REG-RULE-R", "directness": "Primary observation", "excerpt": "From 2028-09-01, equipment of class E offered for sale must incorporate components certified to standard S. Certification is granted after a twelve-month field-test program."},
    "E-R2": {"title": "Standard S certification registry, extract", "source_type": "Government data", "publisher": "Fictional certification registry", "public_date": "2027-03-01", "family": "REG-REGISTRY", "directness": "Primary observation", "excerpt": "Certified: Sorrel Components (certified 2026-11-30). Applications in field test: Quillon Devices (entered 2026-12-15). No other applications are listed."},
    "E-R3": {"title": "Sorrel Components: certification and capacity plans", "source_type": "Company release", "publisher": "Sorrel Components (fictional)", "public_date": "2027-03-02", "family": "SRL-RELEASE-0302", "directness": "Management statement", "excerpt": "Sorrel is the first and only supplier certified to standard S. It plans to double capacity before the 2028 compliance date. The release does not state the cost or funding of the expansion."},
    "E-R4": {"title": "Wire story: \"Sorrel sole certified supplier under rule R\"", "source_type": "Secondary reporting", "publisher": "Fictional newswire", "public_date": "2027-03-02", "family": "SRL-RELEASE-0302", "directness": "Derivative reporting", "excerpt": "Sorrel Components said it is the only supplier certified under the new standard and plans to double capacity. (This story restates release E-R3. Same evidence family; it adds no independent support.)"},
    "E-R5": {"title": "Quillon Devices, annual report 2026", "source_type": "Company filing", "publisher": "Quillon Devices (fictional)", "public_date": "2027-03-20", "family": "QLN-FILINGS", "directness": "Management statement", "excerpt": "Management expects certification to standard S about twelve months after entering field testing, which began in December 2026."},
    "E-R6": {"title": "Brannock Equipment, annual report 2026", "source_type": "Company filing", "publisher": "Brannock Equipment (fictional equipment maker)", "public_date": "2027-03-24", "family": "BRN-FILINGS", "directness": "Primary observation", "excerpt": "Components for class E are bought under annual contracts that renew each October. Redesign for standard S is expected to cost 14. Brannock competes with two other makers of class E equipment."},
    "E-R7": {"title": "Delmont Controls, current report", "source_type": "Company filing", "publisher": "Delmont Controls (fictional)", "public_date": "2027-03-28", "family": "DLM-FILINGS", "directness": "Primary observation", "excerpt": "Delmont recorded an impairment of 22 on its legacy component line, which will not be certified to standard S. The line contributed 9% of 2026 revenue."},
    "E-R8": {"title": "Sorrel Components, share price after rule R", "source_type": "Market data", "publisher": "Synthetic price series", "public_date": "2027-03-02", "family": "SYNTHETIC-PRICES", "directness": "Market data", "excerpt": "Synthetic closing price 20.10 on 2027-03-01 and 26.90 on 2027-03-02 (+34%). Invented series; not an observed market price."}
  },
  "inflections": [
    {
      "id": "grid-equipment",
      "short_title": "Grid equipment",
      "title": "Electrification demand meets constrained grid-equipment supply",
      "as_of": "2027-06-30",
      "what_changed": "Requests to connect large electrical loads roughly tripled in two years, mostly from data centers, while quoted lead times for large power transformers more than doubled, from 56 to 131 weeks.",
      "baseline": "Through 2025, transformer demand followed utility replacement cycles, lead times were about a year, and the region's test bays had spare capacity.",
      "mechanism": "Demand is rising faster than specialized capacity can expand: winding lines, high-voltage test bays and electrical steel. Orders queue into multi-year backlogs, and prices can rise until capacity catches up.",
      "horizon": "About 2 to 4 years, bounded by announced capacity additions and imports.",
      "evidence_ids": ["E-G1", "E-G2", "E-G7"],
      "main_uncertainty": "Whether new capacity and imports arrive before today's backlog converts to revenue, and whether backlog orders can be cancelled or repriced.",
      "price_note": "Share-price moves of grid-equipment makers are not used to establish this inflection.",
      "candidate_note": "One plausible beneficiary with incomplete validation. No candidate here is presented as a supported asymmetric opportunity.",
      "chain": {
        "change": {"text": "Large-load connection requests tripled; transformer lead times more than doubled.", "status": "SOURCED", "evidence_ids": ["E-G1", "E-G2"]},
        "mechanism": {"text": "Demand outruns specialized capacity, so orders queue into backlog and pricing can rise.", "status": "SOURCED", "evidence_ids": ["E-G2", "E-G3"], "link_status": "SOURCED"}
      },
      "candidates": [
        {"company_id": "halvard", "position": {"text": "Holds 3 of 7 test bays; new contracts carry steel-price escalation.", "status": "SOURCED", "evidence_ids": ["E-G2", "E-G8"]}, "link_to_position": "SOURCED", "financials": {"text": "Backlog of 2.4 years of revenue; margin uplift would be transitional.", "status": "HYPOTHESIS"}, "link_to_financials": "HYPOTHESIS", "expectations": {"text": "Comparison unavailable: a reverting margin path cannot be expressed.", "status": "UNKNOWN"}, "link_to_expectations": "UNKNOWN"},
        {"company_id": "corvane", "position": {"text": "One of two domestic electrical-steel mills; whether that is a bottleneck is unsupported.", "status": "HYPOTHESIS", "evidence_ids": ["E-G2"]}, "link_to_position": "HYPOTHESIS", "financials": {"text": "No financial evidence in the packet.", "status": "UNKNOWN"}, "link_to_financials": "UNKNOWN", "expectations": {"text": "Not assessed.", "status": "UNKNOWN"}, "link_to_expectations": "UNKNOWN"}
      ],
      "parties": [
        {"name": "Halvard Transformer Works", "company_id": "halvard", "kind": "Listed company (fictional)", "roles": {"exposed": {"status": "SOURCED", "note": "Makes the constrained product; backlog 2,950.", "evidence_ids": ["E-G3"]}, "operational": {"status": "SOURCED", "note": "Backlog up 2.4 times; shipments up 9%.", "evidence_ids": ["E-G3"]}, "retained": {"status": "HYPOTHESIS", "note": "Escalation clauses protect margins on new contracts; retention on older backlog is not described.", "evidence_ids": ["E-G8"]}, "absorbs": {"status": null}}},
        {"name": "Corvane Electrical Steel", "company_id": "corvane", "kind": "Listed company (fictional)", "roles": {"exposed": {"status": "HYPOTHESIS", "note": "Supplies grain-oriented electrical steel to transformer makers.", "evidence_ids": ["E-G2"]}, "operational": {"status": "UNKNOWN", "note": "No volume or price evidence in the packet."}, "retained": {"status": "UNKNOWN", "note": "No evidence that steel scarcity gives Corvane pricing power."}, "absorbs": {"status": null}}},
        {"name": "Utilities and their ratepayers", "kind": "Group", "roles": {"exposed": {"status": "SOURCED", "note": "Must connect the new loads.", "evidence_ids": ["E-G1"]}, "operational": {"status": null}, "retained": {"status": null}, "absorbs": {"status": "HYPOTHESIS", "note": "Higher equipment costs are probably recovered through rate cases; the pass-through is not established."}}},
        {"name": "Data-center developers", "kind": "Group, including Ridgeway Data Parks (fictional)", "roles": {"exposed": {"status": "SOURCED", "note": "Energization delayed a year.", "evidence_ids": ["E-G7"]}, "operational": {"status": null}, "retained": {"status": null}, "absorbs": {"status": "SOURCED", "note": "Equipment cost estimates up 18%; delays push out revenue.", "evidence_ids": ["E-G7"]}}},
        {"name": "New transformer capacity, not yet identified", "kind": "Unidentified party", "roles": {"exposed": {"status": null}, "operational": {"status": "HYPOTHESIS", "note": "A reported overseas plant could ship from 2029. This would end the scarcity.", "evidence_ids": ["E-G9"]}, "retained": {"status": "UNKNOWN", "note": "Identity and terms unknown."}, "absorbs": {"status": null}}}
      ],
      "unsupported_links": [
        {"text": "Electrical-steel scarcity → pricing power for Corvane", "why": "The packet names Corvane as a supplier but has no evidence about steel prices, contracts or capacity.", "status": "UNKNOWN"},
        {"text": "Data-center demand → Halvard margins after new capacity arrives", "why": "No evidence describes pricing once lead times ease. The uplift is assumed to be transitional.", "status": "HYPOTHESIS"}
      ],
      "searches": [
        {"question": "Which manufacturers have announced transformer capacity in the region?", "scope": "Fixture packet E-G1 to E-G9", "outcome": "One derivative trade-press report of an unnamed overseas plant (E-G9). No filing or company statement found.", "status": "NONE_FOUND"}
      ],
      "correlation_notes": ["E-G5 and E-G6 are one evidence family: a company release and a wire story restating it."]
    },
    {
      "id": "labor-automation",
      "short_title": "Labor and automation",
      "title": "Labor constraints increase demand for industrial automation",
      "as_of": "2027-05-31",
      "what_changed": "Unfilled manufacturing positions stayed near a decade high for six quarters, and plant wages rose about 9% a year, against about 3% before. Robot-cell orders rose 31% and motion-component orders 27% year on year.",
      "baseline": "Before 2026, automation orders grew roughly in line with industrial production, and wage growth was near 3% a year.",
      "mechanism": "Persistent shortages and faster wage growth shorten the payback on automation, so plants bring forward robot cells and the motion components inside them.",
      "horizon": "About 3 to 5 years, and sensitive to the industrial cycle.",
      "evidence_ids": ["E-A1", "E-A2", "E-A3"],
      "main_uncertainty": "Whether the order surge is a durable shift or a pull-forward that reverses with the industrial cycle. The packet holds six quarters of data, not a full cycle.",
      "price_note": "Tessaline's 20% share-price rise on its investor day (E-A10) is market data. It is not evidence of the inflection.",
      "candidate_note": "No supported asymmetric candidate in this inflection. The business that retains value appears already reflected in the illustrative price, the business with more activity does not retain the value, and the large-upside narrative fails the survival gate.",
      "chain": {
        "change": {"text": "Openings near a decade high; wages up 9%; automation orders up 27 to 31%.", "status": "SOURCED", "evidence_ids": ["E-A1", "E-A2"]},
        "mechanism": {"text": "Shorter automation payback brings purchases forward.", "status": "SOURCED", "evidence_ids": ["E-A3"], "link_status": "SOURCED"}
      },
      "candidates": [
        {"company_id": "tessaline", "position": {"text": "One of three makers supplying 60% of servo motors; 4% price rises held.", "status": "SOURCED", "evidence_ids": ["E-A2", "E-A4"]}, "link_to_position": "SOURCED", "financials": {"text": "Margin program from 12% to 15% is management's plan.", "status": "HYPOTHESIS"}, "link_to_financials": "HYPOTHESIS", "expectations": {"text": "Illustrative conditional solve: the synthetic price already requires more than the base case.", "status": "HYPOTHESIS"}, "link_to_expectations": "HYPOTHESIS"},
        {"company_id": "brindle", "position": {"text": "One of 400+ integrators; largest customers re-tender every quarter.", "status": "SOURCED", "evidence_ids": ["E-A3", "E-A7"]}, "link_to_position": "SOURCED", "financials": {"text": "Revenue up 30%, gross margin flat, shares up 8%.", "status": "CONTRADICTED", "evidence_ids": ["E-A6"]}, "link_to_financials": "CONTRADICTED", "expectations": {"text": "Comparison unavailable: dilution and basis unresolved.", "status": "UNKNOWN"}, "link_to_expectations": "UNKNOWN"},
        {"company_id": "arvenna", "position": {"text": "Humanoid narrative; the only pilot is unnamed, with no disclosed terms.", "status": "HYPOTHESIS", "evidence_ids": ["E-A9"]}, "link_to_position": "HYPOTHESIS", "financials": {"text": "No revenue; burning 38 a quarter; going-concern doubt.", "status": "SOURCED", "evidence_ids": ["E-A8"]}, "link_to_financials": "UNKNOWN", "expectations": {"text": "Reverse valuation inapplicable before revenue.", "status": "UNKNOWN"}, "link_to_expectations": "UNKNOWN"}
      ],
      "parties": [
        {"name": "Tessaline Motion", "company_id": "tessaline", "kind": "Listed company (fictional)", "roles": {"exposed": {"status": "SOURCED", "note": "Sells servo motors and controllers into robot cells.", "evidence_ids": ["E-A4"]}, "operational": {"status": "SOURCED", "note": "Orders up 28%; price rises held.", "evidence_ids": ["E-A4"]}, "retained": {"status": "HYPOTHESIS", "note": "Margin history is sourced; the uplift to 15% is a management program.", "evidence_ids": ["E-A4", "E-A5"]}, "absorbs": {"status": null}}},
        {"name": "Brindle Automation Services", "company_id": "brindle", "kind": "Listed company (fictional)", "roles": {"exposed": {"status": "SOURCED", "note": "Installs the robot cells.", "evidence_ids": ["E-A6"]}, "operational": {"status": "SOURCED", "note": "Revenue up 30%.", "evidence_ids": ["E-A6"]}, "retained": {"status": "CONTRADICTED", "note": "Gross margin slightly down; wages up 11%; growth funded with new shares.", "evidence_ids": ["E-A6", "E-A7"]}, "absorbs": {"status": null}}},
        {"name": "Arvenna Robotics", "company_id": "arvenna", "kind": "Listed company (fictional)", "roles": {"exposed": {"status": "HYPOTHESIS", "note": "Claims humanoids address the labor gap.", "evidence_ids": ["E-A9"]}, "operational": {"status": "UNKNOWN", "note": "No revenue and no disclosed deployment."}, "retained": {"status": "UNKNOWN", "note": "Nothing to retain yet."}, "absorbs": {"status": null}}},
        {"name": "Manufacturers adopting automation", "kind": "Group", "roles": {"exposed": {"status": "SOURCED", "note": "64% plan automation spending.", "evidence_ids": ["E-A3"]}, "operational": {"status": "HYPOTHESIS", "note": "Expect payback within three years."}, "retained": {"status": null}, "absorbs": {"status": "SOURCED", "note": "They pay the capital cost.", "evidence_ids": ["E-A3"]}}},
        {"name": "Plant workers", "kind": "Group", "roles": {"exposed": {"status": "SOURCED", "note": "Wages up 9.1%.", "evidence_ids": ["E-A1"]}, "operational": {"status": null}, "retained": {"status": null}, "absorbs": {"status": "HYPOTHESIS", "note": "Some roles may be displaced over time; the packet does not measure this."}}},
        {"name": "Maintenance and software for installed cells", "kind": "Unidentified party", "roles": {"exposed": {"status": null}, "operational": {"status": "HYPOTHESIS", "note": "A growing installed base needs service and software."}, "retained": {"status": "UNKNOWN", "note": "No provider is identified in the packet."}, "absorbs": {"status": null}}}
      ],
      "unsupported_links": [
        {"text": "Humanoid robots → closing the labor gap at scale", "why": "No commercial deployment is recorded (E-A2); the only pilot is a management statement with no terms (E-A9).", "status": "HYPOTHESIS"},
        {"text": "Order surge → durable demand", "why": "Six quarters of data do not cover an industrial cycle.", "status": "UNKNOWN"}
      ],
      "searches": [
        {"question": "Which companies provide maintenance or software for installed robot cells?", "scope": "Fixture packet E-A1 to E-A10", "outcome": "No provider named.", "status": "NONE_FOUND"}
      ],
      "correlation_notes": ["E-A4 and E-A5 come from the same company: the margin history is a filing, and the 15% target is management's statement."]
    },
    {
      "id": "qualification-rule",
      "short_title": "Qualification rule",
      "title": "A regulatory change creates a supplier-qualification bottleneck",
      "as_of": "2027-04-15",
      "what_changed": "Final rule R, published on 1 March 2027, requires equipment of class E sold after 1 September 2028 to use components certified to standard S. At publication only Sorrel Components is certified.",
      "baseline": "Before the rule, components from any of four suppliers could be used, and prices were set in annual competitive tenders.",
      "mechanism": "The rule turns an open component market into a single-supplier market until a second source certifies, which shifts bargaining power to the certified supplier for a limited period.",
      "horizon": "From publication until a second source certifies, expected about 12 months after field testing began. The compliance deadline is 1 September 2028.",
      "evidence_ids": ["E-R1", "E-R2"],
      "main_uncertainty": "How long the single-supplier window lasts, and whether Sorrel's contracts let it reprice before a second source certifies.",
      "price_note": "Sorrel's 34% share-price rise on 2 March (E-R8) is market data. The inflection rests on the rule and the registry, not on the price move, which raises the burden of proof.",
      "candidate_note": "A plausible beneficiary whose classification is withheld: survival is unknown and the expectations comparison is unavailable.",
      "chain": {
        "change": {"text": "Rule R mandates certified components from September 2028; one supplier is certified.", "status": "SOURCED", "evidence_ids": ["E-R1", "E-R2"]},
        "mechanism": {"text": "A single qualified supplier gains bargaining power until a second source certifies.", "status": "HYPOTHESIS", "evidence_ids": ["E-R2", "E-R5"], "link_status": "SOURCED"}
      },
      "candidates": [
        {"company_id": "sorrel", "position": {"text": "Sole certified supplier; plans to double capacity.", "status": "SOURCED", "evidence_ids": ["E-R2", "E-R3"]}, "link_to_position": "SOURCED", "financials": {"text": "Volume follows the rule; price depends on unknown contract terms.", "status": "HYPOTHESIS"}, "link_to_financials": "HYPOTHESIS", "expectations": {"text": "Comparison unavailable; a 34% event move raises the burden of proof.", "status": "UNKNOWN"}, "link_to_expectations": "UNKNOWN"},
        {"company_id": "quillon", "position": {"text": "In field test; expects certification about 12 months in.", "status": "SOURCED", "evidence_ids": ["E-R2", "E-R5"]}, "link_to_position": "SOURCED", "financials": {"text": "Gains only after certification; ends Sorrel's window.", "status": "HYPOTHESIS"}, "link_to_financials": "HYPOTHESIS", "expectations": {"text": "Not assessed.", "status": "UNKNOWN"}, "link_to_expectations": "UNKNOWN"},
        {"company_id": "delmont", "position": {"text": "Legacy component line will not be certified.", "status": "SOURCED", "evidence_ids": ["E-R7"]}, "link_to_position": "SOURCED", "financials": {"text": "Impairment of 22; the line was 9% of revenue.", "status": "SOURCED", "evidence_ids": ["E-R7"]}, "link_to_financials": "SOURCED", "expectations": {"text": "Not assessed; listed as a party that loses.", "status": "UNKNOWN"}, "link_to_expectations": "UNKNOWN"}
      ],
      "parties": [
        {"name": "Sorrel Components", "company_id": "sorrel", "kind": "Listed company (fictional)", "roles": {"exposed": {"status": "SOURCED", "note": "Sole certified supplier.", "evidence_ids": ["E-R2"]}, "operational": {"status": "HYPOTHESIS", "note": "Volume follows the mandate; price gains depend on contract terms.", "evidence_ids": ["E-R1"]}, "retained": {"status": "HYPOTHESIS", "note": "Bounded by Quillon's certification and by capacity spending."}, "absorbs": {"status": null}}},
        {"name": "Quillon Devices", "company_id": "quillon", "kind": "Listed company (fictional)", "roles": {"exposed": {"status": "SOURCED", "note": "In field test since December 2026.", "evidence_ids": ["E-R2"]}, "operational": {"status": "HYPOTHESIS", "note": "Gains after certification.", "evidence_ids": ["E-R5"]}, "retained": {"status": "UNKNOWN", "note": "Depends on the price level once two suppliers compete."}, "absorbs": {"status": null}}},
        {"name": "Equipment makers (three, including Brannock Equipment)", "kind": "Group of listed companies (fictional)", "roles": {"exposed": {"status": "SOURCED", "note": "Must redesign; cost about 14 at Brannock.", "evidence_ids": ["E-R6"]}, "operational": {"status": null}, "retained": {"status": null}, "absorbs": {"status": "HYPOTHESIS", "note": "Whether they can pass higher component costs on to buyers is unknown."}}},
        {"name": "Delmont Controls", "company_id": "delmont", "kind": "Listed company (fictional)", "roles": {"exposed": {"status": "SOURCED", "note": "Legacy product becomes obsolete.", "evidence_ids": ["E-R7"]}, "operational": {"status": null}, "retained": {"status": null}, "absorbs": {"status": "SOURCED", "note": "Impairment of 22.", "evidence_ids": ["E-R7"]}}},
        {"name": "Installers", "kind": "Group, private and fragmented", "roles": {"exposed": {"status": "HYPOTHESIS", "note": "Retrofit work may rise before the deadline."}, "operational": {"status": "HYPOTHESIS", "note": "More activity."}, "retained": {"status": "HYPOTHESIS", "note": "Low barriers suggest little retained value."}, "absorbs": {"status": null}}},
        {"name": "Equipment buyers", "kind": "Group", "roles": {"exposed": {"status": "HYPOTHESIS", "note": "Pay for compliant equipment."}, "operational": {"status": null}, "retained": {"status": null}, "absorbs": {"status": "HYPOTHESIS", "note": "Bear any cost the makers pass through."}}},
        {"name": "Further certification applicants", "kind": "Unidentified party", "roles": {"exposed": {"status": null}, "operational": {"status": "NONE_FOUND", "note": "The registry lists no applicant other than Quillon.", "evidence_ids": ["E-R2"]}, "retained": {"status": null}, "absorbs": {"status": null}}}
      ],
      "unsupported_links": [
        {"text": "Rule R → equipment makers' demand → Sorrel pricing power", "why": "The middle hop has no evidence: whether the makers must accept higher prices depends on contract terms the packet does not disclose. The annual contracts renew in October (E-R6).", "status": "HYPOTHESIS"},
        {"text": "Share-price rise → evidence of value capture", "why": "A price move is market data, not a business-state change. It raises the burden of proof and establishes nothing by itself.", "status": "CONTRADICTED"}
      ],
      "searches": [
        {"question": "Has any supplier other than Quillon applied for certification?", "scope": "Registry extract E-R2 and fixture packet E-R1 to E-R8", "outcome": "None listed.", "status": "NONE_FOUND"}
      ],
      "correlation_notes": ["E-R3 and E-R4 are one evidence family: a company release and a wire story restating it. They count once."]
    }
  ],
  "companies": {
    "halvard": {
      "name": "Halvard Transformer Works",
      "fictional_id": "SYN-HTW",
      "inflection_id": "grid-equipment",
      "as_of": "2027-06-30",
      "depth": "developed",
      "contrast": "A plausible beneficiary with incomplete validation",
      "one_line": "Mid-sized maker of large power transformers with a multi-year backlog.",
      "connection": "Halvard makes the product that is scarce. Its backlog rose to about 2.4 years of revenue as lead times lengthened, which shows exposure and operational benefit. Whether it keeps the benefit depends on contract terms, cancellation rights and how fast new capacity arrives.",
      "connection_evidence": ["E-G2", "E-G3"],
      "determinants": [
        {"name": "Bottleneck control", "status": "SOURCED", "text": "Operates 3 of the region's 7 high-voltage test bays.", "evidence_ids": ["E-G2"]},
        {"name": "Pricing and pass-through", "status": "SOURCED", "text": "Contracts since January 2026 link price to an electrical-steel index.", "evidence_ids": ["E-G8"]},
        {"name": "Contractual protection", "status": "UNKNOWN", "text": "Two orders (620 of 2,950) carry 25% cancellation fees. Terms of the rest of the backlog are not described.", "evidence_ids": ["E-G8"]},
        {"name": "Competitive entry", "status": "HYPOTHESIS", "text": "An overseas plant is reported, from a derivative source with no filing; earliest shipments 2029.", "evidence_ids": ["E-G9"]},
        {"name": "Bargaining power", "status": "HYPOTHESIS", "text": "Customers are large utilities with framework agreements that set pricing mechanics but not volumes.", "evidence_ids": ["E-G3"]},
        {"name": "Substitution", "status": "UNKNOWN", "text": "The packet says nothing about alternatives to large transformers."},
        {"name": "Required reinvestment", "status": "SOURCED", "text": "Expansion of 180 announced; funding not specified.", "evidence_ids": ["E-G5", "E-G6"]}
      ],
      "transmission": [
        {"stage": "Demand", "status": "SOURCED", "text": "Backlog 2,950 against 2026 revenue of 1,230.", "evidence_ids": ["E-G3"]},
        {"stage": "Revenue", "status": "HYPOTHESIS", "text": "Backlog converts over 2027 to 2029 if throughput rises as planned. Shipments grew only 9% in 2026."},
        {"stage": "Margins", "status": "HYPOTHESIS", "text": "Margins rise while scarcity sets prices, then revert as capacity arrives. This is a transitional path, not a new steady state."},
        {"stage": "Cash flow", "status": "HYPOTHESIS", "text": "Customer deposits help; the expansion absorbs part of the operating cash flow."},
        {"stage": "Per-share value", "status": "UNKNOWN", "text": "The share-count path and the funding of the expansion are not established."}
      ],
      "assumptions": [
        {"text": "Backlog orders are not cancelled or repriced downward.", "status": "UNKNOWN", "falsifier": "Disclosure of cancellations or renegotiated prices on material orders."},
        {"text": "Escalation clauses cover rising steel costs.", "status": "SOURCED", "falsifier": "Gross margin falls while steel prices rise.", "evidence_ids": ["E-G8"]},
        {"text": "New regional capacity arrives no earlier than 2029.", "status": "HYPOTHESIS", "falsifier": "A new entrant ships qualified units before 2029."},
        {"text": "The expansion is funded from operating cash and existing credit lines.", "status": "HYPOTHESIS", "falsifier": "An equity issue or a covenant amendment."}
      ],
      "survival": {
        "status": "PASS",
        "summary": "Established and profitable. The gate passes without requiring venture-style evidence; the expansion's funding is worth watching.",
        "dimensions": [
          {"name": "Cash runway", "status": "PASS", "text": "Profitable; no cash burn in the fixture."},
          {"name": "Near-term financing need", "status": "WATCH", "text": "Expansion of 180 with funding not specified.", "evidence_ids": ["E-G5"]},
          {"name": "Debt maturities", "status": "UNKNOWN", "text": "Not in the packet."},
          {"name": "Going-concern, accounting or governance flags", "status": "PASS", "text": "None in the packet."}
        ]
      },
      "validation": {
        "summary": "Two signed orders with cancellation fees are real economic commitments. Everything else is non-binding or reported only by management.",
        "validators": [
          {"name": "North Valley Power", "relationship": "Signed order with a 25% cancellation fee", "strength": "Signed contract", "exposure": "Economically meaningful", "independence": "NVP", "status": "SOURCED", "evidence_ids": ["E-G8"], "note": "Also a customer-advisory member. Counted once."},
          {"name": "Undisclosed utility", "relationship": "Signed order with a 25% cancellation fee", "strength": "Signed contract", "exposure": "Economically meaningful", "independence": "Undisclosed counterparty", "status": "SOURCED", "evidence_ids": ["E-G8"], "note": "Economic evidence comes from the disclosed terms. The counterparty's identity earns no credit and is not guessed."},
          {"name": "Four utilities, framework agreements", "relationship": "Pricing mechanics, no committed volume", "strength": "Non-binding", "exposure": "None committed", "independence": "Four groups", "status": "SOURCED", "evidence_ids": ["E-G3"], "note": "Shows relationships, not commitments."},
          {"name": "\"One of the largest hyperscale operators\"", "relationship": "Management says discussions are advanced", "strength": "Management claim", "exposure": "None disclosed", "independence": "Unverified", "status": "HYPOTHESIS", "evidence_ids": ["E-G4"], "note": "A prestigious name hinted by management is not validation."}
        ]
      },
      "expectations": {
        "comparison": "UNAVAILABLE",
        "illustrative_price": "42.00 (synthetic)",
        "explanation": "The comparison is not supported, for these reasons:",
        "missing_inputs": [
          "The thesis needs a margin path that rises and then reverts; the flat-margin reverse model cannot express it.",
          "The accounting basis of the projected cash flows is not declared.",
          "No verified share count at the reference date.",
          "The price is synthetic, not an observed market price."
        ],
        "note": "No growth-only workaround is used to fill the gap."
      },
      "scenarios": {
        "horizon": "Three years, to mid-2030",
        "probabilities": "Not assigned in this illustration, so no expected value is implied.",
        "completeness": "Not assessed. Omitted states include a steel-supply failure and a plant outage.",
        "valuation_basis": "Authored ranges, not computed by the engine.",
        "items": [
          {"name": "Bull", "assumptions": "Backlog converts on schedule; escalation holds; the entrant slips to 2030.", "revenue": "+45 to +60% cumulative", "margin": "Gross margin 30 to 33%", "fcf": "Positive after capex from 2028", "capital": "Expansion funded internally", "value": "55 to 70 per share"},
          {"name": "Base", "assumptions": "Conversion a year slower; margins revert from 2029.", "revenue": "+25 to +40% cumulative", "margin": "Gross margin 26 to 29%", "fcf": "Positive but thin while capex runs", "capital": "Credit line partly drawn", "value": "38 to 50 per share"},
          {"name": "Bear", "assumptions": "The entrant qualifies in 2028; two large orders are cancelled.", "revenue": "+5 to +15% cumulative", "margin": "Gross margin 21 to 24%", "fcf": "Negative in 2028", "capital": "Equity issue possible", "value": "24 to 32 per share"}
        ]
      },
      "assessments": {
        "evidence_confidence": {"level": "Medium", "why": "Backlog, test bays and contract terms are sourced. Retention, timing and funding are hypotheses."},
        "payoff_asymmetry": {"level": "Indeterminate", "why": "The ranges are authored, probabilities are unassigned, and the expectations comparison is unavailable."},
        "action_urgency": {"level": "Low", "why": "The fixture has no dated catalyst. The next evidence is the next backlog disclosure."}
      },
      "classification": {"label": "EMERGING_VALIDATION", "plain": "Emerging validation", "why": "Authored fixture content. Credible commitments are appearing, but they are concentrated in two orders and incomplete. It stays in research, not in a higher bucket."},
      "negative_evidence": [
        {"text": "Backlog grew far faster than shipments, so conversion is lagging.", "evidence_ids": ["E-G3"]},
        {"text": "A new overseas plant is reported, though only by a derivative source.", "evidence_ids": ["E-G9"]}
      ],
      "alternatives": ["Customers may be double-ordering across suppliers to secure delivery slots, so part of the backlog could vanish when lead times ease."],
      "falsifiers": ["Disclosed cancellations of material backlog orders.", "Gross margin flat while contract prices reportedly rise.", "Qualified output from a new regional entrant before 2029."],
      "next_evidence": [
        {"question": "Can the remaining backlog orders be cancelled?", "why": "If they can, revenue conversion is far less certain.", "source": "Contract notes; customer filings", "cost": "Low", "impact": "High"},
        {"question": "When would the reported overseas plant qualify units?", "why": "It bounds how long scarcity pricing lasts.", "source": "Permits; the manufacturer's own statements", "cost": "Medium", "impact": "High"},
        {"question": "How will the 180 expansion be funded?", "why": "Equity funding would dilute per-share value.", "source": "Next annual report; credit agreements", "cost": "Low", "impact": "Medium"}
      ]
    },
    "corvane": {
      "name": "Corvane Electrical Steel",
      "fictional_id": "SYN-CVS",
      "inflection_id": "grid-equipment",
      "as_of": "2027-06-30",
      "depth": "thin",
      "contrast": "An exposed company whose value-capture link is unsupported",
      "one_line": "One of two domestic mills making grain-oriented electrical steel.",
      "connection": "The survey names Corvane as a supplier of the steel that transformers need. The packet holds nothing about its prices, contracts or capacity, so any link from scarcity to Corvane's value is unsupported. Being in a growing supply chain is not value capture.",
      "connection_evidence": ["E-G2"],
      "determinants": [
        {"name": "Bottleneck control", "status": "HYPOTHESIS", "text": "One of two domestic mills. Import competition is not described."},
        {"name": "Pricing and pass-through", "status": "UNKNOWN", "text": "No price evidence."},
        {"name": "Contractual protection", "status": "UNKNOWN", "text": "No contract evidence."}
      ],
      "transmission": [
        {"stage": "Demand", "status": "HYPOTHESIS", "text": "More transformers need more electrical steel."},
        {"stage": "Revenue", "status": "UNKNOWN", "text": "Not in the packet."},
        {"stage": "Margins", "status": "UNKNOWN", "text": "Not in the packet."},
        {"stage": "Cash flow", "status": "UNKNOWN", "text": "Not in the packet."},
        {"stage": "Per-share value", "status": "UNKNOWN", "text": "Not in the packet."}
      ],
      "assumptions": [],
      "survival": {"status": "UNKNOWN", "summary": "No financial evidence in the packet. Unknown is not treated as a pass.", "dimensions": []},
      "validation": {"summary": "No validation evidence in the packet.", "validators": []},
      "expectations": {"comparison": "NOT_ASSESSED", "illustrative_price": null, "explanation": "Not assessed. Missing inputs:", "missing_inputs": ["Any financial statements", "A price", "An underwriting case"], "note": null},
      "scenarios": null,
      "assessments": {
        "evidence_confidence": {"level": "Low", "why": "Only a mention in a survey."},
        "payoff_asymmetry": {"level": "Not assessed", "why": "No scenarios exist."},
        "action_urgency": {"level": "Not assessed", "why": "Nothing to act on."}
      },
      "classification": {"label": null, "plain": "Not classified", "why": "Too little evidence to assess."},
      "negative_evidence": [],
      "alternatives": ["Transformer makers may source steel from abroad, so domestic scarcity may not bind."],
      "falsifiers": [],
      "next_evidence": [
        {"question": "Do Corvane's contracts let it pass on higher prices?", "why": "Without that, scarcity benefits its customers' suppliers, not Corvane.", "source": "Corvane filings", "cost": "Low", "impact": "High"}
      ]
    },
    "tessaline": {
      "name": "Tessaline Motion",
      "fictional_id": "SYN-TSM",
      "inflection_id": "labor-automation",
      "as_of": "2027-05-31",
      "depth": "developed",
      "contrast": "A real beneficiary whose upside is already reflected in the illustrative price",
      "one_line": "Mature maker of servo motors and motion controllers sold to robot-cell builders.",
      "connection": "Tessaline's components go into the robot cells plants are buying. Orders rose 28%, its price rises held, and it supplies a large share of the market with two peers. Management then announced a program to lift the cash margin from 12% to 15%.",
      "connection_evidence": ["E-A2", "E-A4", "E-A5"],
      "determinants": [
        {"name": "Pricing and pass-through", "status": "SOURCED", "text": "List-price increases of 4% held through 2026.", "evidence_ids": ["E-A4"]},
        {"name": "Competitive entry", "status": "HYPOTHESIS", "text": "Three makers hold about 60% of supply; there is no evidence of new entrants or share shifts.", "evidence_ids": ["E-A2"]},
        {"name": "Contractual protection", "status": "SOURCED", "text": "Multi-year supply agreements with three cell builders.", "evidence_ids": ["E-A4"]},
        {"name": "Substitution", "status": "HYPOTHESIS", "text": "Integrated drives could displace separate controllers over time."},
        {"name": "Required reinvestment", "status": "SOURCED", "text": "Capital spending about 3% of revenue.", "evidence_ids": ["E-A4"]}
      ],
      "transmission": [
        {"stage": "Demand", "status": "SOURCED", "text": "Orders up 28%.", "evidence_ids": ["E-A4"]},
        {"stage": "Revenue", "status": "SOURCED", "text": "Revenue 10,000 in 2026.", "evidence_ids": ["E-A4"]},
        {"stage": "Margins", "status": "HYPOTHESIS", "text": "Cash margin 12% historically (sourced); 15% by 2029 is management's program.", "evidence_ids": ["E-A4", "E-A5"]},
        {"stage": "Cash flow", "status": "HYPOTHESIS", "text": "Low capital intensity lets most of a margin gain reach free cash flow."},
        {"stage": "Per-share value", "status": "SOURCED", "text": "Net debt 2,000; diluted shares 500.", "evidence_ids": ["E-A4"]}
      ],
      "assumptions": [
        {"text": "The margin program reaches about 15%.", "status": "HYPOTHESIS", "falsifier": "The cash margin stays near 12% through 2028."},
        {"text": "Revenue grows about 5% a year over five years.", "status": "HYPOTHESIS", "falsifier": "Orders turn negative while labor indicators stay tight."},
        {"text": "Discount rate 9%, terminal growth 2.5%, five forecast years.", "status": "HYPOTHESIS", "falsifier": "These are stated modelling assumptions, not observations; the sensitivity below shows how much they matter."}
      ],
      "survival": {
        "status": "PASS",
        "summary": "Mature and profitable, with moderate net debt. Passes without venture-style evidence.",
        "dimensions": [
          {"name": "Cash runway", "status": "PASS", "text": "Positive free cash flow.", "evidence_ids": ["E-A4"]},
          {"name": "Debt burden", "status": "PASS", "text": "Net debt 2,000 against revenue of 10,000.", "evidence_ids": ["E-A4"]}
        ]
      },
      "validation": {
        "summary": "Three independent cell builders hold multi-year supply agreements. That validates that the business is real. It does not make the shares attractive.",
        "validators": [
          {"name": "Three robot-cell builders", "relationship": "Multi-year supply agreements", "strength": "Signed contract", "exposure": "Economically meaningful", "independence": "Three groups", "status": "SOURCED", "evidence_ids": ["E-A4"], "note": "Validation verifies reality, not attractiveness."}
        ]
      },
      "expectations": {
        "comparison": "ILLUSTRATIVE_SOLVE",
        "illustrative_price": "60.00 (synthetic; 50.00 before the investor day)",
        "explanation": "A conditional reverse solve, within this synthetic model only. Its basis is declared consistent by construction: the same firm-level cash margin is used on both sides. It is not an observed market expectation, and in the engine no real comparison passes today.",
        "provenance": "Numbers reproduced from the design review's synthetic Example C (§8.3), which computed them with the engine's reverse-DCF model. They were not recomputed for this demo.",
        "solve": [
          {"price": "50.00 (before)", "solved_for": "Revenue growth", "held": "Margin 12%", "result": "10.94% a year"},
          {"price": "50.00 (before)", "solved_for": "Margin", "held": "Growth 5%", "result": "15.38%"},
          {"price": "60.00 (after)", "solved_for": "Revenue growth", "held": "Margin 15%", "result": "9.65% a year"},
          {"price": "60.00 (after)", "solved_for": "Margin", "held": "Growth 5%", "result": "18.23%"}
        ],
        "sensitivity": "At 60.00, solving for growth with the margin varied: 12% needs 15.15%; 15% needs 9.65%; 18% needs 5.29%.",
        "identifiability": "Partially identified. The price alone does not separate growth from margin.",
        "reading": "Before the announcement, the price already required about a 15.4% margin at 5% growth, so the improvement was largely anticipated. At 60.00 the price is above the base value (48.67) and close to the bull value (63.74).",
        "missing_inputs": [],
        "note": "Whether it is fully priced depends on the bull case's likelihood, which is a judgement this demo does not make."
      },
      "scenarios": {
        "horizon": "Five forecast years",
        "probabilities": "Not assigned in this illustration, so no expected value is implied.",
        "completeness": "Not assessed. Omitted states include an industrial recession and a loss of share to integrated drives.",
        "valuation_basis": "Values from the same synthetic model as the solve: discount rate 9%, terminal growth 2.5%.",
        "items": [
          {"name": "Bull", "assumptions": "Growth 8% a year; cash margin 17%.", "revenue": "+8% a year", "margin": "17%", "fcf": "Rising with margin", "capital": "None beyond capex", "value": "63.74 per share"},
          {"name": "Base", "assumptions": "Growth 5% a year; cash margin 15% (the program delivered).", "revenue": "+5% a year", "margin": "15%", "fcf": "Rising with margin", "capital": "None beyond capex", "value": "48.67 per share"},
          {"name": "Bear", "assumptions": "Growth 2% a year; cash margin 13%.", "revenue": "+2% a year", "margin": "13%", "fcf": "Flat", "capital": "None beyond capex", "value": "36.12 per share"}
        ]
      },
      "assessments": {
        "evidence_confidence": {"level": "High", "why": "Orders, margins and the balance sheet are sourced. The uplift is a stated program."},
        "payoff_asymmetry": {"level": "Low", "why": "At the synthetic 60.00, the base value is below the price and the bull value only slightly above it."},
        "action_urgency": {"level": "Low", "why": "No information gap closes soon. The program reports over two years."}
      },
      "classification": {"label": null, "plain": "Not classified", "why": "No approved class fits. A credible, validated company cannot be classed as validated asymmetry without a remaining expectations gap (ENGINE_SPEC §78, item 33)."},
      "negative_evidence": [
        {"text": "The +20% move on investor day raises the burden of proof.", "evidence_ids": ["E-A10"]},
        {"text": "Two peers of similar size supply the same market.", "evidence_ids": ["E-A2"]}
      ],
      "alternatives": ["Orders may reflect a pull-forward ahead of announced price increases."],
      "falsifiers": ["Orders turn negative while labor indicators stay tight.", "The cash margin stays near 12% through 2028."],
      "next_evidence": [
        {"question": "How much of the margin program is already contracted?", "why": "It decides whether the base case is conservative or optimistic.", "source": "Program disclosures; plant consolidation filings", "cost": "Low", "impact": "Medium"}
      ]
    },
    "brindle": {
      "name": "Brindle Automation Services",
      "fictional_id": "SYN-BAS",
      "inflection_id": "labor-automation",
      "as_of": "2027-05-31",
      "depth": "developed",
      "contrast": "More activity, little retained shareholder value",
      "one_line": "Systems integrator that designs and installs robot cells for mid-sized plants.",
      "connection": "Brindle installs the cells, so its revenue rose 30%. But its largest customers re-tender every quarter, technician wages rose 11%, its gross margin slipped, and growth was funded with new shares. Customers and workers capture the value; Brindle gets the activity.",
      "connection_evidence": ["E-A6", "E-A7"],
      "determinants": [
        {"name": "Bargaining power", "status": "CONTRADICTED", "text": "The two largest customers (31% of revenue) re-tender every quarter.", "evidence_ids": ["E-A7"]},
        {"name": "Competitive entry", "status": "SOURCED", "text": "More than 400 independent integrators.", "evidence_ids": ["E-A3"]},
        {"name": "Pricing and pass-through", "status": "CONTRADICTED", "text": "Gross margin 17.8% against 18.1% a year earlier, despite 30% growth.", "evidence_ids": ["E-A6"]},
        {"name": "Contractual protection", "status": "SOURCED", "text": "Fixed-price projects absorb wage inflation.", "evidence_ids": ["E-A7"]},
        {"name": "Required reinvestment", "status": "SOURCED", "text": "Working capital up 46, funded by an equity offering.", "evidence_ids": ["E-A6"]}
      ],
      "transmission": [
        {"stage": "Demand", "status": "SOURCED", "text": "More cells installed.", "evidence_ids": ["E-A6"]},
        {"stage": "Revenue", "status": "SOURCED", "text": "Up 30% year on year.", "evidence_ids": ["E-A6"]},
        {"stage": "Margins", "status": "CONTRADICTED", "text": "Gross margin slightly down; wages up 11%.", "evidence_ids": ["E-A6"]},
        {"stage": "Cash flow", "status": "SOURCED", "text": "Working capital absorbed 46.", "evidence_ids": ["E-A6"]},
        {"stage": "Per-share value", "status": "CONTRADICTED", "text": "Shares outstanding up 8% from the offering.", "evidence_ids": ["E-A6"]}
      ],
      "assumptions": [
        {"text": "Industry consolidation eventually restores pricing.", "status": "HYPOTHESIS", "falsifier": "Quarterly re-tenders continue and the integrator count keeps rising."}
      ],
      "survival": {
        "status": "WATCH",
        "summary": "Not distressed, but growth consumes cash and has needed new equity.",
        "dimensions": [
          {"name": "Near-term financing need", "status": "WATCH", "text": "Working-capital growth funded with equity.", "evidence_ids": ["E-A6"]},
          {"name": "Dilution overhang", "status": "WATCH", "text": "Shares up 8% in one offering.", "evidence_ids": ["E-A6"]}
        ]
      },
      "validation": {
        "summary": "Many customers buy, which proves the activity is real. It says nothing about who keeps the value.",
        "validators": [
          {"name": "Two largest customers", "relationship": "Quarterly re-tendered installation capacity", "strength": "Short-term purchase", "exposure": "Small per quarter", "independence": "Two groups", "status": "SOURCED", "evidence_ids": ["E-A7"], "note": "The relationship validates reality but carries poor economics."}
        ]
      },
      "expectations": {
        "comparison": "UNAVAILABLE",
        "illustrative_price": "11.00 (synthetic)",
        "explanation": "The comparison is not supported, for these reasons:",
        "missing_inputs": [
          "Future dilution is not modelled; today's share count understates what a growth-by-equity business must deliver per share.",
          "The accounting basis of projected cash flows is not declared.",
          "The price is synthetic, not an observed market price."
        ],
        "note": "Refused rather than restricted to a growth-only comparison."
      },
      "scenarios": {
        "horizon": "Three years",
        "probabilities": "Not assigned in this illustration, so no expected value is implied.",
        "completeness": "Not assessed.",
        "valuation_basis": "Authored ranges, not computed by the engine.",
        "items": [
          {"name": "Bull", "assumptions": "Consolidation restores pricing; working capital normalizes.", "revenue": "+15% a year", "margin": "Gross margin 21%", "fcf": "Positive from 2028", "capital": "No further equity", "value": "14 to 18 per share"},
          {"name": "Base", "assumptions": "Activity grows; margins stay flat; one more equity raise.", "revenue": "+12% a year", "margin": "Gross margin 17 to 18%", "fcf": "Around zero", "capital": "One more offering", "value": "8 to 12 per share"},
          {"name": "Bear", "assumptions": "The cycle turns; fixed-price projects lose money.", "revenue": "-10% a year", "margin": "Gross margin 13%", "fcf": "Negative", "capital": "Distressed equity raise", "value": "4 to 7 per share"}
        ]
      },
      "assessments": {
        "evidence_confidence": {"level": "High", "why": "Revenue, margins, wages, contract terms and dilution are all sourced."},
        "payoff_asymmetry": {"level": "Symmetric or unfavorable", "why": "The authored ranges straddle the synthetic price, with dilution on the downside."},
        "action_urgency": {"level": "Low", "why": "Nothing in the fixture is time-bound."}
      },
      "classification": {"label": null, "plain": "Not classified", "why": "The change is real, but the value accrues to customers and workers. No approved class describes that, and none is forced."},
      "negative_evidence": [
        {"text": "Gross margin slipped while revenue grew 30%.", "evidence_ids": ["E-A6"]},
        {"text": "The largest customers re-tender every quarter.", "evidence_ids": ["E-A7"]}
      ],
      "alternatives": ["Margins may be depressed temporarily by onboarding new technicians and could recover."],
      "falsifiers": ["Gross margin above 20% for two consecutive quarters without new equity."],
      "next_evidence": [
        {"question": "Is the margin pressure from wages or from pricing?", "why": "Wage pressure may ease; pricing pressure from re-tenders would not.", "source": "Segment disclosures; customer contracts", "cost": "Low", "impact": "Medium"}
      ]
    },
    "arvenna": {
      "name": "Arvenna Robotics",
      "fictional_id": "SYN-ARV",
      "inflection_id": "labor-automation",
      "as_of": "2027-05-31",
      "depth": "developed",
      "contrast": "A large-upside narrative constrained by survival and financing",
      "one_line": "Pre-revenue developer of general-purpose humanoid robots for factories.",
      "connection": "Arvenna says humanoids could close the labor gap. The only external support is a pilot with an unnamed \"global automaker\", announced by Arvenna with no scope or payment disclosed. Meanwhile it has no revenue, burns 38 a quarter against cash of 112, and has disclosed going-concern doubt.",
      "connection_evidence": ["E-A8", "E-A9"],
      "determinants": [
        {"name": "Substitution", "status": "HYPOTHESIS", "text": "Must displace conventional robot cells, which are already being ordered at scale.", "evidence_ids": ["E-A2"]},
        {"name": "Competitive entry", "status": "UNKNOWN", "text": "No competitor information in the packet."},
        {"name": "Required reinvestment", "status": "SOURCED", "text": "Needs funding to reach production; convertible notes of 150 mature March 2028.", "evidence_ids": ["E-A8"]}
      ],
      "transmission": [
        {"stage": "Demand", "status": "HYPOTHESIS", "text": "A single unpaid pilot, as reported by management.", "evidence_ids": ["E-A9"]},
        {"stage": "Revenue", "status": "UNKNOWN", "text": "No revenue."},
        {"stage": "Margins", "status": "UNKNOWN", "text": "Not applicable before revenue."},
        {"stage": "Cash flow", "status": "SOURCED", "text": "Operating outflow 38 a quarter; cash 112.", "evidence_ids": ["E-A8"]},
        {"stage": "Per-share value", "status": "SOURCED", "text": "Refinancing the notes would likely dilute heavily.", "evidence_ids": ["E-A8"]}
      ],
      "assumptions": [
        {"text": "The pilot converts into a paid fleet order.", "status": "HYPOTHESIS", "falsifier": "No paid order disclosed by the end of the pilot."},
        {"text": "Financing is secured before the notes mature.", "status": "UNKNOWN", "falsifier": "Default, or a restructuring of the 2028 notes."}
      ],
      "survival": {
        "status": "FAIL",
        "summary": "Cash covers about three quarters of burn, management has disclosed going-concern doubt, and the notes mature before any revenue is plausible. Upside never overrides a failed survival gate.",
        "dimensions": [
          {"name": "Cash runway", "status": "FAIL", "text": "About three quarters at the current burn.", "evidence_ids": ["E-A8"]},
          {"name": "Going-concern flags", "status": "FAIL", "text": "Substantial doubt disclosed.", "evidence_ids": ["E-A8"]},
          {"name": "Debt maturities", "status": "FAIL", "text": "Convertible notes of 150 due March 2028.", "evidence_ids": ["E-A8"]},
          {"name": "Ability to reach the next catalyst", "status": "UNKNOWN", "text": "Pilot duration undisclosed."}
        ]
      },
      "validation": {
        "summary": "Nothing here is independent validation. An unnamed famous-sounding partner and an exited early investor do not count.",
        "validators": [
          {"name": "\"A global automaker\"", "relationship": "Pilot at one plant, announced by Arvenna", "strength": "Management claim", "exposure": "None disclosed", "independence": "Unverified", "status": "HYPOTHESIS", "evidence_ids": ["E-A9"], "note": "Identity, scope and payment are undisclosed. No prestige is inferred."},
          {"name": "Seed investor", "relationship": "Led the seed round; has sold most of its stake", "strength": "Historical backing, exited", "exposure": "Small and shrinking", "independence": "One group", "status": "SOURCED", "evidence_ids": ["E-A8"], "note": "Weaker than meaningful current exposure."}
        ]
      },
      "expectations": {
        "comparison": "MODEL_INAPPLICABLE",
        "illustrative_price": "6.00 (synthetic)",
        "explanation": "A reverse valuation is inapplicable:",
        "missing_inputs": ["No revenue or margin history to solve against.", "The outcome is binary on financing and the pilot.", "The price is synthetic, not an observed market price."],
        "note": null
      },
      "scenarios": {
        "horizon": "Four years",
        "probabilities": "Not assigned in this illustration, so no expected value is implied.",
        "completeness": "Not assessed; the financing-failure state dominates the bear case.",
        "valuation_basis": "Authored ranges, not computed by the engine.",
        "items": [
          {"name": "Bull", "assumptions": "The pilot converts to a fleet order; financing secured on fair terms.", "revenue": "First revenue in 2029", "margin": "Negative until scale", "fcf": "Negative through 2030", "capital": "Large raises, though at higher prices", "value": "30 to 60 per share"},
          {"name": "Base", "assumptions": "The pilot extends; financing at distressed terms.", "revenue": "None before 2030", "margin": "Not applicable", "fcf": "Negative", "capital": "Heavy dilution", "value": "1 to 4 per share"},
          {"name": "Bear", "assumptions": "The notes cannot be refinanced.", "revenue": "None", "margin": "Not applicable", "fcf": "Negative", "capital": "Restructuring", "value": "0 per share"}
        ]
      },
      "assessments": {
        "evidence_confidence": {"level": "Low", "why": "The thesis rests on a management statement; the distress is sourced."},
        "payoff_asymmetry": {"level": "Large right tail, in theory", "why": "If the thesis held, the upside would be large. That does not make it validated, and it is assessed separately from confidence."},
        "action_urgency": {"level": "Not applicable", "why": "The survival gate fails first."}
      },
      "classification": {"label": "BROKEN_OR_UNDERMINED", "plain": "Broken or undermined", "why": "Authored fixture content. Survival and financing problems overwhelm the apparent upside, and a failed survival gate cannot be overridden by upside."},
      "negative_evidence": [
        {"text": "Going-concern doubt disclosed.", "evidence_ids": ["E-A8"]},
        {"text": "No commercial humanoid deployments recorded in the industry statistics.", "evidence_ids": ["E-A2"]},
        {"text": "The seed investor has sold most of its stake.", "evidence_ids": ["E-A8"]}
      ],
      "alternatives": ["Labor-constrained plants are solving the problem with conventional robot cells, which are cheaper today."],
      "falsifiers": ["No paid order by the end of the pilot.", "Restructuring of the 2028 notes."],
      "next_evidence": [
        {"question": "Who is the automaker, and is the pilot paid?", "why": "A named, paying counterparty would be the first real validation.", "source": "Counterparty disclosures; Arvenna filings", "cost": "Low", "impact": "High"},
        {"question": "What financing is available before March 2028?", "why": "It decides survival.", "source": "Financing filings", "cost": "Low", "impact": "High"}
      ]
    },
    "sorrel": {
      "name": "Sorrel Components",
      "fictional_id": "SYN-SRL",
      "inflection_id": "qualification-rule",
      "as_of": "2027-04-15",
      "depth": "developed",
      "contrast": "A plausible bottleneck beneficiary whose chain breaks at survival and expectations",
      "one_line": "Component maker, and the only supplier certified to the new standard.",
      "connection": "Rule R makes certified components mandatory from September 2028, and Sorrel is the only certified supplier. That much is sourced. Whether it can raise prices depends on contract terms the packet does not disclose and on how soon Quillon certifies.",
      "connection_evidence": ["E-R1", "E-R2"],
      "determinants": [
        {"name": "Bottleneck control", "status": "SOURCED", "text": "Sole certified supplier at publication.", "evidence_ids": ["E-R2"]},
        {"name": "Competitive entry", "status": "SOURCED", "text": "Quillon has been in field test since December 2026; management expects certification about 12 months in.", "evidence_ids": ["E-R2", "E-R5"]},
        {"name": "Contractual protection", "status": "UNKNOWN", "text": "Sorrel's contract terms are not disclosed. Buyers renew annual contracts each October.", "evidence_ids": ["E-R6"]},
        {"name": "Bargaining power", "status": "HYPOTHESIS", "text": "Three concentrated equipment makers buy; the balance of power after the rule is unestablished."},
        {"name": "Substitution", "status": "HYPOTHESIS", "text": "Makers might redesign to move equipment out of class E."},
        {"name": "Required reinvestment", "status": "SOURCED", "text": "Plans to double capacity before the deadline; cost and funding not stated.", "evidence_ids": ["E-R3"]}
      ],
      "transmission": [
        {"stage": "Demand", "status": "SOURCED", "text": "Certified components mandatory from 1 September 2028.", "evidence_ids": ["E-R1"]},
        {"stage": "Revenue", "status": "HYPOTHESIS", "text": "Sorrel serves the whole certified market until Quillon certifies."},
        {"stage": "Margins", "status": "HYPOTHESIS", "text": "Possible repricing at the October contract round, reverting once a second source exists."},
        {"stage": "Cash flow", "status": "UNKNOWN", "text": "Capacity spending before the deadline; size unknown."},
        {"stage": "Per-share value", "status": "UNKNOWN", "text": "Funding of the capacity doubling unknown."}
      ],
      "assumptions": [
        {"text": "Sorrel can reprice at the next contract round.", "status": "UNKNOWN", "falsifier": "Equipment makers disclose fixed-price contracts through 2029."},
        {"text": "Quillon certifies no earlier than early 2028.", "status": "HYPOTHESIS", "falsifier": "Registry shows Quillon certified before March 2028."},
        {"text": "The capacity doubling is funded without heavy dilution.", "status": "UNKNOWN", "falsifier": "An equity issue to fund the expansion."}
      ],
      "survival": {
        "status": "UNKNOWN",
        "summary": "Cash, debt and the cost of the capacity doubling are not in the packet. Unknown stays unknown rather than being imputed optimistically.",
        "dimensions": [
          {"name": "Ability to fund required capex", "status": "UNKNOWN", "text": "Capacity doubling planned; cost and funding not stated.", "evidence_ids": ["E-R3"]},
          {"name": "Cash runway", "status": "UNKNOWN", "text": "Not in the packet."},
          {"name": "Debt maturities", "status": "UNKNOWN", "text": "Not in the packet."}
        ]
      },
      "validation": {
        "summary": "Certification by the regulator is credible third-party technical validation of the product. It does not show who keeps the value.",
        "validators": [
          {"name": "Certification registry", "relationship": "Certified to standard S after a field-test program", "strength": "Third-party technical validation", "exposure": "Reputational", "independence": "Regulator", "status": "SOURCED", "evidence_ids": ["E-R2"], "note": "Verifies the product is real and compliant."},
          {"name": "Sorrel release and the wire story", "relationship": "Announcement of sole certification", "strength": "Management statement", "exposure": "None", "independence": "One family (E-R3 and E-R4)", "status": "SOURCED", "evidence_ids": ["E-R3", "E-R4"], "note": "Two documents, one origin: they count once."}
        ]
      },
      "expectations": {
        "comparison": "UNAVAILABLE",
        "illustrative_price": "26.90 (synthetic; 20.10 the day before rule R)",
        "explanation": "The comparison is not supported, for these reasons:",
        "missing_inputs": [
          "The thesis is a temporary margin uplift; the flat-margin reverse model cannot express it.",
          "Financial statements, share count and the cost of the capacity doubling are not in the packet.",
          "The price is synthetic, not an observed market price."
        ],
        "note": "The 34% event-day move raises the burden of proof. It neither confirms nor rejects the thesis."
      },
      "scenarios": {
        "horizon": "To the end of 2029",
        "probabilities": "Not assigned in this illustration, so no expected value is implied.",
        "completeness": "Not assessed. Omitted states include a rule delay and a certification revocation.",
        "valuation_basis": "Authored ranges, not computed by the engine.",
        "items": [
          {"name": "Bull", "assumptions": "Quillon slips to 2029; Sorrel reprices in October 2027 and 2028.", "revenue": "+60 to +80% cumulative", "margin": "Elevated through 2029", "fcf": "Positive after capacity spending", "capital": "Funded from cash flow", "value": "34 to 42 per share"},
          {"name": "Base", "assumptions": "Quillon certifies in 2028; one repricing round only.", "revenue": "+35 to +50% cumulative", "margin": "Elevated one year, then reverting", "fcf": "Thin during capacity spending", "capital": "Debt-funded expansion", "value": "20 to 26 per share"},
          {"name": "Bear", "assumptions": "Makers locked fixed prices before the rule; expansion funded with equity.", "revenue": "+20 to +30% cumulative", "margin": "Flat", "fcf": "Negative in 2028", "capital": "Equity issue", "value": "12 to 17 per share"}
        ]
      },
      "assessments": {
        "evidence_confidence": {"level": "Medium", "why": "The rule and the certification are sourced. Pricing power and funding are not."},
        "payoff_asymmetry": {"level": "Indeterminate", "why": "The authored ranges straddle the post-move price, and the comparison is unavailable."},
        "action_urgency": {"level": "Medium", "why": "The October contract round is a dated test of the pricing hypothesis."}
      },
      "classification": {"label": null, "plain": "Classification withheld", "why": "Survival is unknown and the expectations comparison is unavailable. Classification needs each part assessed separately, and unknown is not imputed."},
      "negative_evidence": [
        {"text": "The share price rose 34% the day after the rule.", "evidence_ids": ["E-R8"]},
        {"text": "Quillon expects certification about a year after starting field tests.", "evidence_ids": ["E-R5"]}
      ],
      "alternatives": ["Equipment makers may redesign to avoid class E, shrinking the certified market."],
      "falsifiers": ["Equipment makers disclose fixed-price contracts running through 2029.", "Quillon is certified before March 2028."],
      "next_evidence": [
        {"question": "What are Sorrel's contract terms with the three equipment makers?", "why": "Without repricing rights, there is no transmission to margins.", "source": "Sorrel and equipment-maker filings", "cost": "Low", "impact": "High"},
        {"question": "What do the cash position and the capacity cost look like?", "why": "They decide the survival status.", "source": "Sorrel financial statements", "cost": "Low", "impact": "High"}
      ]
    },
    "quillon": {
      "name": "Quillon Devices",
      "fictional_id": "SYN-QLN",
      "inflection_id": "qualification-rule",
      "as_of": "2027-04-15",
      "depth": "thin",
      "contrast": "A second source whose arrival ends the bottleneck",
      "one_line": "Component maker in field testing for standard S.",
      "connection": "Quillon entered field testing in December 2026 and expects certification about a year later. If it certifies, Sorrel's single-supplier window closes. It may gain volume, but at prices set by two competing suppliers.",
      "connection_evidence": ["E-R2", "E-R5"],
      "determinants": [
        {"name": "Competitive entry", "status": "SOURCED", "text": "In field test; certification expected but not granted.", "evidence_ids": ["E-R2", "E-R5"]},
        {"name": "Pricing and pass-through", "status": "UNKNOWN", "text": "Not in the packet."}
      ],
      "transmission": [
        {"stage": "Demand", "status": "HYPOTHESIS", "text": "Gains access to the certified market after certification."},
        {"stage": "Revenue", "status": "UNKNOWN", "text": "Not in the packet."},
        {"stage": "Margins", "status": "UNKNOWN", "text": "Not in the packet."},
        {"stage": "Cash flow", "status": "UNKNOWN", "text": "Not in the packet."},
        {"stage": "Per-share value", "status": "UNKNOWN", "text": "Not in the packet."}
      ],
      "assumptions": [],
      "survival": {"status": "UNKNOWN", "summary": "No financial evidence in the packet.", "dimensions": []},
      "validation": {"summary": "Certification is pending, not granted.", "validators": []},
      "expectations": {"comparison": "NOT_ASSESSED", "illustrative_price": null, "explanation": "Not assessed. Missing inputs:", "missing_inputs": ["Financial statements", "A price", "An underwriting case"], "note": null},
      "scenarios": null,
      "assessments": {
        "evidence_confidence": {"level": "Low", "why": "Certification timing is management's expectation."},
        "payoff_asymmetry": {"level": "Not assessed", "why": "No scenarios exist."},
        "action_urgency": {"level": "Not assessed", "why": "Nothing to act on."}
      },
      "classification": {"label": null, "plain": "Not classified", "why": "Too little evidence to assess."},
      "negative_evidence": [],
      "alternatives": [],
      "falsifiers": [],
      "next_evidence": [
        {"question": "Is field testing on schedule?", "why": "Its timing bounds Sorrel's window.", "source": "Registry updates; Quillon filings", "cost": "Low", "impact": "High"}
      ]
    },
    "delmont": {
      "name": "Delmont Controls",
      "fictional_id": "SYN-DLM",
      "inflection_id": "qualification-rule",
      "as_of": "2027-04-15",
      "depth": "thin",
      "contrast": "A party that absorbs the cost of the change",
      "one_line": "Maker of legacy components that will not be certified.",
      "connection": "Delmont's legacy line will not be certified, so it recorded an impairment of 22. The line was 9% of revenue. It appears here because it loses from the change, not as a candidate.",
      "connection_evidence": ["E-R7"],
      "determinants": [
        {"name": "Substitution", "status": "SOURCED", "text": "Its product is displaced by certified components.", "evidence_ids": ["E-R7"]}
      ],
      "transmission": [
        {"stage": "Demand", "status": "SOURCED", "text": "Legacy demand ends at the compliance date.", "evidence_ids": ["E-R1", "E-R7"]},
        {"stage": "Revenue", "status": "SOURCED", "text": "9% of 2026 revenue at risk.", "evidence_ids": ["E-R7"]},
        {"stage": "Margins", "status": "UNKNOWN", "text": "Not in the packet."},
        {"stage": "Cash flow", "status": "UNKNOWN", "text": "Not in the packet."},
        {"stage": "Per-share value", "status": "UNKNOWN", "text": "Not in the packet."}
      ],
      "assumptions": [],
      "survival": {"status": "UNKNOWN", "summary": "Only the impairment is in the packet.", "dimensions": []},
      "validation": {"summary": "Not relevant to a party that loses from the change.", "validators": []},
      "expectations": {"comparison": "NOT_ASSESSED", "illustrative_price": null, "explanation": "Not assessed. Missing inputs:", "missing_inputs": ["Financial statements", "A price", "An underwriting case"], "note": null},
      "scenarios": null,
      "assessments": {
        "evidence_confidence": {"level": "Medium", "why": "The impairment is sourced."},
        "payoff_asymmetry": {"level": "Not assessed", "why": "No scenarios exist."},
        "action_urgency": {"level": "Not assessed", "why": "Nothing to act on."}
      },
      "classification": {"label": null, "plain": "Not classified", "why": "A party that absorbs cost, not a candidate."},
      "negative_evidence": [],
      "alternatives": [],
      "falsifiers": [],
      "next_evidence": []
    }
  }
};
