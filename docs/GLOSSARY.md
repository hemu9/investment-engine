# Glossary

Plain-English explanations of the finance terms and project terms used in this repository. No background is assumed. Where a word has an everyday meaning and a narrower meaning in this project, both are given.

These definitions explain words. They do not change any rule: where a definition here and [`ENGINE_SPEC.md`](ENGINE_SPEC.md) differ, the specification is authoritative. New here? Start with the [beginner's guide](GUIDE.md).

**Jump to:** [Finance basics](#finance-basics) · [Valuation and prices](#valuation-and-prices) · [Research ideas](#research-ideas) · [How this project stores information](#how-this-project-stores-information) · [Labels the engine prints](#labels-the-engine-prints) · [How this project is governed](#how-this-project-is-governed)

---

## Finance basics

### Share, stock, ticker

A **share** (or **stock**) is a small piece of ownership in a company. Shares of *public* companies are bought and sold on a stock exchange. A **ticker** is the short code a share trades under, such as `ACME`. In this project's examples, every ticker ending in `-SYNTH` is made up.

### Revenue

The money a company takes in from selling its products or services, before any costs are subtracted. Also called **sales**. Most examples in this repository use revenue because it is the simplest number a company reports.

### Profit, earnings, margin

**Profit** or **earnings** is what is left after costs. A **margin** is profit as a share of revenue: a 20% margin means 20 cents of profit on every dollar of sales.

### Free cash flow, cash burn

**Free cash flow** is the cash a business actually generates after paying its running costs and the investment it needs to keep going. It is harder to flatter than reported profit. A company whose free cash flow is negative is **burning cash**, and its **cash runway** is how long its cash would last at that rate.

### Quarter, fiscal year

Public companies report every three months (a **quarter**, written Q1 to Q4) and once a year. A **fiscal year** is the company's own reporting year, which may not match the calendar year. Some companies use 52- or 53-week years, which is why the engine has rules for recognising annual periods.

### SEC, EDGAR

The **SEC** (U.S. Securities and Exchange Commission) is the U.S. government regulator for public companies. Companies must file reports with it, and it publishes them for free on its **EDGAR** website. These filings are the most trusted source the engine uses.

### 10-K, 10-Q, 8-K, 20-F

The names of SEC filings. A **10-K** is the annual report, a **10-Q** the quarterly report, and an **8-K** a report of a significant event, such as an acquisition or a change of chief executive. A **20-F** is the annual report of a company based outside the U.S.

### Earnings release

A company's press release announcing its quarterly results. It usually comes out before, or on the same day as, the formal 10-Q or 10-K.

### XBRL

The machine-readable format the numbers in SEC filings are published in. The engine can fetch these numbers from the SEC (see the README's [Live data](../README.md#live-data)).

### Restatement

When a company corrects numbers it already published. Restatements are why the engine never overwrites a record: the old number and the corrected number are both kept, each with the date it became public.

### Guidance

A company's own forecast of its future results, such as "we expect revenue of $400–420 million next year". It is a claim by the company, not a fact about the future.

### Backlog, bookings, funded backlog

**Bookings** are new orders signed in a period. **Backlog** is work customers have ordered that the company has not yet delivered. **Funded backlog** is the part of the backlog that customers have already committed the money for. Growing backlog can be an early sign of growing revenue.

### Share count, dilution

The **share count** is how many shares exist. **Dilution** happens when a company issues new shares: each existing share then owns a smaller slice of the company.

### Net debt

What a company owes (its debt) minus the cash it holds. It matters when valuing a company, because a buyer of the whole company would take on that debt.

### Going concern

An auditor's warning that a company may not survive the next year without new money. It is one of the inputs to the [survival / reality gate](#survival--reality-gate).

### Insider, strategic investor

An **insider** is someone inside the company, such as an executive or a director. A **strategic investor** is a company that invests in another for business reasons, for example a large customer or partner taking a stake.

### Skin in the game

An informal phrase for having your own money or reputation at risk on an outcome, so that you lose if you are wrong. The specification's formal wording is "a meaningful economic stake of their own in the outcome" ([`ENGINE_SPEC.md` §0](ENGINE_SPEC.md#0-mission)). In this project it chiefly refers to insiders or strategic investors who have committed money or obligations of their own, in a meaningful amount, because that tells you more than a famous name on a shareholder list. See [external validation](#external-validation).

### Passive ownership, institutional ownership

**Institutional ownership** means shares held by large organisations such as pension funds or fund managers. **Passive ownership** means shares held by index funds, which buy every company in an index automatically, without researching any of them. Neither, on its own, says that anyone looked closely at the company.

### Portfolio, position, trim

A **portfolio** is the set of investments a person holds. A **position** is one holding. To **trim** is to sell part of a position.

### Benchmark

A standard to compare results against, typically a broad stock-market index. Beating the benchmark means doing better than simply owning the whole market.

---

## Valuation and prices

### Valuation

An estimate of what a company is worth. The share price is what the market is paying today; a valuation is an attempt to say what the company is worth, which may be different.

### Market value, market capitalisation

The share price multiplied by the number of shares: what the market says the whole company is worth today.

### DCF (discounted cash flow)

A standard way to value a company. You forecast the cash it will produce in each future year, then convert each future amount into what it is worth today. Money in the future is worth less than money now, and the **discount rate** sets how much less. Adding those amounts up gives the value.

### Reverse DCF

A DCF run backwards. Instead of forecasting the future to get a value, you start from today's share price and work out what future the price assumes, for example "the price only makes sense if revenue grows 25% a year for ten years". This is what the engine's `expectations/` package does. It solves for one unknown (revenue growth, cash-flow margin or long-run growth) while you fix the other two, which is why it reports how well-determined its answer is (see [`UNDERIDENTIFIED`](#underidentified)).

### Terminal growth

In a DCF, the growth rate assumed for every year after the detailed forecast ends.

### Expectations, priced in

The **market's expectations** are the future that today's share price assumes. Good news is **priced in** when the price already reflects it, so the news being true would not, by itself, make the shares worth more.

### Mispricing, expectations gap

A **mispricing** is when the price looks wrong compared with the evidence. The engine's `ExpectationsGap` record holds the difference between what the price seems to assume and what the evidence supports. It is a research finding, not a recommendation.

### Repricing, rerating

**Repricing** is the share price moving in response to news. A **rerating** is a lasting change in how the market values a company, such as being valued as a growth business rather than a declining one. The engine's repricing check measures how much the price has already moved before anyone spends time on research.

### Excess return

How much a share moved beyond what the overall market or its industry did over the same period. If the market rose 2% and the share rose 5%, the excess return is about 3%.

### Consensus

The average forecast of the professional analysts who follow a company.

### Adjusted price

A historical share price corrected for events, such as a stock split, that change the price without changing what the shares are worth. The engine refuses to calculate returns from prices whose adjustment it does not know.

---

## Research ideas

### Thesis

A written explanation of why an investment might work: what you believe, why, and what would prove you wrong. In the engine, a thesis is a versioned record: changing your mind creates a new version and keeps the old one.

### Variant perception

Where your view differs from the market's, and why you think the market is wrong. Without one, there is no reason to think you know something the price does not.

### Underwriting

Working through a thesis carefully enough to commit to it, much as an insurer underwrites a risk before agreeing to cover it.

### Bull, base and bear scenarios

The good, middle and bad versions of how the future could go. The engine's `underwriting/` package records these and checks that they are complete.

### Payoff, asymmetry

The **payoff** is what you would gain or lose in each scenario. An idea is **asymmetric** when the possible gain is much larger than the possible loss.

### Validated asymmetry

An asymmetric idea that independent outside evidence actually supports. In this project it is one of five classifications ([below](#validated_asymmetry-emerging_validation-and-the-other-classes)), and it is never an instruction to buy. The rules behind it, in plain words:

- **A famous name is not evidence.** Big-name investors, index funds or large institutions owning shares do not, on their own, count as strong support.
- **Keep the evidence itself.** Store the actual contract or commitment, and whether it was in force at the time.
- **Don't count the same source twice.** Several supporters who are really one source, or one supporter in several roles, count once.
- **Survival comes first.** However large the possible gain, a company that may not survive cannot be classed as validated asymmetry.
- **Good evidence can already be in the price.** A well-supported company can still be a poor investment if the market already knows.
- **Early evidence is kept, not thrown away.** Ideas with promising but incomplete support (`EMERGING_VALIDATION`) stay on the research list.

### External validation

Evidence that an informed outside party has looked closely at a company and committed something real, such as a signed contract, a large order or an investment of their own money, and would lose if they were wrong. The specification ranks commitments from weak to strong: a pilot, then a deployment, then a signed contract, then a commitment that cannot be cancelled.

### Survival / reality gate

A check, made before any optimistic classification, of whether a company can last long enough for the idea to play out: its cash, debt, need for new money, accounting warnings and similar. Its answer is `PASS`, `WATCH`, `FAIL` or `UNKNOWN`. A large possible gain never overrides a `FAIL`, and an `UNKNOWN` is never treated as a pass.

### Catalyst, confirmability

A **catalyst** is an expected event that could show whether a thesis is right, such as a product approval or a contract decision. **Confirmability** is whether such evidence will arrive in a reasonable time at all.

### Reference class, base rate, outside view, inside view

The **inside view** is your reasoning about this particular case. The **outside view** asks how similar cases usually turn out. The group of similar cases is the **reference class**, and how often something happened in that group is the **base rate**. For example, "most small companies that announce a new product of this kind do not reach profitability within three years". The engine makes you choose the reference class *before* looking at the results, so that you cannot pick the group that tells you what you want to hear.

### Look-ahead bias

Using information in a historical test that was not available at the time. It makes a method look much better than it really is. Preventing it is the main reason the engine stores dates on everything.

### Survivorship bias

Studying only the companies that are still around today. The ones that failed have disappeared from the data, so the past looks rosier than it was.

### Backtest

Testing a method on past data to see how it would have done. A backtest is only honest if it avoids look-ahead and survivorship bias, and if the method was not tuned to fit the same data.

### Materiality, material

A change is **material** if it is big or important enough to matter to the investment case. The engine never decides this with a threshold of its own: whether a change is material can only come from a rule that the user supplies.

### Comparable baseline

A fair earlier figure to compare against. Comparing a company's revenue with the previous quarter only makes sense if both figures are measured the same way, which is what the engine checks before it computes a change.

### Counterfactual

What would have happened if you had chosen differently. The engine's counterfactual ledger records the alternatives to each real decision (for example, "hold" instead of "sell half"), so the decision can later be compared with them.

### Postmortem

A review, after the fact, of how a decision turned out and why. A good outcome does not prove a decision was good, and a bad outcome does not prove it was bad.

---

## How this project stores information

### Point in time

Describes data stored so that you can see exactly what was known at any past moment. Every record carries several dates: when the thing it describes happened, when it became public, and when this system recorded it.

### `RESEARCH_AS_OF`

The question "what was **publicly available** at time T?". Use it to study the past fairly. When the exact time something became public is uncertain, the engine assumes the latest plausible time, never a guessed exact time.

### `OPERATIONAL_REPLAY_AS_OF`

The question "what had **this system recorded** by time T?". Use it to replay what the engine itself knew and did in the past. It differs from `RESEARCH_AS_OF` when data was added late (a [backfill](#backfill)).

### Backfill

Adding old data later. A report that was public in August but only loaded into the system the following June is backfilled.

### Provenance, source chunk, content hash

**Provenance** is where a piece of information came from. In the engine, every fact points to its source document and can point to the exact passage (a **source chunk**). A **content hash** is a fingerprint of that text: if the text were changed, even by one character, the fingerprint would no longer match.

### Append-only, supersession

**Append-only** means records are only ever added, never edited or deleted. When a newer record replaces an older one as the current answer, the older one is **superseded**, but it is still kept.

### `FACT`, `DERIVED`, `INFERENCE`, `JUDGMENT`

The four kinds of record. A `FACT` is what a source says (not a claim that it is true). A `DERIVED` value is a plain calculation from facts. An `INFERENCE` is an interpretation written by an AI model. A `JUDGMENT` is a person's decision with their reason. They are never mixed, and an inference never becomes a fact.

### Universe, universe snapshot

The **universe** is the set of companies under consideration. A **universe snapshot** records which companies were in it on a given date, which helps avoid [survivorship bias](#survivorship-bias).

### Data health

Checks on whether incoming data looks complete and sensible. When the data a calculation needs fails them, the calculation reports `DATA_UNHEALTHY` instead of an answer.

### Evidence hierarchy

The order in which sources are preferred ([`ENGINE_SPEC.md` §9](ENGINE_SPEC.md#9-evidence-hierarchy)): regulatory filings first; then company earnings releases, government databases, and official contracts, registries and permits; then company call transcripts and reputable news reporting; then analyst research. Community and social-media sources are used only as leads.

### Change candidate, change family

A **change candidate** is a possible change the engine has noticed, such as "revenue rose 11%", waiting to be assessed. Its **change family** says what kind of change it is: demand, pricing, margin, financing, management and so on.

### Rejection memory

A record of ideas that were looked at and rejected, with the reason and what would reopen them, so that the same work is not repeated by accident. Only ideas actually assessed and rejected go here: "we don't know yet" is not a rejection.

### Thesis watch

The part of the engine that checks whether new information (a confirmed change, or an expected event that has now happened) is relevant to a thesis that is already open. It flags the thesis for review; it does not change the thesis.

### Attention queue, research queue, daily brief

Lists of items surfaced for a person to look at, and a daily summary of them. The rules for what appears in them and in what order are investment methodology, so they are subject to [change control](#method-change-rfc).

### Shadow mode, influence states

Output that runs in **shadow mode** (`SHADOW_ONLY`) is recorded and checked, but is not used to change anything. The other two influence states are `INFORMATIONAL_ONLY` (may be shown to a person as context) and `DECISION_SUPPORT_ELIGIBLE` (may feed approved decision-support tools). None of them allows trading. Today these states are a governance rule written in the documentation, not something the code enforces.

---

## Labels the engine prints

When the engine cannot give a real answer, it says why. These labels are deliberate answers, not errors.

### `COMPARABLE`, `NOT_COMPARABLE`

Whether the current and earlier figures are measured the same way, so that a change between them means something.

### `INSUFFICIENT_EVIDENCE`

There is not enough data to answer, so no answer is given.

### `CONFLICTING_EVIDENCE`

Sources disagree. The engine shows the disagreement instead of picking one.

### `DATA_UNHEALTHY`

The data failed its [health checks](#data-health).

### `UNKNOWN`

The answer is not known. It is never quietly replaced by a default or a guess.

### `NEEDS_RESEARCH`

A person should look. In the example, it appears because no materiality rule has been supplied, so the engine does not decide on its own whether a change matters.

### `MATERIAL`, `NOT_MATERIAL`

A materiality decision. These only ever come from a rule the user supplies.

### `PROMOTED`, `REJECTED`, `PENDING`

What happened to a change candidate. `PROMOTED` means it was assessed and passed on for research, and `REJECTED` that it was assessed and turned down. `PENDING` means it could not be assessed yet, for example because data was missing; it is not a rejection.

### `UNPRICED`, `PARTIAL`, `HEAVY`, `EXTREME`

How much of a piece of news the share price already seems to reflect, from not at all to a great deal. The engine never sets the boundaries between these itself: they come from a rule the user supplies.

### `UNDERIDENTIFIED`

The evidence cannot single out one answer. From the [reverse DCF](#reverse-dcf), it means a materially different set of assumptions explains the same share price just as well, so the answer does not really pin down what the market expects. In a postmortem, it means an outcome cannot be traced to the reasons given in the thesis.

### `NOT_EVALUABLE`

Something cannot be fairly judged yet, for example a decision's outcome or a discovery lead whose evidence has not arrived. It is recorded as such rather than forced into a good or bad verdict.

### `VALIDATED_ASYMMETRY`, `EMERGING_VALIDATION` and the other classes

The five classifications from [validated asymmetry](#validated-asymmetry):

| Class | In plain words |
|---|---|
| `VALIDATED_ASYMMETRY` | The company can survive, independent evidence supports the idea, the possible gain still outweighs the loss, and the price still seems to understate the evidence. |
| `EMERGING_VALIDATION` | Real support is appearing, but it is still early, small or from only one source. Kept on the research list. |
| `UNVALIDATED_OPTIONALITY` | The possible gain is large, but nothing independent supports it yet. |
| `LOTTERY_NARRATIVE` | The idea rests mostly on a story or a huge "what if", without evidence that the odds have improved. |
| `BROKEN_OR_UNDERMINED` | Problems with survival, accounting, management or the idea itself outweigh the apparent gain. |

None of these is an instruction to buy or sell.

---

## How this project is governed

### Specification

[`ENGINE_SPEC.md`](ENGINE_SPEC.md), the authoritative description of what the engine should do. It changes only when the owner decides it should.

### Methodology, methodology version

The **methodology** is the set of investment rules the engine follows: what counts as a material change, how evidence is weighed, how decisions are classified. Each set of rules has a **methodology version**, such as `methodology_v2.4`, so that every result can be traced to the rules in force when it was produced.

### Method Change RFC

A written proposal to change the methodology or one of the engine's structural rules, with the owner's decision recorded at the top. Files are named `METHOD_CHANGE_RFC_*.md`. Building something the specification merely describes still needs approval first.

### Preregistration

Writing down how a study will be run and judged *before* looking at the results, so the method cannot be adjusted afterwards to make the results look better.

### Corpus

A fixed collection of documents used for a study. Some corpora contain third-party text that cannot be published, which is why some tests are skipped on a fresh clone.

### Design, checkpoint, decision brief

Kinds of record in `docs/`. A **design** describes a component before it is built, a **checkpoint** records what a build phase delivered, and a **decision brief** sets out options for the owner to choose between. The [documentation index](README.md) lists them all.
