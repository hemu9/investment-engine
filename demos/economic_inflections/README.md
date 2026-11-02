# Economic Inflections: Illustrative Concept Demo

**Status: ILLUSTRATIVE CONCEPT DEMO. NOT ENGINE OUTPUT, AND IT AUTHORIZES NOTHING.**
- **Data:** every company is fictional. All evidence, prices, assumptions, scenarios and conclusions are synthetic and hand-authored.
- **What it shows:** what the economic-change-to-expectations chain is meant to make inspectable. That chain is **not implemented** in the engine (design review §0; `docs/IMPLEMENTATION_PLAN.md` §10.10).

It is a local, read-only page that asks one question:

> What is changing in the economy, which companies might capture the resulting value, and what would make those companies asymmetric investment opportunities?

## Launch

**No install, build, server or network is needed.** Either open the file directly:

```text
open demos/economic_inflections/index.html
```

or serve it locally:

```text
python3 -m http.server 8770 --bind 127.0.0.1 --directory demos/economic_inflections
```

then visit http://127.0.0.1:8770/.

**Deep links** work for presenting:
- `#/inflection/qualification-rule`;
- `#/company/tessaline`;
- `#/company/sorrel/expectations` (one section);
- `#/inflection/grid-equipment?evidence=E-G5` (opens one excerpt).

## Walkthrough (about five minutes)

1. **Overview.** Three synthetic inflections side by side, in fixture order. Each shows:
   - what changed and the prior baseline;
   - the mechanism and the illustrative horizon;
   - supporting evidence, which you can open;
   - the main uncertainty.

   Select **Open the value-capture map** under the regulatory inflection.
2. **From change to payoff.** The causal schematic runs change → mechanism → each company's position → financial consequences → expectations and payoff.
   - **Line style is evidence status:** solid is sourced, dashed is hypothesis, dotted is unknown, struck is contradicted, and dash-dot is a search that found nothing.
   - The schematic shows that Sorrel's chain is sourced at the start and breaks down later.
3. **Who gains, who keeps it, who pays.** Exposure, operational benefit, retained shareholder value and cost absorption are separate columns. Empty roles are hatched rather than filled in. Below the matrix:
   - **unsupported links,** such as rule → equipment makers' demand → Sorrel pricing power;
   - **declared searches** that found nothing;
   - **evidence counted once,** such as a release and its wire copy.
4. **Sorrel Components.** A plausible bottleneck beneficiary whose classification is withheld: survival is `UNKNOWN`, and the comparison is unavailable with its missing inputs listed. The 34% price move raises the burden of proof and does not establish the inflection.
5. **Labor and automation.** This inflection has **no supported asymmetric candidate**:
   - **Tessaline** is real, but its upside is already reflected in the illustrative price. A conditional solve is shown with its assumptions and identifiability.
   - **Brindle** has more activity, but customers and workers keep the value.
   - **Arvenna** has a large-upside narrative that fails the survival gate.
6. **Halvard Transformer Works.** The grid inflection's plausible beneficiary with incomplete validation. Two signed orders count; a hyperscaler hinted at by management does not. It is authored as `EMERGING_VALIDATION`.
7. **Any evidence chip.** Opens the synthetic excerpt with its source type, illustrative public date, directness and evidence family. Esc closes it and returns focus.

## What each company view shows

- why the company is connected;
- its value-capture position, using the dossier determinants;
- how demand could reach revenue, margins, cash flow and per-share value;
- what must hold, each item with a falsifier;
- survival and financing;
- independent validation with the underlying commitments;
- market expectations, and whether a comparison is actually supported;
- bull, base and bear cases with explicit assumptions and horizon;
- negative evidence, alternative explanations and falsification conditions;
- what a human would need next.

**Assessments kept apart.** Evidence confidence, payoff asymmetry and action urgency are three separate fields and are never combined.

## Fixture provenance

**Where the fixtures live.** All content is in `fixtures.js`, authored for this demo on 2026-11-02:
- 3 inflections;
- 8 fictional companies (identifiers `SYN-…`);
- 27 evidence excerpts.

**What the fixtures are not.** No real issuer, filing, price or data source is used, and no external citation is made. Publishers are marked fictional or synthetic. Any resemblance to a real company name is unintended.

**Each inflection's illustrative as-of date:**

