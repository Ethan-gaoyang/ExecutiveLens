# ExecutiveLens | Leadership intelligence for fundamental investors

**Product owner:** Gaoyang Zhu · 26210660100

**Decision:** Which leadership assumptions deserve further research before the investment team changes its exposure?

## Customer and product

A fundamental long/short fund may underwrite the same platform launch for several quarters. The analyst tracks the product, the PM sets exposure, and compliance developments can change the economics overnight. The team needs to know which previous assumption still holds, where management has discretion and which new facts justify reopening a thesis. A single headline or earnings beat leaves those questions open.

ExecutiveLens delivers a dated issuer brief with evidence, a counterargument, a change trigger and an owner decision. The desk also tracks disclosures, queues reviews and prices a separate synthetic portfolio shock. No role can place orders. The investor retains responsibility for position size, forecasts, shock selection, risk budget and acceptance.

## Two questions, two horizons

**Long-term quality.** Can management execute a strategy, allocate capital, maintain an effective organization and guide investors reliably? Look for decisions that precede outcomes. Separate market demand and product advantages from management choices. Record board oversight, succession, workforce continuity and business-relevant conduct with dated evidence. Employee accounts require independent corroboration and never determine a score by themselves.

**Near-term downside.** What vulnerability already exists, what could activate it, and how well can the organization recover? A persistent concentration of authority and a new departure have different meanings. Keep the initial observation, disagreement, next test and closing condition. A high sensitivity score prompts investigation. It cannot establish that a crisis will occur.

## How the teaching indicators work

Inputs in [leadership.json](../examples/leadership.json) are illustrative analyst priors. They do not constitute estimates of executive performance derived from filing text. The interface separates a public observation from an investment question. Cases have different cutoffs. Never rank them as current cross-sectional evidence.

The eight integers are execution, capital allocation, organization, structural vulnerability, emerging signals, internal resilience, external shock severity and preparedness. Each integer maps from 1–5 to 0–100 in increments of 25. Larger means more of that attribute. Internal resilience covers succession and control redundancy. Preparedness covers the specific external scenario.

- Organizational readiness averages organization and preparedness. Quality equally weights execution, capital allocation, readiness and, when at least four comparable periods exist and the last result is no more than 365 days old at the cutoff, guidance. Missing guidance is omitted from the denominator. Zero observations never imply zero credibility.
- For dated pairs let g be the original revenue midpoint, a the first comparable actual and b the original lower bound. Signed error = 100 × (a − g) / g. Accuracy reports the mean absolute error in percentage points. Reliability tracks the fraction with a ≥ b. Worst shortfall is the maximum of zero and b − a across periods.
- Teaching guidance points = 60 × max(0, 1 − mean absolute error / 10) + 40 × reliability. The 10% tolerance is a design choice. Signed bias remains visible because repeated upside could reflect conservative guidance or demand shocks.
- Base risk = 0.4 × vulnerability + 0.4 × signals + 0.2 × (100 − internal resilience). The shock multiplier = 1 + 0.5 × severity × (1 − preparedness), using fractions from zero to one. Risk is capped at 100. Neither the 0.5 coefficient nor the 45 and 70 review thresholds has been calibrated. Shock intensity alone never reduces quality.
- Example with base risk 50 and maximum shock severity: weak, midpoint and strong preparedness produce 75, 62.5 and 50 points. The control for preparedness changes the incremental shock once. The two headline indicators are never added.
- Revenue guidance and the signed portfolio stress remain separate. Computing a stock return from a sales adjustment would require an explicit valuation model.

## Public evidence

The tracker includes 54 group revenue observations across seven issuers. NVIDIA and AMD contribute 17 pairs each. The tracker uses the full history, while briefs exclude observations after the displayed date. Intel, Amazon and Meta each cover four quarters ending in Q1 2025. SMCI covers four fiscal 2024 quarters using original quarterly releases. Apple covers four quarters ending in calendar 2019. That historical sample is too old for the 2025 score. The method comparison retains the original two-issuer sample.

Microsoft provides three segment comparisons for one quarter. Tesla provides two directional targets for annual deliveries and storage. Alphabet provides three quarterly cash spending comparisons to a rough reference. These eight observations stay outside the consolidated error calculation. A spending threshold has no implied sign for investment returns. See [sources and units](../examples/track-records.json).

For a new issuer use the [research skill](../plugin/skills/el-leadership/SKILL.md). The host locates disclosures and distinguishes first publication from event date. Keep revisions separate and check reporting basis, currency, units, scope and quarter. An import without comparable revenue guidance leaves that section unscored. Unsupported analyst assumptions may be omitted entirely. Imported packets remain on hold for source verification.

## Acceptance and improvement

1. The user selects a covered name, inspects the dated question and opens the source ledger. Unknown identifiers return a gap and never switch to another case.
2. A full run must preserve the issuer, reference and all eight outputs. Model disagreements remain visible even when arithmetic passes. A crash must preserve prior completed work.
3. New orders change the approved simulation by exactly $65m in both PM branches. The signed book remains unchanged unless the PM changes the price shock.
4. Track gradeable quality through [regression checks](../evidence/tests.txt), [recovery](../evidence/run.json), [PM branches](../evidence/pm-branches.json) and [calibration checks](../evidence/README.md). Review consistency through shared identifiers across entry points. Track efficiency by calls, dispatch attempts, completed outputs reused and time spent.
5. Before operational use, freeze alerts prospectively and compare missed events, false positives, lead times and analyst review time against a filing-keyword baseline. Include matched controls and changes in management tenure. This prototype does not estimate causal excess returns or predictive accuracy for governance crises.
