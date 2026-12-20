import {Overview, Research} from "./leadership.jsx";
import React, { useState as state, useEffect as effect } from "react";
import { createRoot } from "react-dom/client";
const sample = window.EL_SNAPSHOT,
  tabs = [
    "Portfolio",
    "Risk feed",
    "Guidance",
    "Company research",
    "Stress test",
    "Operations",
  ];
const num = (x, p = 2) =>
  x == null ? "—" : x.toLocaleString("en-US", { maximumFractionDigits: p });
const sign = (x) => (x == null ? "—" : (x > 0 ? "+" : "") + num(x)),
  tone = (x) => (x < 0 ? "down" : x > 0 ? "up" : "");
const link = (url, text) => (
  <a href={url} target="_blank" rel="noopener noreferrer">
    {text} ↗
  </a>
);
const clock = (x) =>
  x ? x.slice(0, 16).replace("T", " ") + " UTC" : "No live check";
const testRun = { key: "policy", full: true };
const roles = {
  director: "Research director",
  guidance: "Guidance",
  governance: "Governance",
  organization: "Org health",
  external: "External risk",
  cross: "Cross-evidence",
  impact: "Financial impact",
  reviewer: "Independent review",
};
function Table({ headers, children }) {
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            {headers.split("|").map((s, i) => (
              <th key={i}>{s}</th>
            ))}
          </tr>
        </thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  );
}
function Stamp({ children, hot }) {
  return <span className={"stamp " + (hot ? "hot" : "")}>{children}</span>;
}
function Options({ items, value, set }) {
  return (
    <select value={value} onChange={(e) => set(e.target.value)}>
      {items.map((t) => (
        <option key={t}>{t}</option>
      ))}
    </select>
  );
}
function Panel({ title, action, children, extra = "" }) {
  return (
    <section className={extra}>
      <header>
        <h2>{title}</h2>
        {action}
      </header>
      {children}
    </section>
  );
}
function Waterfall({ p }) {
  const rows = p.rows.filter((x) => x.bp).sort((a, b) => a.bp - b.bp);
  let sum = 0;
  const bars = rows.map((r) => {
    let from = sum;
    sum += r.bp;
    return { ...r, from, to: sum };
  });
  const lo = Math.min(-p.budget, 0, ...bars.map((r) => r.to)),
    hi = Math.max(0, ...bars.map((r) => r.to));
  const X = (v) => 116 + (430 * (v - lo)) / (hi - lo),
    H = 60 + 40 * bars.length;
  return (
    <svg
      className="graph"
      viewBox={"0 0 650 " + (H + 49)}
      role="img"
      aria-label="Cumulative contribution in basis points"
    >
      {[lo, (lo + hi) / 2, hi].map((v) => (
        <g key={v}>
          <path d={"M" + X(v) + " 24V" + (H + 20)} stroke="#d9e3df" />
          <text x={X(v)} y="16" textAnchor="middle">
            {num(v)} bp
          </text>
        </g>
      ))}
      {bars.map(({ from, to, ticker, bp }, i) => (
        <g key={ticker} transform={"translate(0," + (35 + 40 * i) + ")"}>
          <text y="16">{ticker}</text>
          <rect
            x={X(Math.min(from, to))}
            width={Math.max(1, Math.abs(X(from) - X(to)))}
            height="22"
            fill={bp < 0 ? "#bf5237" : "#007567"}
          />
          <path
            d={"M" + X(to) + " 22v18"}
            stroke="#64867e"
            strokeDasharray="3 3"
          />
          <text x="643" textAnchor="end" y="16">
            {sign(bp)}
          </text>
        </g>
      ))}
      <rect
        x={X(Math.min(0, p.bp))}
        y={H - 13}
        width={Math.abs(X(p.bp) - X(0))}
        height="25"
        fill="#133c3c"
      />
      <text y={H + 5}>TOTAL</text>
      <text x="643" y={H + 5} textAnchor="end">
        {sign(p.bp)}
      </text>
      <path
        d={"M" + X(-p.budget) + " 25V" + (H + 18)}
        stroke="#af7131"
        strokeWidth="2"
        strokeDasharray="4 3"
      />
      <text x={X(-p.budget)} y={H + 37} textAnchor="middle" fill="#885808">
        Budget
      </text>
    </svg>
  );
}
function Portfolio({ s, p, company, go, post, review }) {
  const rows = p.rows
      .filter((x) => !x.watch)
      .sort((a, b) => (a.bp ?? Infinity) - (b.bp ?? Infinity)),
    lead = rows.find((x) => x.bp < 0);
  return (
    <>
      <Overview s={s} company={company}/>
      <h2 className="sectionTitle">Portfolio stress · separate simulation</h2>
      <div className="metrics">
        {[
          ["Net assets", "$" + num(p.nav / 1e6) + "m"],
          ["Gross / net", num(p.gross) + "% / " + sign(p.net) + "%"],
          ["Scenario P&L", sign(p.bp) + " bp", tone(p.bp)],
          ["Loss budget", num(p.budget) + " bp"],
          ["Shock coverage", num(p.coverage) + "%"],
        ].map(([k, v, c]) => (
          <div key={k}>
            <small>{k}</small>
            <strong className={c}>{v}</strong>
          </div>
        ))}
      </div>
      <div className="grid">
        <Panel
          title="Where losses accumulate"
          action={
            <Stamp hot={p.breach}>
              {!p.complete
                ? "Partial only"
                : p.breach
                  ? num(-p.bp - p.budget) + " bp over budget"
                  : "Within budget"}
            </Stamp>
          }
        >
          <Waterfall p={p} />
          <div className="foot">
            One joint scenario · non-zero shocks · {p.dollar < 0 ? "−" : ""}
            {"$"}
            {num(Math.abs(p.dollar) / 1e6, 4)}m on covered positions
          </div>
        </Panel>
        <section className="focus">
          <small>PM REVIEW &nbsp; / &nbsp; 01</small>
          <h2>
            {!p.complete
              ? "Close the data gap"
              : lead
                ? "Revisit " + lead.ticker + " first"
                : "Check remaining exposure"}
          </h2>
          {lead && (
            <p>
              {lead.ticker} contributes <b>{sign(lead.bp)} bp</b>.{" "}
              {lead.cap != null
                ? lead.cap === 0
                  ? "Other losses exhaust the budget. Review the book together."
                  : "Keeping all other losses fixed, the budget allows up to " +
                    num(lead.cap) +
                    "% absolute weight under this shock."
                : "Any cap requires full coverage."}
            </p>
          )}
          <p>
            {p.complete
              ? "Test whether the short book adds to the same risk. A conditional limit is not a target position."
              : "Unassessed positions include " +
                rows
                  .filter((r) => r.bp == null)
                  .map((r) => r.ticker)
                  .join(", ") +
                "."}
          </p>
          <button onClick={() => go(4)}>Edit scenario →</button>
        </section>
      </div>
      <div className="grid">
        <Panel
          title={"Holdings · " + rows.length}
          action={
            <button className="text" onClick={() => go(4)}>
              Import or edit →
            </button>
          }
        >
          <Table headers="Issuer|Weight|Shock|P&L bp|Cap|Thesis">
            {rows.map((r) => (
              <tr key={r.ticker}>
                <td>
                  <button className="text" onClick={() => company(r.ticker)}>
                    {r.ticker}
                  </button>
                </td>
                <td>{sign(r.weight)}%</td>
                <td>{r.shock == null ? "—" : sign(r.shock) + "%"}</td>
                <td className={tone(r.bp)}>{sign(r.bp)}</td>
                <td>{r.cap == null ? "—" : num(r.cap) + "%"}</td>
                <td>{r.thesis}</td>
              </tr>
            ))}
          </Table>
          <p>
            Watchlist{" "}
            {p.rows
              .filter((r) => r.watch)
              .map((r) => (
                <button
                  key={r.ticker}
                  className="text"
                  onClick={() => company(r.ticker)}
                >
                  {r.ticker}
                </button>
              ))}
          </p>
        </Panel>
        <div>
          <Panel
            title="Disclosure watch"
            action={
              <button className="text" onClick={() => go(1)}>
                All filings →
              </button>
            }
          >
            <p>
              {num(s.coverage)}% of gross exposure checked successfully in the
              last two hours. {s.poll ? "Hourly scan on." : "Manual refresh."}
            </p>
            {s.feed.slice(0, 3).map((e) => (
              <div className="line" key={e.id}>
                <button className="text" onClick={() => company(e.ticker)}>
                  {e.ticker}
                </button>
                <span>{e.title}</span>
                <time>{e.published}</time>
              </div>
            ))}
          </Panel>
          <Panel title="Policy exercise" action={<Stamp>Simulated</Stamp>}>
            <p>
              Can alternate orders offset an export restriction? See why
              reviewers disagree on a $9.7bn revenue scenario.
            </p>
            <button
              onClick={() =>
                sample ? go(5) : review({ ...testRun, mode: "recorded" })
              }
            >
              View eight-role replay →
            </button>
          </Panel>
        </div>
      </div>
    </>
  );
}
function Entry({ e, review, s, company }) {
  return (
    <details>
      <summary>
        <b>{e.ticker}</b>　{e.title}　<time>{e.published}</time>　
        <Stamp hot={e.priority === "Review"}>{e.priority}</Stamp>
      </summary>
      <p>{e.text}</p>
      <h4>{e.question}</h4>
      <p>{e.trigger}</p>
      <div className="actions">
        {link(e.source, "Original source")}
        <button className="text" onClick={() => company(e.ticker)}>
          Company
        </button>
        {!sample && (
          <>
            <button onClick={() => review({ key: e.id, issuer:e.ticker })}>Route review</button>
            {s.codex && !e.sensitive && (
              <button onClick={() => review({ key: e.id, issuer:e.ticker, mode: "codex" })}>
                Use Codex quota
              </button>
            )}
          </>
        )}
      </div>
    </details>
  );
}
function Replay({ s }) {
  const [step, M] = state(0),
    frame = s.replay[step],
    e = frame.events.at(-1);
  return (
    <Panel
      title="What could we know then?"
      action={<Stamp>SMCI · Historical replay</Stamp>}
    >
      <div className="actions">
        {s.replay.map((f, i) => (
          <button
            className={step === i ? "" : "text"}
            key={i}
            onClick={() => M(i)}
          >
            {f.cutoff}
          </button>
        ))}
      </div>
      <div className="three">
        <div>
          <small>Public record</small>
          <h4>{e.title}</h4>
          <p>{e.text}</p>
          {link(e.source, e.locator)}
        </div>
        <div>
          <small>Next check · {e.priority}</small>
          <p>{e.check}</p>
        </div>
        <div>
          <small>What this tests</small>
          <p>
            {frame.days
              ? frame.days +
                " calendar days separated the delay notice and public resignation disclosure. One selected example cannot establish predictive accuracy."
              : "A controls warning triggers research. There is no verified loss estimate or conclusion about intent."}
          </p>
          <div className="foot">
            Curated sources · publication dates · no live prediction
          </div>
        </div>
      </div>
    </Panel>
  );
}
function ReviewQueue({ s, post, review }) {
  const [closed, setClosed] = state(false);
  const active = s.queue.filter((x) => !!x.decision === closed);
  return (
    <Panel
      title={"PM review queue · " + active.length}
      action={
        <button className="text" onClick={() => setClosed(!closed)}>
          {closed ? "Open items" : "Closed items"} →
        </button>
      }
    >
      <p>
        Last 45 days · ordered by issue type, absolute position and recency.
        Review flags request verification. They do not estimate event
        probabilities.
      </p>
      {active.length === 0 && <p>No items in this view.</p>}
      {active.slice(0, 8).map((x) => {
        const e = s.feed.find((f) => f.id === x.id),
          later = s.feed.find((f) => f.id === x.followup);
        return (
          <details key={x.id}>
            <summary>
              <b>{x.ticker}</b>　
              {x.weight === 0 ? "Watchlist" : sign(x.weight) + "%"}　
              <Stamp hot={e.priority === "Review"}>{x.channel}</Stamp>　
              {e.title}　<time>{e.published}</time>
            </summary>
            <p>
              {e.question} {e.trigger}
            </p>
            {later && (
              <p>
                {link(later.source, "A subsequent filing is available")} · Check
                whether it covers the same period and issue.
              </p>
            )}
            {x.decision && (
              <p>
                PM reviewed · {clock(x.decision.time)} · {x.decision.reason}
              </p>
            )}
            <div className="actions">
              {link(e.source, "Source")}
              {!sample && (
                <>
                  <button onClick={() => review({ key: e.id, issuer:e.ticker })}>
                    Route review
                  </button>
                  <button
                    className="text"
                    onClick={() => {
                      let reason = closed
                        ? null
                        : window.prompt(
                            "Why can this review close? The source and decision stay in the audit log.",
                          );
                      if (closed || reason !== null)
                        post("decide", { id: x.id, reason });
                    }}
                  >
                    {closed ? "Reopen" : "Close with reason"}
                  </button>
                </>
              )}
            </div>
          </details>
        );
      })}
      {active.length > 8 && (
        <p>Top eight shown. The register below contains all sources.</p>
      )}
    </Panel>
  );
}
function Feed(a) {
  const { s, post } = a,
    [filter, F] = state("All issuers"),
    [kind, K] = state("All signals");
  let entries = s.feed.filter(
    (e) =>
      (filter === "All issuers" || filter === e.ticker) &&
      (kind === "All signals" || kind === e.channel),
  );
  return (
    <>
      <ReviewQueue {...a} />
      <Replay s={s} />
      <div className="grid">
        <Panel title={"Source register · " + entries.length}>
          <div className="actions">
            <Options
              items={["All issuers", ...Object.keys(s.health)]}
              value={filter}
              set={F}
            />
            <Options
              items={["All signals", ...new Set(s.feed.map((e) => e.channel))]}
              value={kind}
              set={K}
            />
          </div>
          <p>
            SEC index items flag questions to investigate. Analyst notes stay
            unverified. Expand for source and next check.
          </p>
          {entries.map((e) => (
            <Entry {...a} key={e.id} e={e} />
          ))}
        </Panel>
        <div>
          <Panel title="SEC freshness">
            <p>
              Successful checks within 2h cover {num(s.coverage)}% of gross.
              Seed records do not count.
            </p>
            {Object.entries(s.health).map(([k, v]) => (
              <div className="line" key={k}>
                <b>{k}</b>
                <time>{clock(v?.last)}</time>
                {v?.error && <span className="down">{v.error}</span>}
              </div>
            ))}
          </Panel>
          <Panel title="Local inbox">
            {!sample && (
              <div className="actions">
                {["Morning", "Weekly"].map((x, i) => (
                  <button
                    key={x}
                    onClick={() => post("brief", { weekly: !!i })}
                  >
                    {x} brief
                  </button>
                ))}
              </div>
            )}
            {s.notes.map((n, i) => (
              <p key={i}>
                <time>{clock(n.time)}</time>
                <br />
                {n.body}
              </p>
            ))}
          </Panel>
        </div>
      </div>
    </>
  );
}
function Guidance({ s }) {
  const [t, T] = state("NVDA"),
    rows = s.guidance[t],
    h = s.metrics.holdout;
  return (
    <>
      <Panel
        title="Revenue promises vs. first results"
        action={<Options items={Object.keys(s.guidance)} set={T} value={t} />}
      >
        <p>
          {t} ·{" "}
          <b>
            {rows.filter((x) => x.hit).length} of {rows.length}
          </b>{" "}
          results within range. Signed deviation uses the original midpoint. A
          beat can also signal a conservative forecast.
        </p>
        <div className="strip">
          {rows.map((r) => (
            <div key={r.end} title={r.end + " · " + sign(r.bias) + "%"}>
              <i
                style={{
                  height: Math.max(1, Math.abs(r.bias) * 3) + "px",
                  background: r.hit
                    ? "#84b7ab"
                    : r.bias > 0
                      ? "#007567"
                      : "#b84327",
                }}
              ></i>
              <small>{sign(r.bias)}</small>
            </div>
          ))}
        </div>
        <div className="foot">
          Chronological · deviation in % · pale green within range, dark green
          above, red below
        </div>
      </Panel>
      <div className="grid">
        <Panel title="Quarterly ledger · USD m">
          <Table headers="Period end|Midpoint|± Range|M1 initial|Actual|Δ %|Hit">
            {rows
              .slice()
              .reverse()
              .map((r) => (
                <tr key={r.end}>
                  <td>{r.end}</td>
                  <td title={r.issued}>{link(r.source, num(r.mid))}</td>
                  <td>{num(r.width)}</td>
                  <td>{num(r.m1, 0)}</td>
                  <td title={r.reported}>{link(r.result, num(r.actual))}</td>
                  <td className={tone(r.bias)}>{sign(r.bias)}</td>
                  <td>{r.hit ? "Yes" : "No"}</td>
                </tr>
              ))}
          </Table>
        </Panel>
        <div>
          <Panel title="Forecast check">
            <small>Last four quarters per issuer · n = {h.n}</small>
            <h3>
              {num(h.m0.mape)}% → {num(h.m1.mape)}%
            </h3>
            <p>
              Mean absolute percentage error, pooled NVDA and AMD. M0 uses the
              guidance midpoint. M1 adjusts for the last {s.metrics.window}{" "}
              known signed misses.
            </p>
            <p>
              Two issuers, a small reused holdout and no consensus feed. No
              claim of investment performance.
            </p>
          </Panel>
          <Panel title="Rolling bridge" action={<Stamp>Lab · USD m</Stamp>}>
            {[
              ["Original midpoint", "10,000"],
              ["Bias assumption", "−200"],
              ["Export change", "−300"],
              ["Already included", "+200"],
              ["LAB-01", "9,700"],
              ["Replacement orders", "+65"],
              ["LAB-02 · no PM overlay", "9,765"],
              ["LAB-02 · approved −150", "9,615"],
            ].map(([k, v]) => (
              <div key={k} className="line">
                <span>{k}</span>
                <b>{v}</b>
              </div>
            ))}
            <p>
              Separate simulation. The revenue change does not imply a price
              move.
            </p>
          </Panel>
        </div>
      </div>
    </>
  );
}
function CommitmentLedger({ s, t }) {
  // One row per dated management commitment: what was promised, what the
  // source was, what actually happened, and whether the result landed inside
  // the promised range. This is the credibility base the harness measures
  // against — every bias number and M1 forecast traces back to these rows.
  const rows = s.guidance[t];
  return (
    <Panel
      title="Commitment ledger"
      action={
        rows ? (
          <Stamp hot={rows.filter((r) => !r.hit).length > 0}>
            {rows.filter((r) => r.hit).length}/{rows.length} in range
          </Stamp>
        ) : null
      }
    >
      {!rows ? (
        <p className="foot">No dated guidance record for {t} yet.</p>
      ) : (
        <table>
          <thead>
            <tr>
              <th>Issued</th>
              <th>Quarter end</th>
              <th>Promise (mid, USDm)</th>
              <th>Actual</th>
              <th>Signed dev</th>
              <th>Result</th>
              <th>Source</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.issued + r.end}>
                <td>
                  <time>{r.issued}</time>
                </td>
                <td>{r.end}</td>
                <td>
                  {r.mid} ± {r.width}
                </td>
                <td>{r.actual}</td>
                <td className={r.hit ? "" : r.bias > 0 ? "hot" : "down"}>
                  {sign(r.bias)}%
                </td>
                <td>
                  <Stamp hot={r.hit === false}>
                    {r.hit == null ? "—" : r.hit ? "in range" : "missed"}
                  </Stamp>
                </td>
                <td>
                  {link(r.source, "guide")}
                  <br />
                  {r.result && link(r.result, "result")}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <p className="foot">
        Hit means the reported quarter landed inside the promised range. A
        signed deviation above zero with an in-range result signals a
        conservative floor — the pattern NVDA repeats.
      </p>
    </Panel>
  );
}

function Company(a) {
  const { s, t, T, p, post, review } = a,
    [newT, N] = state("");
  const list = s.feed.filter((x) => x.ticker === t),
    lead = list.find(
      (x) => x.channel === "leadership" || x.channel === "controls",
    ),
    r = p.rows.find((r) => r.ticker === t);
  const notes = list.filter((e) => e.sensitive);
  return (
    <>
      <Research key={t} {...a}/>
      {t==="SMCI" && <Replay s={s}/>}
      {!s.cases[t] && !list.length && <p>No source available. Refresh the feed before opening a filing review.</p>}
      {s.health[t] !== undefined && <div className="registry">
      <h2 className="sectionTitle">Separate registry · latest available records</h2>
      <Panel
        title={t + " · " + (r?.thesis || "Research file")}
        action={<Options items={Object.keys(s.health)} value={t} set={T} />}
      >
        <div className="three">
          {[
            [
              "Structural exposure",
              lead
                ? lead.title + " · inspect role and succession disclosures."
                : "No verified key-person assessment. Check oversight and succession.",
            ],
            [
              "Emerging pressure",
              notes.length
                ? notes.length +
                  " unverified notes. Check corroboration and timing."
                : list[0]?.question || "Awaiting SEC check.",
            ],
            [
              "Management response",
              s.guidance[t]
                ? s.guidance[t].filter((r) => r.hit).length +
                  " of " +
                  s.guidance[t].length +
                  " in range. Investigate guidance changes and offsets."
                : "No paired guidance. Request a dated response and a measurable milestone.",
            ],
          ].map(([k, v]) => (
            <div key={k}>
              <small>{k}</small>
              <p>{v}</p>
            </div>
          ))}
        </div>
        {!sample && (
          <div className="actions">
            {list[0] && (
              <button onClick={() => review({ key: list[0].id, issuer:t, full: true })}>
                Route latest registry entry
              </button>
            )}
            <input
              aria-label="New ticker"
              placeholder="New US ticker"
              value={newT}
              onChange={(e) => N(e.target.value.toUpperCase().trim())}
            />
            <button
              disabled={!newT}
              onClick={async () => {
                if (
                  await post("book", {
                    ...p,
                    rows: [...p.rows, { ticker: newT, weight: 0, watch: true }],
                  })
                ) {
                  T(newT);
                  N("");
                  post("refresh");
                }
              }}
            >
              Add to watch & scan
            </button>
          </div>
        )}
      </Panel>
      {!s.cases[t] && <CommitmentLedger s={s} t={t} />}
      <div className="grid">
        <Panel title="Evidence timeline">
          {list.map((e) => (
            <Entry key={e.id} {...a} e={e} />
          ))}
        </Panel>
        <Panel title="Add a research lead">
          <p>
            Public, authorized material only. Include the original paragraph or
            page location. Employee reports are supporting leads. No personal
            data. Notes stay local and require review.
          </p>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              a.intake({
                ticker: t,
                ...Object.fromEntries(new FormData(e.target)),
              });
            }}
          >
            <select name="kind">
              {[
                "workforce",
                "policy",
                "leadership",
                "guidance",
                "controls",
              ].map((x) => (
                <option key={x}>{x}</option>
              ))}
            </select>
            <input
              name="published"
              aria-label="Publication date"
              type="date"
              required
            />
            <input
              name="source"
              type="url"
              placeholder="https://original-source"
              required
            />
            <textarea
              required
              minLength={15}
              maxLength={1800}
              name="text"
              placeholder="Observation, counterevidence and location"
            />
            <button disabled={!!sample}>Route for local review</button>
          </form>
        </Panel>
      </div>
      </div>}
    </>
  );
}
function Stress({ p, go, post, msg }) {
  const [draft, D] = state(p),
    rows = draft.rows,
    edit = (i, k, v) =>
      D({
        ...draft,
        rows: rows.map((r, j) => (j === i ? { ...r, [k]: v } : r)),
      });
  const bp = (r) =>
    r.watch || r.shock == null || r.shock === "" ? null : +r.weight * r.shock;
  const total = rows.reduce((v, r) => v + (bp(r) || 0), 0),
    missing = rows.filter((r) => !r.watch && bp(r) == null);
  async function upload(e) {
    const file = e.target.files[0];
    if (!file) return;
    try {
      let r = await request(
        "/upload/" + file.name.split(".").pop().toLowerCase(),
        file,
      );
      D({ ...draft, rows: r });
    } catch (e) {
      msg(e.message);
    }
  }
  return (
    <>
      <Panel title="Scenario inputs" action={<Stamp>Unsaved preview</Stamp>}>
        <div className="actions">
          <label>
            NAV · USD{" "}
            <input
              type="number"
              value={draft.nav}
              onChange={(e) => D({ ...draft, nav: e.target.value })}
            />
          </label>
          <label>
            Budget · bp{" "}
            <input
              type="number"
              value={draft.budget}
              onChange={(e) => D({ ...draft, budget: e.target.value })}
            />
          </label>
          {!sample && (
            <label>
              CSV / XLSX{" "}
              <input type="file" accept=".csv,.xlsx" onChange={upload} />
            </label>
          )}
        </div>
        <p>
          Use signed percentages. Blank shocks are unknown, zero assumes
          unchanged. Mark zero-weight names as watch only.
        </p>
      </Panel>
      <div className="grid">
        <Panel title="Joint price moves">
          <Table headers="Ticker|Weight %|Shock %|Watch|P&L bp|">
            {rows.map((r, i) => (
              <tr key={i}>
                {["ticker", "weight", "shock"].map((k) => (
                  <td key={k}>
                    <input
                      className="cell"
                      aria-label={k + " " + i}
                      type={k === "ticker" ? "text" : "number"}
                      value={r[k] ?? ""}
                      onChange={(e) => edit(i, k, e.target.value)}
                    />
                  </td>
                ))}
                <td>
                  <input
                    aria-label={"watch " + i}
                    type="checkbox"
                    checked={!!r.watch}
                    onChange={(e) => edit(i, "watch", e.target.checked)}
                  />
                </td>
                <td>{sign(bp(r))}</td>
                <td>
                  <button
                    className="text"
                    onClick={() =>
                      D({ ...draft, rows: rows.filter((_, j) => i !== j) })
                    }
                  >
                    Remove
                  </button>
                </td>
              </tr>
            ))}
          </Table>
          <button
            onClick={() =>
              D({
                ...draft,
                rows: [...rows, { ticker: "", weight: 0, watch: true }],
              })
            }
          >
            + Add row
          </button>
        </Panel>
        <div>
          <section className="focus">
            <small>Covered P&L</small>
            <h2>{sign(total)} bp</h2>
            <p>
              {missing.length
                ? missing.length + " shocks missing · incomplete coverage"
                : num(Math.abs(+draft.budget + total)) +
                  " bp " +
                  (+draft.budget + total < 0 ? "over budget" : "remaining")}
            </p>
            {!sample && (
              <button
                onClick={async () => {
                  if (await post("book", draft)) go(0);
                }}
              >
                Confirm as PM
              </button>
            )}
          </section>
          <section>
            <p>
              Python validates the book when saved. A change makes reviews on
              prior inputs stale.
            </p>
            <div className="actions">
              <button onClick={() => D(p)}>Discard edits</button>
              {!sample && (
                <button
                  className="text"
                  onClick={async () => {
                    if (
                      confirm(
                        "Replace the current portfolio with the teaching example?",
                      ) &&
                      (await post("reset"))
                    )
                      go(0);
                  }}
                >
                  Restore example
                </button>
              )}
            </div>
          </section>
        </div>
      </div>
    </>
  );
}
function Branches({branches}){
  const [decision,D] = state(""), [later,L] = state(false);
  const path=branches[decision||"adopt"];
  const current=path[later?2:decision?1:0];
  return <Panel title="What changes after the PM decides?" action={<Stamp>Branch replay · USD m</Stamp>}>
    <p>A simulated export restriction leaves a 9,700 forecast. The impact analyst proposes another 150 reduction for delayed customer spending, at 40% stated confidence. Would you include it?</p>
    <div className="actions">
      {["adopt","reject"].map(k=><button key={k} className={decision && decision!==k?"text":""} onClick={()=>{D(k);L(false)}}>{k==="adopt"?"Adopt −150":"Reject adjustment"}</button>)}
      <button disabled={!decision||later} onClick={()=>L(true)}>Next disclosure · +65</button>
      <button className="text" onClick={()=>{D("");L(false)}}>Restart</button>
    </div>
    <div className="comparison">
      {["Before decision","PM sign-off","After new orders"].map((name,i)=><div key={name} className={current===path[i]?"present":""}><small>{name}</small>
      <b>{i===0||(i===1&&decision)||later?num(path[i].sales_USDm):"—"}</b></div>)}
    </div>
    <p className="foot">Saved rules runs · {current.stage} · {current.saved_count} roles · {current.id}. Replaying a choice leaves the audit trail untouched. The price shock remains a separate PM assumption.</p>
  </Panel>
}
function Ops({ s, post, review, id, I }) {
  const r = s.runs.find((t) => t.id === id) || s.runs[0],
    c = s.candidate;
  return (
    <>
      {s.branches && <Branches branches={s.branches}/>}
      <Panel
        title="Review controller"
        action={
          <Stamp>
            {sample
              ? "Replay only"
              : s.codex
                ? "Codex enabled"
                : "Model off · rules + replay"}
          </Stamp>
        }
      >
        <p>
          LAB-01 tests an export restriction, LAB-02 adds orders. Both use
          fictional data. The recording preserves eight model responses. A rule
          pass only checks the calculation exercise.
        </p>
        {!sample && (
          <div className="actions">
            <button onClick={() => review({ ...testRun, mode: "recorded" })}>
              Eight-role replay
            </button>
            <button onClick={() => review({ ...testRun, pause: 3 })}>
              LAB-01 · pause after 3
            </button>
            <button onClick={() => review({ key: "update" })}>
              LAB-02 · update
            </button>
            {s.codex && (
              <button onClick={() => review({ ...testRun, mode: "codex" })}>
                Run live · uses quota
              </button>
            )}
          </div>
        )}
        {s.errors?.map((e, i) => (
          <p className="down" key={i}>
            {e}
          </p>
        ))}
      </Panel>
      <div className="grid">
        <div>
          {r ? (
            <Panel
              title={r.event.ticker + " · " + r.event.title}
              action={<Stamp hot={r.stage === "escalated"}>{r.stage}</Stamp>}
            >
              <small>
                {r.mode} · {r.event.status} · {r.kind}
              </small>
              <p>{r.event.text}</p>
              <div className="line">
                <b>
                  {Object.keys(r.results).length} / {r.roles.length} saved
                  outputs
                </b>
                <span>
                  Round {r.round} · {r.calls} calls
                </span>
              </div>
              {r.numbers.forecast && (
                <p>
                  Scenario sales <b>{num(r.numbers.forecast)} USDm</b> ·
                  Portfolio stress {sign(r.numbers.bp)} bp
                </p>
              )}
              {r.carry && <p>Carried from approved parent · {r.carry.amount} USDm</p>}
              {r.pm_check && <p>PM decision · {r.pm_check.decision} · recomputed {r.pm_check.recomputed_USDm} USDm. Role outputs below show the pre-decision baseline.</p>}
              {r.event.links?.map(([t, k, q]) => (
                <div className="line" key={t}>
                  <b>{t}</b>
                  {k} · {q}
                </div>
              ))}
              {r.stale && (
                <p className="down">Stale inputs. Start a fresh review.</p>
              )}
              {r.problem && <p className="down">{r.problem}</p>}
              {r.stage === "escalated" && (
                <p className="down">
                  Human review required ·{" "}
                  {r.issues.join(", ") || "unverified evidence"}
                </p>
              )}
              {!sample && !r.stale && (
                <div className="actions">
                  {{
                    paused: ["resume", "cancel"],
                    running: ["pause", "cancel", "resume"],
                    ready: ["resume"],
                    blocked: ["resume", "cancel"],
                    proposed: ["adopt", "reject", "cancel"],
                    review: ["approve"],
                  }[r.stage]?.map((v) => (
                    <button key={v} onClick={() => post(v, { id: r.id })}>
                      {v === "approve"
                        ? "PM approve simulation"
                        : v === "adopt"
                          ? "PM adopt adjustment"
                          : v === "reject"
                            ? "PM reject"
                            : v}
                    </button>
                  ))}
                </div>
              )}
              {r.roles.map((k) => {
                let o = r.results[k];
                return (
                  <article key={k}>
                    <header>
                      <b>{roles[k]}</b>
                      <Stamp hot={!!o && o.decision !== "pass"}>
                        {o?.decision || "queued"}
                      </Stamp>
                    </header>
                    {o && (
                      <>
                        <p>{o.finding}</p>
                        <div className="foot">Next · {o.check}</div>
                      </>
                    )}
                  </article>
                );
              })}
              {r.stage === "proposed" && r.results?.impact?.adjustment && (
                <article className="adjustment-gate">
                  <header>
                    <b>Adjustment proposal · PM gate</b>
                    <Stamp hot>pending</Stamp>
                  </header>
                  <p>
                    Mechanism · {r.results.impact.adjustment.mechanism}
                    <br />
                    Amount · {r.results.impact.adjustment.amount} USDm ·
                    confidence {r.results.impact.adjustment.confidence}
                    <br />
                    Evidence · {r.results.impact.adjustment.evidence_id}
                  </p>
                  <p className="foot">
                    Forecast is not repriced until you adopt. Adopting adds this
                    row to the bridge and records your name in the audit trail.
                  </p>
                </article>
              )}
              {r.adopted && (
                <p className="foot">
                  Adopted · {r.adopted.mechanism} · {r.adopted.amount} USDm by{" "}
                  {r.adopted.adopted_by} · forecast{" "}
                  {r.numbers.pre_adopt_forecast} → {r.numbers.forecast} USDm
                </p>
              )}
              {r.rejected && (
                <p className="foot">
                  Rejected · {r.rejected.mechanism} by {r.rejected.rejected_by}
                </p>
              )}
              <p>
                Run {r.id} ·{" "}
                {r.event.source.startsWith("https:")
                  ? link(r.event.source, "Source")
                  : r.event.source}
              </p>
              <p>
                Manifest {r.manifest || "pending"}{" "}
                {r.parent && "· prior " + r.parent}
              </p>
            </Panel>
          ) : (
            <section>
              Start a simulation or select a filing to inspect the handoffs.
            </section>
          )}
        </div>
        <div>
          <Panel title="Recent runs">
            {s.runs.map((v) => (
              <button
                className={"run " + (r?.id === v.id ? "sel" : "")}
                key={v.id}
                onClick={() => I(v.id)}
              >
                {v.event.ticker} · {v.key} / {v.mode} <b>{v.stage}</b>
                <br />
                <time>
                  {clock(v.created)} · {v.id.slice(0, 7)}
                </time>
              </button>
            ))}
          </Panel>
          <Panel title="Method review">
            <p>
              Compare {s.metrics.window} quarters with the alternate window on
              the same observations. Both development and holdout MAPE must
              improve.
            </p>
            {c && (
              <p>
                <b>{c.stage}</b> · {c.prior.window} → {c.next.window} quarters
                <br />
                Holdout {c.prior.holdout.m1.mape}% → {c.next.holdout.m1.mape}%
              </p>
            )}
            {!sample && (
              <div className="actions">
                {[
                  "evaluate",
                  ...(c?.stage === "pending" ? ["adopt"] : []),
                  ...(s.canRollback ? ["rollback"] : []),
                ].map((cmd) => (
                  <button key={cmd} onClick={() => post("evo", { cmd })}>
                    {cmd === "evaluate" ? cmd : "Founder · " + cmd}
                  </button>
                ))}
              </div>
            )}
          </Panel>
          <Panel title="Audit trail">
            {s.trace.slice(0, 16).map((x, i) => (
              <div className="line" key={i}>
                <time>{x.ts.slice(11, 19)}</time>
                <code>{x.id.slice(0, 7)}</code>
                <b>{x.action}</b>
              </div>
            ))}
          </Panel>
        </div>
      </div>
    </>
  );
}
async function request(url, body) {
  let res = await fetch(
    url,
    body
      ? {
          method: "POST",
          headers: {
            "X-Lens": "desk",
            "Content-Type":
              body instanceof File
                ? "application/octet-stream"
                : "application/json",
          },
          body: body instanceof File ? body : JSON.stringify(body),
        }
      : {},
  );
  if (!res.ok) throw Error((await res.json()).detail || "Unavailable");
  return res.json();
}
function App() {
  const [s, S] = state(sample),
    [page, P] = state(0),
    [t, T] = state("NVDA"),
    [id, I] = state(""),
    [message, msg] = state(""),
    [chat, C] = state(false),
    [q, Q] = state(""),
    [history, H] = state([]);
  const refresh = async () => {
    try {
      S(await request("/state"));
    } catch (e) {
      msg("Desk unavailable · start the local server");
    }
  };
  effect(() => {
    if (sample) return;
    refresh();
    let h = setInterval(refresh, 5500);
    return () => clearInterval(h);
  }, []);
  effect(() => {
    if (!message) return;
    let h = setTimeout(() => msg(""), 5300);
    return () => clearTimeout(h);
  }, [message]);
  if (!s) return <main>{message || "Opening portfolio…"}</main>;
  let p = s.portfolio;
  const go = (i) => {
    P(i);
    C(false);
    window.scrollTo(0, 0);
  };
  const company = (k) => {
    T(k);
    go(3);
  };
  const post = async (v, x = {}) => {
    try {
      let r = await request("/action/" + v, x);
      await refresh();
      if (v !== "ask")
        msg(
          r.answer ||
            { refresh: "SEC scan queued", book: "Saved locally" }[v] ||
            "Desk updated",
        );
      return r;
    } catch (e) {
      msg(e.message);
    }
  };
  const run = async (v, x) => {
    let r = await post(v, x);
    if (r) {
      I(r.id || "");
      go(5);
    }
  };
  const review = (x) => run("review", x),
    intake = (x) => run("note", x);
  const ask = async (query) => {
    if (!query.trim()) return;
    Q("");
    let r = await post("ask", { q: query });
    if (r) H((prev) => [...prev, [query, r.answer, s.version]]);
  };
  const Page = [Portfolio, Feed, Guidance, Company, Stress, Ops][page];
  return (
    <>
      <div className="mast">
        <div className="wrap">
          <div className="brand">
            <svg width="31" height="31" viewBox="0 0 32 32">
              <circle
                cx="14"
                cy="14"
                r="12"
                stroke="currentColor"
                fill="none"
                strokeWidth="2"
              />
              <path
                d="M23 23l7 7M7 15h4l3-6 3 11 3-6h5"
                stroke="currentColor"
                strokeWidth="2"
                fill="none"
              />
            </svg>
            ExecutiveLens
          </div>
          <div className="actions">
            <small>{sample ? "Offline preview" : "Local workspace"}</small>
            {!sample && <button onClick={() => C(true)}>Ask Copilot ↗</button>}
          </div>
        </div>
      </div>
      <nav>
        <div className="wrap">
          {tabs.map((x, i) => (
            <button
              key={x}
              className={page === i ? "active" : ""}
              onClick={() => go(i)}
            >
              {x}
            </button>
          ))}
        </div>
      </nav>
      <main>
        <header className="title">
          <div>
            <small>
              Fundamental equity &nbsp; / &nbsp; Long–short &nbsp; · &nbsp;{" "}
              {sample ? "Historical research desk" : "Research prototype"}
            </small>
            <h1>
              {
                [
                  "Leadership intelligence",
                  "Live risk feed",
                  "Guidance tracker",
                  "Company research",
                  "Stress test",
                  "Research operations",
                ][page]
              }
            </h1>
          </div>
          {!sample && (
            <button disabled={s.busy} onClick={() => post("refresh")}>
              {s.busy ? "Scanning…" : "↻  Refresh SEC"}
            </button>
          )}
        </header>
        <Page
          {...{
            s,
            p,
            t: s.cases[t] || s.health[t] !== undefined ? t : p.rows[0].ticker,
            T,
            company,
            post,
            go,
            review,
            intake,
            id,
            I,
            msg,
          }}
        />
        <footer>
          ExecutiveLens　/　
          {sample
            ? "Snapshot · open the app for source checks, research and approvals"
            : "Local research only · no order routing"}
          　/　Engine {s.version.slice(0, 8)}
        </footer>
      </main>
      {chat && (
        <aside>
          <header>
            <h2>Desk Copilot</h2>
            <button onClick={() => C(false)}>Close</button>
          </header>
          <p>Local question lookup · no external model</p>
          {[
            "NVDA guidance accuracy",
            "AMD SEC disclosures",
            "NVDA position risk",
            "Why was LAB-01 held?",
          ].map((x) => (
            <button key={x} className="run" onClick={() => ask(x)}>
              {x} ↗
            </button>
          ))}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              ask(q);
            }}
          >
            <input
              value={q}
              onChange={(e) => Q(e.target.value)}
              placeholder="Ask about the current book"
            />
            <button>Ask</button>
          </form>
          <button className="text" onClick={() => company(t)}>
            Open {t} for new research →
          </button>
          {history
            .slice()
            .reverse()
            .map(([question, a, v], i) => (
              <article key={i}>
                <b>{question}</b>
                <p>{a}</p>
                <time>Engine {v.slice(0, 8)}</time>
              </article>
            ))}
        </aside>
      )}
      {message && (
        <div role="status" onClick={() => msg("")}>
          {message}
        </div>
      )}
    </>
  );
}
createRoot(document.getElementById("app")).render(<App />);
