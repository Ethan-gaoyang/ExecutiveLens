# Operating model · what the prototype actually runs

[Annotated team and handoff diagrams](design.html#s02) · [Activity record](../evidence/run.json) · [Role instructions](../engine/roles.json)

The fund pays for a reproducible decision about what to investigate. One issuer can beat guidance repeatedly while a change in oversight raises a different concern. The PM needs both records, the exposure and a specific fact that would change the view. ExecutiveLens keeps claim strength, economic assumptions, data freshness and workflow status separate.

The [product specification](ExecutiveLens-spec.md) defines quality, vulnerability and the external shock interaction. The exposure role checks preparedness as part of organizational quality. No separate standalone geopolitical score enters quality. The portfolio loss example is independent of these indicators.

## Decision rights

~~~text
PM sets the mandate and approves the simulation          Founder controls method changes
                │                                                  │
                ▼                                                  ▼
Trigger → Controller checks source, time, scope and budget → bounded method review
                │                                                  │
                ▼                                             keep / adopt / undo
          Research Director proposes questions
                │
    ┌───────────┴────────────┬──────────────────┐
    ▼                        ▼                  ▼
Guidance       Governance + Org Health       External Risk
delivery       oversight and execution      exposure and response
    └───────────┬────────────┴──────────────────┘
                ▼
     Cross-Evidence → Financial Impact → Independent Reviewer
                │                            │
                └────── Controller checks ────┘
                     │          │              │
                 index only    hold      simulation sign-off
                     │          │              │
                    Web, local inbox, CLI and Codex skills
~~~

The controller selects a fixed route before asking for analysis. A full review uses eight roles. A leadership item invokes governance and organizational health. A workforce lead invokes organizational health and guidance. A policy item invokes external risk and guidance. The other four roles remain on every route. This limits the number of calls and keeps an individual model from bypassing review. The trial runs specialist work with up to three workers. The persistent controller advances one role at a time per case, with up to three background jobs in the web process.

| Role | Input and knowledge used | Skill and deliverable | Boundary and handoff |
|---|---|---|---|
| Research Director | Dated source, issuer and type | Frame material questions and counterclaims | Suggest scope. Controller retains routing. |
| Guidance Analyst | Supplied sales outlook, period and bridge if present | Reconcile original and incremental changes | Candidate only, sent to cross-check |
| Governance Analyst | Filing items or teaching packet | Identify missing succession, oversight or control evidence | An index does not prove a departure or wrongdoing. |
| Organizational Health Analyst | Supplied execution evidence. Private analyst notes use the local template only. | Separate labor reports from actual work disruption | No personnel profiling or autonomous sales deduction |
| External Risk Analyst | Simulated scope, amounts already covered and management response | Separate the rule, issuer exposure and mitigation | No assignment of blame from policy exposure |
| Cross-Evidence Analyst | Source plus prior findings | Flag shared origin, alternative explanations and missing support | Can request repair. Cannot rewrite earlier findings. |
| Financial Impact Analyst | Source, scoped findings and Python sales bridge if available | Check the financial argument and state the next sensitivity | Portfolio calculations stay in local Python. No trade authority. |
| Independent Reviewer | Frozen candidate findings and source | Check material consistency and request a justified repair | Cannot edit a candidate or clear another unresolved objection |

Each live role uses a separate Codex CLI request with a structured response containing source, finding, check and decision. Mode, role, attempt and results are recorded by the controller. Specialist live requests receive the supplied packet, not unrestricted source search. Independent calls may share model bias. The prompts direct the model to treat source text as untrusted. The model has no portfolio-write tool. Controller and owner checks are logical permissions on a single-user machine, without separate authenticated accounts.

## Acceptance and recovery

1. The PM confirms a signed book. The controller stores the mandate and compares it with the run snapshot at approval. SQL state transitions include an expected revision, preventing a late worker from replacing a newer decision.
2. SEC ingestion stores filing dates, accession, form, acceptance time and a source link. Duplicate accessions do not trigger additional intake notifications. A rolling 45-day queue ranks control items, policy, leadership, workforce, guidance and proxies in that order. Within a type, larger absolute positions come first, then newer items. A later annual or quarterly filing triggers a comparison question. The analyst must decide whether the matter is closed and provide a reason. Reopening retains an audit event.
3. A case binds the source, portfolio, code, mode, route and calibration release. Each dispatch reserves its attempt and each completed result is checkpointed. The database retains old cases. PM approval rechecks the content manifest, computations, scope and findings. A synthetic approval cannot approve a public allegation.
4. In live mode a repair can retry the disputed roles and downstream checks up to three rounds in total. Limits are 12 calls for a focused route, 40 for a full review, three attempts per role and round, and 1,800 seconds of accumulated dispatch time. These limits apply per case. An interruption may lose accounting for an unfinished provider request. Costs depend on the model account. A failed call blocks until a user retries. A lease prevents immediate duplicate dispatch after an unexpected exit.
5. The alternate method must reduce both development and final-slice forecast error before a founder action can switch it on. The founder can restore the prior window. A change does not rewrite saved results. This is a controlled comparison of two preset methods. It does not learn arbitrary new code.

## Financial conventions

- Guidance uses USD millions. M0 equals the prior release's next-quarter midpoint. M1 multiplies M0 by one plus the mean of the latest four known values of (actual − midpoint) / midpoint for the issuer. The alternate window is eight. A pair becomes historical only when its result has been published. MAE is in USD millions and MAPE uses actual sales as the denominator. Point-only guidance has no interval hit. New IR releases require source maintenance and a fresh extraction.
- The policy exercise adds each incremental revenue adjustment once. The $300m total restriction includes $200m already in guidance. After a separate $200m hypothetical bias haircut the forecast becomes $9,700m. With PM adoption and approval a further $150m reduction is carried forward. New orders add $65m to $9,550m for $9,615m. With rejection the same orders increase $9,700m to $9,765m. The bias haircut is disputed in the recorded trial.
- Signed book P&L in bp equals the sum of signed weight in percentage points times shock in percentage points. Multiply by NAV and divide by 10,000 for USD. The cap subtracts other adverse losses without crediting assumed gains. Missing shocks reduce covered gross and suppress the full-book verdict. Zero or beneficial shocks have no loss-based cap.
- The optional abnormal-return function expects pre-aligned daily stock and benchmark returns in decimals. It sums their differences over 1, 3 and 5 rows. The included series is synthetic and independent of the policy notice timing. There is no market-calendar alignment service, causal inference or automatic conversion from a revenue shock to a price forecast.

## Scope versus the design

The longer-term scope includes bulk text feeds, broad peer coverage, full guidance revisions, automatically aligned prices, detailed relationship graphs and a long forward validation experiment. The implementation uses ten dated leadership cases, seven consolidated guidance series, eight separate segment or operating comparisons, SEC indices, manual evidence, one selected governance chronology and fixed simulated cross-company relationships. The prospective study and human benchmarking remain open. No empirical estimate of a person's reliability or the probability of a future scandal is offered.
