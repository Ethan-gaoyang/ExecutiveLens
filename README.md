# ExecutiveLens

**朱高阳 · Gaoyang Zhu · 26210660100**  
AI Coding in Finance · Fall 2026 · Individual final project  
GitHub · [Ethan-gaoyang/ExecutiveLens](https://github.com/Ethan-gaoyang/ExecutiveLens)

Agents to measure how reliable the management is in delivering the company's expected future performance under changing internal and external conditions?

**Which management commitments deserve attention today, and how much portfolio risk depends on them?**

[Open the interactive offline sample](evidence/Walkthrough.html) · [Team and workflow diagrams](docs/design.html#s02) · [Implementation note](docs/operating-model.md) · [Verification record](evidence/README.md) · [中文演示稿](docs/demo-zh.md)

![ExecutiveLens portfolio desk](evidence/overview.png)

## Customer and product

ExecutiveLens serves a fundamental long/short equity fund. A PM may hold several businesses exposed to the same export rule, with one of them sold short. A filing alone cannot tell the PM whether earlier guidance already included the rule, whether management can mitigate it, or whether the short would gain. ExecutiveLens connects the research questions to a dated evidence register and a user-defined stress scenario.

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
| Guidance | Switch NVDA and AMD. Click a midpoint and an actual | Two issuer releases per pair. The table compares the published range, an initial historical adjustment and actual revenue. |
| Stress test | Change an input, clear a shock or import the sample CSV | Preview before PM confirmation. Blank shocks suppress full-book clearance and conditional caps. Restore example before the simulation. |
| Operations | Click Eight-role replay | Real recorded responses to a fictional notice. Two unresolved checks hold the case. No live calls. |
| Operations | Click LAB-01 pause after 3, then resume, then PM approve simulation. Click LAB-02 update | Three saved results become eight. The earlier $9,700m scenario is preserved. A linked five-role revision reaches $9,765m. |
| Operations | Click evaluate | The alternate calibration increases both errors, so the active method stays. |
| Ask Copilot | Ask “NVDA 仓位风险”, “AMD 营收指引” or “Why was LAB-01 held?” | Bilingual keyword lookup against local data. New research is a separate action. |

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
| rules | Default. Offline deterministic calculations, role templates and review checks. Only the teaching exercise has a PM simulation sign-off. |
| recorded | Eight actual Codex responses stored in [evidence/codex](evidence/codex/README.md). The data packet is synthetic. The recording can be inspected without a login. |
| codex | Optional. Requires an installed, authenticated Codex CLI with support for the flags in [engine/agents.py](engine/agents.py). A request uses account quota. Set EL_CODEX=1 before launch to expose manual web controls. CLI research uses an explicit --codex flag. The trial script also calls the model. |

The live adapter passes one public filing packet or a simulation, the forecast when present and permitted prior findings. Individual positions and custom analyst notes are excluded from the request payload. Never include confidential material. Calls run in a temporary read-only work area. A missed deadline, quota error or invalid response can block a case. Restore service and use resume on the same ID. There is no assumption of automatic provider recovery. A worker lease lasts 180 seconds. A new run is required when pinned inputs change. Canceled and exhausted cases do not silently restart.

### Structured adjustment protocol and the PM gate

The gap this closes: agent findings used to end at the UI layer while financial parameters came from hand-written packets. Now the impact role can emit a structured proposal — `{mechanism, amount, evidence_id, confidence}` — as part of its schema-validated output. The run then holds at a new `proposed` stage: **the forecast is not repriced until a human decides**.

- **Adopt** adds the proposal as one extra bridge row, recomputes the forecast, keeps the pre-adoption value for comparison, and records `adopted_by`/`adopted_at` in the audit trail.
- **Reject** records the decision and proceeds with the packet-based numbers.
- Either way the decision is hashed into the run manifest; tampering with it breaks the approve-time verification (`Forecast mismatch` / `Changed research`).
- The proposal must cite `evidence_id` matching the packet id, amounts are bounded, and confidence is clamped to 0–1. Nothing the model says can move a number without a named human approving it.

The Company page carries a one-click **Assess this company** panel (pick any issuer, choose rules/recorded/codex, run the full loop) and a **Commitment ledger** (管理层承诺台账): one row per dated guidance promise with the original source link, the reported actual, signed deviation and in-range/missed status — the credibility base every bias number and M1 forecast traces back to. Companies without a dated guidance record show 待人工录入 instead of a fabricated score.

### CLI and optional Codex plugin

[Plugin installation and seven skill instructions](plugin/README.md) use the same el.py and controller as the web application. Plugin installation is optional. These examples use the local book and no new model calls.

~~~sh
.venv/bin/python el.py stress
.venv/bin/python el.py guidance AMD
.venv/bin/python el.py ask "NVDA 仓位风险"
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
| [docs/operating-model.md](docs/operating-model.md) and [docs/design.html](docs/design.html) | Implemented roles, workflow, permissions and annotated diagrams. [Original scope](docs/ExecutiveLens-spec.md) preserves the initial design, including ambitions beyond the prototype. |
| [engine/roles.json](engine/roles.json), [engine/agents.py](engine/agents.py), [engine/trial.py](engine/trial.py) | Role prompts, routing, schema, model adapter and opt-in eight-role experiment |
| [engine/harness.py](engine/harness.py) | SQLite transactions, leases, reviews, notifications, approval checks and method rollout |
| [engine/finance.py](engine/finance.py), [engine/signals.py](engine/signals.py) | Signed portfolio calculations, forecast evaluation, publication cutoffs and triage |
| [engine/feed.py](engine/feed.py), [engine/ir.py](engine/ir.py), [examples](examples/) | SEC updates, paired historical issuer releases and teaching inputs. Running the two source modules directly refreshes tracked fixtures. Use a separate copy. |
| [app.py](app.py), [frontend/main.jsx](frontend/main.jsx), [engine/desk.py](engine/desk.py), [el.py](el.py) | Local API, React desk, evidence lookup and CLI |
| [plugin](plugin/README.md), [.agents/plugins](.agents/plugins/marketplace.json) | Codex package and local marketplace |
| [tests](tests/), [evidence](evidence/README.md) | Fault tests, live scan, model trial, dated replay, recovery, version change and rollback records |

A useful review must trace back to a date and source, distinguish assumptions from facts, reconcile the signed book and stay on hold when required checks disagree. The prototype was tested against those properties. Historical revenue accuracy is a secondary check. Two issuers, eight final-slice observations and one selected governance replay cannot establish forward warning rates, alpha or the optimal position. Future evaluation would register the next alerts before outcomes and measure false positives, missed events, lead times and analyst review time against a filing-keyword baseline.
