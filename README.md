# ExecutiveLens

**Gaoyang Zhu · 26210660100**

AI Coding in Finance · Fall 2026 · Individual final project  
GitHub · [Ethan-gaoyang/ExecutiveLens](https://github.com/Ethan-gaoyang/ExecutiveLens)

**How does leadership create value over time, and which vulnerabilities could impair the investment thesis in the next quarter?**

**Start here.** Extract the ZIP and open [START HERE.html](START%20HERE.html) or [evidence/Walkthrough.html](evidence/Walkthrough.html) in a browser. Select one of ten historical cases or type Apple or TSLA. Open the Research Brief, change the shock and preparedness controls, and replay the eight research roles. Try both decision branches in Operations. No account or installation is needed for these activities.

[Reviewer guide](docs/reviewer-guide.md) · [Team and workflow diagrams](docs/design.html#s02) · [Financial methodology](docs/ExecutiveLens-spec.md) · [Operating model](docs/operating-model.md) · [Verification evidence](evidence/README.md)

## Why I built ExecutiveLens

When I build a valuation, I can make my assumptions about growth, margins and the industry cycle explicit. One of my most consequential assumptions often remains buried in the model. **Can this management team deliver the plan, and what happens if a key leader suddenly becomes unavailable?**

That gap matters to a fundamental long/short fund. A portfolio manager may have months to refine an earnings forecast and only hours to reassess a position after a leadership change. A founder’s influence over product direction, customer relationships and capital allocation can create value for years. Concentrating those decisions in one person can also leave the business exposed to a sudden disruption.

NVIDIA was a motivation for this project. Its [November 2026 announcement about Jensen Huang and the interim CEO appointment](https://nvidianews.nvidia.com/news/nvidia-announces-ceo-transition) illustrates the succession question. Which decisions depend on the founder? Who can take them over? Which milestones would give a PM confidence that execution is continuing? The announcement is context for the product. The NVIDIA brief is frozen at **February 26, 2025**, so the later announcement cannot influence that assessment.

My hypothesis is that some of this exposure can be measured before a headline appears. The desk separates three questions:

| Investment question | Evidence to monitor | How a PM can use it |
|---|---|---|
| How much trust should the model place in guidance? | Original guidance ranges, first reported results, repeated forecast errors and downside misses | Challenge an assumption before changing the revenue forecast |
| Where could a disruption have the greatest impact? | Decision concentration, board oversight, succession depth and operational redundancy | Identify the most exposed business assumptions and run a stress scenario |
| What has changed recently? | Executive departures, filing delays, conflicting disclosures and evidence of a weak response to an external shock | Reopen the case and specify what would confirm or reverse the concern |

A strong leader can score well on execution while the company remains exposed to their departure. The desk therefore shows **long-term leadership quality** and **near-term downside risk** separately. The scores are transparent teaching scenarios. They do not estimate the probability of a scandal, forecast a stock move or attribute a return to one executive.

## Product architecture

**A PM enters a company and asks which assumption in the investment thesis deserves another look.** ExecutiveLens follows a specific management commitment from its original disclosure to the next decision.

Start at **Company / Portfolio Input** in the lower left. Follow the evidence into two assessments, near-term leadership risk and long-term leadership quality. Independent review brings them together before the PM revisits the investment thesis.

[![ExecutiveLens product architecture showing eight leadership dimensions, independent review, the PM decision and the feedback loop for new evidence](docs/mermaid-diagram.png)](docs/mermaid-diagram.png)

[Open the full-resolution diagram (4,138 × 2,918)](docs/mermaid-diagram.png) · [View the simplified workflow](docs/product-architecture.svg)

1. **Define the promise.** The research director ties the question to the information available on the decision date. A quarterly revenue range, an annual production plan and a statement about long-term growth require different tests.
2. **Test delivery.** Guidance checks prior outcomes. Governance and Organization examine key people, oversight and operational capacity. External Risk asks what management could control when policy or demand changed. Together they distinguish durable leadership quality from a near-term vulnerability.
3. **Challenge the judgment.** Cross-evidence looks for contrary facts. Financial Impact translates supported changes into a forecast or a downside scenario. Independent Review checks sources, units and double counting. The controller can return a disputed claim for repair or hold it.
4. **Put the decision with the PM.** The brief identifies the exposed assumption, the proposed change and what would reverse it. The PM accepts or rejects a change. The desk places no trades.
5. **Reopen only what changed.** A linked disclosure sends affected assumptions back through review. Keep the original commitment and decision history so the PM can explain the difference between the prior and updated view.

**Try the loop.** Open [the prototype](evidence/Walkthrough.html), enter Tesla and select **Guidance**. Compare delivery growth with the annual outlook. Then open **Operations** for a separate simulated forecast. With a $9,700m starting point, approving a $150m reduction and adding $65m of new orders produces $9,615m. Rejecting the reduction produces $9,765m. The same disclosure leads to different forecasts because the PM made a different decision.

The offline prototype replays saved research for ten companies. The connected workflow can route new evidence for review. The quarterly dataset below is a dated research snapshot.

## How the agent team works

![The director routes a dated mandate to four specialists. Cross-evidence, impact and review feed controller checks, PM approval and renewed monitoring.](evidence/architecture.png)

Open [Agent workflow](evidence/Walkthrough.html#workflow) in the extracted folder. Select a company and choose any node to inspect its responsibility and saved evidence. Try **Inspect a disputed case** to see why the controller holds a case even when the reviewer accepts the arithmetic. The role diagram groups responsibilities. The persistent controller saves one role at a time.

| Loop | Trigger and next action | Boundary |
|---|---|---|
| Research and review | A dated claim goes to the director and specialists. Cross-evidence tests alternatives. Impact proposes a mechanism. The reviewer checks support. | During live analysis, the controller may repeat disputed and dependent checks for up to three rounds. Unresolved findings remain on hold. |
| PM decision and update | A proposal pauses the run for the PM. The next disclosure updates the approved case. | In Operations, approving a $150m reduction changes the next forecast from $9,765m to $9,615m. The same new orders add $65m in either branch. |
| Recovery | A worker stops. After the lease expires the controller rechecks the inputs and resumes the interrupted role. | [Recovery evidence](evidence/run.json) shows the first three completed outputs were preserved. |
| Method improvement | Compare four- and eight-quarter bias windows on development and final samples. | Both errors must improve before founder approval. The recorded candidate failed the test, so the original method stayed active. |

[Role-level inputs, tools and permissions](docs/operating-model.md) · [Decision boundaries](docs/design.html#permissions) · [Saved PM branches](evidence/pm-branches.json)

## Guidance coverage

Choose a ticker in the [interactive tracker](evidence/Walkthrough.html#guidance) and select any quarter from **2022 Q1 through 2026 Q4**. The [quarterly ledger](examples/quarters.json) contains 200 periods across ten companies. As of December 20, 2026, 191 have results. NVIDIA’s October close falls in calendar Q4. The other nine Q4 results are pending and excluded from comparisons.

| Company | Quarterly evidence | Interpretation |
|---|---|---|
| NVIDIA, AMD, Meta, Amazon | Revenue range and reported sales | Compare with the original bounds. AMD’s first 2022 outlook preceded the Xilinx closing, so business scope changed. |
| Intel, Super Micro Computer | Revenue or net sales | Distinguish approximate point estimates and minimums from two-sided ranges. |
| Microsoft | Revenue compared with segment guidance through June 2025, then company guidance | Earlier bounds add the segment lows and highs. These are derived estimates. |
| Apple | Gross profit divided by sales against the gross margin range | Differences use percentage points. The older revenue study is separate. |
| Tesla | Deliveries, year-to-date volume, growth and sales | Keep annual plans and multi-year goals on their stated horizons. Production and deliveries differ. |
| Alphabet | Quarterly and cumulative cash investment, plus sales | Track annual revisions separately from explicit quarterly spending guidance. |

Each detail panel links to the underlying disclosure or transcript and the relevant filing. The date beside an update can be its filing date. The [SEC Companyfacts data](https://www.sec.gov/edgar/sec-api-documentation) supply reported figures. When a filing gives cumulative amounts, the ledger subtracts the preceding cumulative period and links both filings. Reporting weeks ending just after a month boundary stay with the intended reporting quarter. Dollar amounts are in millions. A missing paired range means no comparable quarterly range was matched in this dataset.

**Historical studies remain frozen.** The [original calibration ledger](examples/guidance.json) and [additional cases](examples/track-records.json) retain 54 revenue pairs and eight other observations. Only the original NVIDIA and AMD samples enter the bias-window benchmark. Later results in the new tracker never flow back into a dated brief.

![Quarterly tracker showing twenty selectable periods and a source-linked detail panel](evidence/guidance-tracker.png)

## Portfolio monitoring

![ExecutiveLens portfolio desk](evidence/overview.png)

The leadership library and the fictional book have different constituents. A PM may hold several businesses exposed to the same export rule, with one of them sold short. A filing alone cannot tell the PM whether earlier guidance already included the rule, whether management can mitigate it, or whether the short would gain. ExecutiveLens connects the research questions to a dated evidence register and a user-defined stress scenario.

The PM gets a review queue, a morning brief, a weekly recap and conditional exposure limits. Analysts can check original releases, document counterevidence, record a decision and reopen a case. The direct output is a prioritized research decision. No orders, automated target positions, claims about private conduct or expected investment returns are produced.

**Teaching example.** The $1bn sample book has ten holdings and one watch name. Under one shared scenario the long positions contribute −120 and −32 bp. A 10% rally in a 3% short costs another 30 bp. The total is **−182 bp, or −$18.2m**, exceeding a 100 bp budget by 82 bp. Holding the other losses fixed leaves 38 bp for a 15% adverse move, or a 2.53% conditional absolute weight cap. The three price shocks are independent PM assumptions. The synthetic revenue revision does not imply them.

## Run

1. Unzip the full folder. For a no-install tour, open **evidence/Walkthrough.html** in a browser. It embeds the frontend and a fresh demonstration snapshot. The filters, source links, replay steps, runs and stress preview are interactive. Writes, source refreshes and model calls require the local app.
2. For the working application use macOS or Linux with Python 3.11–3.13 and a system time-zone database. Python 3.13 was tested. In a terminal, change into the unpacked ExecutiveLens folder and run the following.

~~~sh
sh start.command
~~~

The launcher creates .venv if needed and installs the pinned Python packages when missing. First installation needs network access to the Python package index. It starts a local server on [127.0.0.1 port 8715](http://127.0.0.1:8715). On macOS it requests a browser window. Keep the terminal open. Stop with Ctrl+C. If another app uses this port, run EL_PORT=8720 sh start.command instead and open the new port.

An equivalent manual setup follows. The bundled React build already runs without Node, npm, a model subscription or a market-data account.

~~~sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
~~~

[requirements.txt](requirements.txt) pins FastAPI and Uvicorn for loopback serving, openpyxl for Excel, Requests for SEC and issuer data, and Beautiful Soup for release extraction. SQLite and zoneinfo come from Python. The optional developer build uses Node, React, React DOM and esbuild as locked in [frontend/package-lock.json](frontend/package-lock.json).

~~~sh
cd frontend
npm ci
./node_modules/.bin/esbuild main.jsx --bundle --minify --legal-comments=eof --outfile=desk.js
~~~

## First run and product acceptance

| Where | Action | Expected result |
|---|---|---|
| Portfolio | Inspect the loss bridge and click NVDA | Signed losses, cap, watchlist, issuer timeline and current evidence gaps |
| Risk feed | Inspect the 45-day review queue and the SMCI date buttons | Issue, original source, next verification and the information available at each date. A cached index starts with zero live freshness. |
| Guidance | Switch between all ten tickers. Select a dot on the revenue chart or read an operating target. | Separate original and outcome sources, coverage period and metric |
| Agent workflow | Select a role and then inspect the disputed case | Role responsibility, finding, next test and unresolved checks |
| Stress test | Change an input, clear a shock or import the sample CSV | Preview before PM confirmation. Blank shocks suppress full-book clearance and conditional caps. Restore example before the simulation. |
| Operations | Click Eight-role replay | Real recorded responses to a fictional notice. Two unresolved checks hold the case. No live calls. |
| Operations | In the local app, start LAB-01, resume after three roles, adopt or reject the adjustment and approve. Then start LAB-02 | Eight roles finish. Approval preserves 9,550 or 9,700 USDm. A further 65 yields 9,615 or 9,765. The offline file replays both paths. |
| Operations | Click evaluate | The alternate calibration increases both errors, so the active method stays. |
| Ask Copilot | Ask “NVDA position risk”, “AMD guidance” or “Why was LAB-01 held?” | Keyword lookup against local data. New research is a separate action. |

Identical evidence, portfolio, mode, scope, engine version and method resolve to the same run. Repeated clicks do not replay an already completed step. For a fresh demonstration without erasing prior history, start a new terminal in the project root, set EL_HOME to a new private directory and use a free port. Use the same EL_HOME in each shell when comparing entry points.

~~~sh
export EL_HOME="$(mktemp -d)"
EL_PORT=8720 sh start.command
~~~

### Inputs, privacy and monitoring

- Use [examples/book.csv](examples/book.csv) or the first sheet of an XLSX. Required fields are ticker and weight in signed percentage points. Enter 8 for an 8% long, −3 for a 3% short. Optional fields are shock in percentage points, watch, thesis and cost. Set watch to 1 with zero weight. An explicit zero shock assumes no move. Blank means unknown. The web upload limit is 2 MB and 250 rows. NAV is in USD and the loss budget in basis points.
- The sandbox portfolio is fictional. Raw books, notes and review history persist in the local SQLite file under .runtime or EL_HOME. This is a single-user teaching app without identity authentication or database encryption. Use non-confidential examples. Do not expose it on a public network.
- Refresh SEC queries public submissions metadata for the current tickers. Opening the web app alone calls no model and starts with cached data. The **Add to watch & scan** action also contacts the SEC. Configure EL_SEC_AGENT with a descriptive contact user-agent for network use. EL_POLL=1 enables an initial scan and roughly hourly refreshes while the server is running. Requests can reveal the requested issuers. The app does not send portfolio weights to the SEC.
- Feed coverage uses absolute weights with a successful check within two hours and no later failure. The scanner requests up to ten matching forms per issuer, not a complete archive. A launch after a long outage may miss intervening filings. Non-sensitive notices are deduplicated by accession. Selected new filings route to offline checks. The analyst must open the underlying text to confirm substance.
- A local scheduler checks weekday brief eligibility after 08:00 and Fridays after 16:00 New York time. It checks every five minutes, deduplicates by UTC date or week and has no market-holiday calendar. Output stays in the local inbox. A closed or sleeping computer cannot keep this service running.
- Company research accepts short public-source notes and an original HTTPS URL. Analyst notes are unverified and restricted to local review. They are not scraped, fetched or automatically sent to a model. Commercial news, LinkedIn, Glassdoor, court feeds, real-time prices and analyst consensus are not connected.

### Three execution modes

| Mode | Inputs and authority |
|---|---|
| rules | Default. Offline deterministic calculations, role templates and review checks. Only confirmed teaching packets qualify for PM simulation sign-off. |
| recorded | Eight actual Codex responses stored in [evidence/codex](evidence/codex/README.md). The data packet is synthetic. The recording can be inspected without a login. |
| codex | Optional. Requires an installed, authenticated Codex CLI with support for the flags in [engine/agents.py](engine/agents.py). A request uses account quota. Set EL_CODEX=1 before launch to expose manual web controls. CLI research uses an explicit --codex flag. The trial script also calls the model. |

The live adapter passes one public filing packet, dated research case or simulation, the forecast when present and permitted prior findings. Individual positions and custom analyst notes are excluded from the request payload. Never include confidential material. Calls run in a temporary read-only work area. A missed deadline, quota error or invalid response can block a case. Restore service and use resume on the same ID. There is no assumption of automatic provider recovery. A worker lease lasts 180 seconds. A new run is required when pinned inputs change. Canceled and exhausted cases do not silently restart.

### Structured adjustment protocol and the PM gate

The impact role can emit a structured proposal — `{mechanism, amount, evidence_id, confidence}` — as part of its schema-validated output. The run then enters `proposed`. **The forecast is not repriced until a human decides**.

- **Adopt** adds the proposal as one extra bridge row, recomputes the forecast, keeps the pre-adoption value for comparison, and records `adopted_by`/`adopted_at` in the audit trail.
- **Reject** records the decision and proceeds with the packet-based numbers.
- Either way the decision is hashed into the run manifest; tampering with it breaks the approve-time verification (`Forecast mismatch` / `Changed research`).
- The proposal must cite `evidence_id` matching the packet id, amounts are bounded, and confidence is restricted to 0–1. Nothing the model says can move a number without a named human approving it.

**Company research** uses named historical packets and a commitment ledger. In the local app, Run assessment sends the issuer through the same eight-role controller as the CLI. Identical runs reopen their saved record. The offline file replays those outputs. The conditional sensitivity test is temporary and never overwrites an approved decision. Registry-only filings stay separate from the cases. No automatic full-text search is implied.

### New issuers and optional Codex plugin

Use [el-leadership](plugin/skills/el-leadership/SKILL.md) in a compatible host to collect evidence for a new issuer. The included Xiaomi packet illustrates a Hong Kong filing denominated in RMB. Imports use the same Python harness with strict date and unit checks, skip scoring when priors are missing and finish on an unverified hold. A host must supply the search tools. The desktop case picker is limited to the curated library.

[Plugin installation and eight skill instructions](plugin/README.md) use the same el.py and controller as the web application. Plugin installation is optional. These examples use the local book and no new model calls.

~~~sh
.venv/bin/python el.py assess AAPL
.venv/bin/python el.py assess 1810.HK --packet examples/xiaomi-host.json
.venv/bin/python el.py stress
.venv/bin/python el.py guidance AMD
.venv/bin/python el.py ask "NVDA position risk"
.venv/bin/python el.py brief
.venv/bin/python el.py review
~~~

The commands below reproduce the offline tests. The second creates an isolated loopback server and a disposable book. The third regenerates the dated walkthrough and run evidence, so use it in a working copy if preserving the original evidence files.

~~~sh
.venv/bin/python -m unittest discover -v
.venv/bin/python -m tests.http_check
.venv/bin/python -m tests.reproduce
~~~

## File guide and quality bar

| Path | Purpose |
|---|---|
| [docs/operating-model.md](docs/operating-model.md) and [docs/design.html](docs/design.html) | Implemented roles, workflow, permissions and annotated diagrams. [Product specification](docs/ExecutiveLens-spec.md) documents the scoring and limitations. |
| [engine/roles.json](engine/roles.json), [engine/agents.py](engine/agents.py), [engine/trial.py](engine/trial.py) | Role prompts, routing, schema, model adapter and opt-in eight-role experiment |
| [engine/harness.py](engine/harness.py) | SQLite transactions, leases, reviews, notifications, approval checks and method rollout |
| [frontend/tracker.jsx](frontend/tracker.jsx) and [frontend/workflow.jsx](frontend/workflow.jsx) | Company picker, period chart, alternate metrics and interactive research map |
| [engine/leadership.py](engine/leadership.py), [case inputs](examples/leadership.json) and [brief interface](frontend/leadership.jsx) | Dated company packets, revenue calibration, sensitivity and new-issuer validation |
| [engine/finance.py](engine/finance.py), [engine/signals.py](engine/signals.py) | Signed portfolio calculations, forecast evaluation, publication cutoffs and triage |
| [engine/feed.py](engine/feed.py), [engine/ir.py](engine/ir.py), [examples](examples/) | SEC updates, paired historical issuer releases and teaching inputs. Running the two source modules directly refreshes tracked fixtures. Use a separate copy. |
| [app.py](app.py), [frontend/main.jsx](frontend/main.jsx), [engine/desk.py](engine/desk.py), [el.py](el.py) | Local API, React desk, evidence lookup and CLI |
| [plugin](plugin/README.md), [.agents/plugins](.agents/plugins/marketplace.json) | Codex package and local marketplace |
| [tests](tests/), [evidence](evidence/README.md) | Fault tests, live scan, model trial, dated replay, recovery, version change and rollback records |

A useful review must trace back to a date and source, distinguish assumptions from facts, reconcile the signed book and stay on hold when required checks disagree. The prototype was tested against those properties. Historical revenue accuracy is a secondary check. Two issuers, eight final-slice observations and one selected governance replay cannot establish forward warning rates, alpha or the optimal position. Future evaluation would register the next alerts before outcomes and measure false positives, missed events, lead times and analyst review time against a filing-keyword baseline.

## Contributions
- Gaoyang Zhu: Responsible for idea construction, Agent function design, product architecture design and prototype UI design
- Codex & Claude Code: Responsible for writing Python and HTML code, grill and challenge me to refine my ideas, and generate pictures