| Inflection | As of |
|---|---|
| Grid equipment | 30 June 2027 |
| Labor and automation | 31 May 2027 |
| Qualification rule | 15 April 2027 |

Every cited excerpt is dated on or before that date (checked). No historical replay is offered, because no point-in-time replay semantics are specified for this demo.

**Origins in existing documents:**
- **The regulatory inflection** adapts the design review's synthetic Example A (§8.1).
- **The automation inflection** adapts Examples B and C (§8.2, §8.3).
- **Tessaline's conditional solve** reproduces Example C's numbers exactly. That example computed them with the engine's unmodified reverse-DCF model; they are not recomputed here.
- **Every other range** (scenario values, prices) is authored, not computed.

**Vocabulary reused, as fixture labels only:**
- **Status labels** come from the Option A dossier practice (design review §17): sourced, hypothesis, unknown, contradicted, and searched-none-found.
- **The seven retained-value determinants** also come from the dossier.
- **Classification terms** come from ENGINE_SPEC §35.3, and appear only where an authored example fits their approved meaning. `VALIDATED_ASYMMETRY` is never awarded (checked).

## Governance boundaries

Authorized by the owner's request of 2026-11-02 as an isolated demo presentation with explicitly authored synthetic examples. **It does not authorize, and does not contain:**
- production discovery, beneficiary inference or automatic company nomination;
- live ingestion, model calls, ranking or scoring;
- persisted engine schemas or canonical-store writes;
- any influence-state promotion.

Nothing under `src/`, `docs/ENGINE_SPEC.md` or any gate changed.

**One boundary to keep in mind.** The role columns in the value-capture map are close to the design review's **Proposal A** vocabulary (exposed, beneficiary, loser, offset, unknown), which is **not approved methodology**. Options B and C remain deferred (design review §17). Here they are presentation labels on authored fixtures only. Their use in this demo does not approve them.

**Expectations follow OD-3 and ENGINE_SPEC §25.1:**
- synthetic prices are never presented as observed market prices;
- unsupported comparisons are shown as unavailable, with their missing inputs;
- no growth-only workaround is used;
- the one illustrative solve is labelled as conditional on its own synthetic model.

**No real comparison passes in the engine today.**

**Scenarios** carry no probabilities, so no expected value is implied, and their completeness is marked not assessed (§81.9).

**Order.** Inflections and companies appear in fixed fixture order, which implies no priority.

## Limitations

- **Content.** Everything is hand-authored. The demo shows how the chain could be presented; it does not show the engine can produce it.
- **Unevenly developed companies.**
  - Corvane, Quillon and Delmont are thin: empty sections stay empty.
  - Values in scenario tables are illustrative ranges, not valuations.
- **No editing, saving, exporting, historical replay or comparison across inflections.**
- **Browser coverage.** Checked in headless Chrome only; other browsers are not tested. Fonts are local system fonts (Iowan Old Style and Avenir Next on macOS), with generic fallbacks elsewhere.
- **Evidence independence** is shown through fixture-declared families. No lineage computation runs.

## Checks

Run from the repository root:

```text
python3 -I demos/economic_inflections/checks/check_fixtures.py
node --experimental-websocket demos/economic_inflections/checks/browser_check.mjs [screenshot-dir]
```

**`check_fixtures.py`** (66 checks, 7 negative controls) covers:
- evidence references and their dates against each as-of date;
- status vocabulary;
- no `VALIDATED_ASYMMETRY`, and no score, rank or priority field;
- unavailable comparisons listing their missing inputs;
- synthetic price labels, and unassigned scenario probabilities;
- confidence, asymmetry and urgency kept separate;
- every company reachable;
- unidentified parties and unsupported links present;
- the three contrasting examples;
- no price move as inflection evidence;
- no remote URL, storage or network API.

Each negative control breaks one rule in a copy and must be caught.

**`browser_check.mjs`** (60 checks) drives a local headless Chrome over the DevTools protocol, with no dependencies (set `CHROME` to point at another binary). It covers:
- the populated opening view and every inflection and company view;
- every excerpt reachable;
- evidence opening, including family notes and focus return;
- a keyboard-only journey;
- deep links and unknown routes;
- no horizontal overflow at 1440, 1180, 900 and 390 px;
- no script errors;
- no network request.

Recorded outputs are in `checks/output_*.txt`.
