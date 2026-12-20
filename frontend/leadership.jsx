import {TrackPlot,Commitments} from "./tracker.jsx";
import React, {useState} from "react";

const fmt = n => n.toLocaleString("en-US",{maximumFractionDigits:2});
const points = n => n.toFixed(1);
const ref = (url,title) => <a href={url} target="_blank" rel="noopener noreferrer">{title} ↗</a>;
const roles = {director:"Director",guidance:"Guidance",governance:"Governance",organization:"Organization",external:"Exposure",cross:"Cross-check",impact:"Impact",reviewer:"Reviewer"};

export function Finder({s,company}) {
  const [q,Q]=useState(""), [error,E]=useState("");
  const choices=Object.values(s.cases);
  function select(e) {
    e.preventDefault();
    const value=q.trim().toLowerCase();
    const matches=choices.filter(c=>[c.name.toLowerCase(),c.ticker.toLowerCase(),...(c.ticker==="GOOGL"?["google","goog"]:[]),...(c.ticker==="META"?["meta","facebook"]:[])].some(k=>k===value || (value.length>1 && k.startsWith(value))));
    if(matches.length===1){company(matches[0].ticker);Q("");E("")}
    else E("Choose a covered company below. No other issuer will be substituted.");
  }
  return <div className="finder">
    <form onSubmit={select}><input list="case-names" value={q} placeholder="Company or ticker" aria-label="Company or ticker" onChange={e=>{Q(e.target.value);E("")}}/>
    <datalist id="case-names">{choices.map(c=><option key={c.ticker} value={c.ticker}>{c.name}</option>)}</datalist>
    <button>Open research →</button></form>
    {error && <p role="alert">{error}</p>}
    <div className="symbols">{choices.map(c=><button key={c.ticker} onClick={()=>company(c.ticker)}>{c.ticker}</button>)}</div>
  </div>
}

export function Overview({s,company,t,T,go}) {
  const chosen=s.cases[t]?t:"NVDA",set=T;
  const c=s.cases[chosen];
  return <div className="atlas">
    <section className="matrix">
      <header><h2>Research coverage</h2><small>10 historical cases</small></header>
      <div className="caseRow labels"><small>Company</small><small>Quality</small><small>Risk</small><small>Records</small></div>
      {Object.values(s.cases).map(x=><button className={"caseRow "+(chosen===x.ticker?"chosen":"")} key={x.ticker} onClick={()=>set(x.ticker)} aria-pressed={chosen===x.ticker}>
        <span className="issuerCell"><b>{x.ticker}</b><span>{x.name}</span></span>
        {["quality","risk"].map(k=><span className={"band "+k} key={k}><i><b style={{width:x.scores[k]+"%"}}/></i>{Math.round(x.scores[k])}</span>)}
        <span>{x.rows.length||x.other?.items.length}</span></button>)}
      <p className="foot">Scores use illustrative assumptions on a 0–100 scale. Records count public targets available by each brief’s date. Reporting periods and metrics vary.</p>
    </section>
    <section className="leadHero">
      <div className="tickerMeta"><span>{chosen}</span><small>As of {c.date}</small></div>
      <h2>{c.name}</h2><p className="ask">{c.question}</p><p>{c.fact}</p>
      {c.rows.length ? <div className="spark"><small>Revenue vs. midpoint · {c.rows.length} quarters</small><TrackPlot rows={c.rows} mini/></div>:
        <div className="miniTargets">{c.other?.items.map(x=><div key={x.label}><span>{x.label}</span><b>{x.outcome}</b></div>)}</div>}
      <div className="actions"><button className="lit" onClick={()=>company(chosen)}>View Research Brief →</button><button className="heroLink" onClick={()=>{set(chosen);go(2)}}>Check guidance</button></div>
      <div className="searchBlock"><small>Explore another company</small><Finder s={s} company={company}/></div>
    </section>
  </div>
}

function Pairs({c}){
  if(c.other) return <Commitments c={c}/>;
  const g=c.guidance;
  return <section><header><h2>Promises and delivery</h2><small>Revenue · USD millions</small></header>
    <p>{g.note}</p>
    {!!g.n && <>
      <div className="bands"><span>{g.below} below</span><span>{g.inside} inside</span><span>{g.above} above</span><span>Worst shortfall · ${fmt(g.worst)}m</span></div>
      <div className="scroll"><table><thead><tr>{["Fiscal end","Outlook","Range","Actual","Bias","Result"].map(k=><th key={k}>{k}</th>)}</tr></thead>
      <tbody>{[...c.rows].reverse().map(r=><tr key={r.end}><td>{r.end}</td><td>{ref(r.source,r.issued)}</td><td>{fmt(r.mid-r.width)} – {fmt(r.mid+r.width)}</td><td>{fmt(r.actual)}</td><td>{r.bias>0?"+":""}{fmt(r.bias)}%</td><td>{ref(r.result,r.reported)}</td></tr>)}</tbody></table></div>
    </>}
    <p className="foot">Positive bias means actual revenue exceeded the midpoint. A miss is measured against the lower bound. Only comparable original ranges enter this table. A score requires four pairs and a result within the preceding year.</p>
  </section>
}

export function Research({s,t,company,post,I,go,review}){
  const c=s.cases[t], sample=!!window.EL_SNAPSHOT;
  const [run,R]=useState(null),[busy,B]=useState(false),[input,U]=useState(c?.assumptions);
  if(!c) return <section><h2>No historical case for {t}</h2><p>Check the filing registry below or choose a covered issuer. No leadership score has been assigned.</p><Finder s={s} company={company}/></section>;
  const [ex,cap,org,v,sig,res,shock,prep]=input.map(n=>(n-1)*25);
  const guide=c.guidance.score;
  const quality=(ex+cap+(org+prep)/2+(guide??0))/(guide==null?3:4);
  const base=.4*v+.4*sig+.2*(100-res), multiplier=1+.5*shock/100*(1-prep/100), risk=Math.min(100,base*multiplier);
  const changed=input.some((x,i)=>x!==c.assumptions[i]);
  const action=risk>=70?"Escalate for review":risk>=45?"Monitor closely":"Scheduled review";
  const update=(i,n)=>U(input.map((x,j)=>i===j?Number(n):x));
  async function assess(){
    B(true);
    const r=sample?s.caseRuns[t]:await post("review",{key:"case:"+t,issuer:t,full:true});
    B(false);
    if(!r)return;
    if(!sample && !["review","approved"].includes(r.stage)){I(r.id);go(5);return}
    U(c.assumptions); R(r);
    setTimeout(()=>document.querySelector("#handoffs")?.scrollIntoView({behavior:"smooth",block:"start"}),60);
  }
  const row=(i,label)=><label className="slider" key={label}><span>{label}</span><input aria-label={label} type="range" min="1" max="5" step="1" value={input[i]} onChange={e=>update(i,e.target.value)}/><b>{input[i]}/5</b></label>;
  return <>
    <section className="switchCase"><Finder s={s} company={company}/></section>
    <div className="printBrief">
    <section className="paper">
      <header><small>ExecutiveLens / Management Research Brief &nbsp; · &nbsp; {t} / {c.date}</small>
        <button className="text" onClick={()=>window.print()}>Print / Save PDF</button></header>
      <h2>{c.name}</h2><p className="question">{c.question}</p>
      <div className="scores">
        <div><small>Long-term quality</small><strong>{points(quality)} <em>/ 100</em></strong></div>
        <div><small>Near-term risk</small><strong>{points(risk)} <em>/ 100</em></strong></div>
        <div><small>Monitoring priority</small><strong>{action}</strong></div>
      </div>
      <p className="foot">{changed?"Your sensitivity test":"Teaching scenario"} · Historical evidence through {c.date}. Scores use illustrative analyst inputs. No event probabilities, current ratings or trade recommendations.</p>
      <div className="actions">
        <button disabled={busy} onClick={assess}>{busy?"Checking evidence…":sample?"Replay assessment":"Run assessment"} · {t}</button>
        {!sample && s.codex && <button onClick={()=>review({key:"case:"+t,issuer:t,full:true,mode:"codex"})}>Live analysis · uses quota</button>}
        <button className="text" onClick={()=>go(2)}>Guidance history</button>
        <button className="text" onClick={()=>go(6)}>Inspect workflow</button>
        <span className="foot">{sample?"Saved eight-role run":"Eight roles · local rules"} · uses original assumptions</span>
      </div>
    </section>
    {run && <section id="handoffs"><header><h2>Agent handoffs</h2><small>{sample?"Recorded rules":"Local rules"} · {Object.keys(run.results).length}/8</small></header>
      <p className="foot">Baseline case · {run.id} · {run.manifest} · No model calls. Slider edits affect the sensitivity test only.</p>
      {Object.entries(roles).map(([k,label],i)=><div className="handoff" key={k}><b>0{i+1} &nbsp; {label}</b><div>{run.results[k]?.finding}<div className="foot">{run.results[k]?.check}</div></div></div>)}
      {!sample && <button onClick={()=>{I(run.id);go(5)}}>Review in Operations →</button>}
    </section>}
    <div className="atlas">
      <section><small>01 &nbsp; / &nbsp; Public record</small><h3>Operating evidence</h3><p>{c.fact}</p>{ref(c.url,"Issuer disclosure · "+c.date)}
        <hr/><b>Competing explanation</b><p>{c.counter}</p>
        <b>Capital allocation</b><p>{c.capital}</p><b>Organization & continuity</b><p>{c.organization}</p>
      </section>
      <section className="watch"><small>02 &nbsp; / &nbsp; Portfolio decision</small><h3>{c.shock}</h3>
        <b>External shock scenario</b><p>{c.response}</p>
        <b>Reassessment trigger</b><p>{c.trigger}</p>
        <b>PM review</b><p>{risk>=70?"Review downside assumptions before increasing exposure.":risk>=45?"Assign an owner to check the next disclosure.":"Revisit at the next scheduled results release."} Verify board oversight, succession and execution evidence before relying on these priors.</p>
      </section>
    </div>
    <section className="sensitivity">
      <header><h2>How much does preparedness matter?</h2><button className="text" onClick={()=>U(c.assumptions)}>Reset inputs</button></header>
      <p>Move the inputs from 1 (low) to 5 (high). A larger shock amplifies the risk that remains after management prepares. Each change is temporary.</p>
      <div className="atlas"><div>{row(6,"External shock")}{row(7,"Preparedness")}</div>
      <div className="formula">{points(base)} × {multiplier.toFixed(3)} = {points(base*multiplier)}{base*multiplier>100?" → 100 cap":""}<div className="foot">Base risk × exposure multiplier · {points(risk-base)} additional points</div></div></div>
      <div className="comparison">{[["Weak",0],["Selected",prep],["Strong",100]].map(([label,ready])=>{
        const test=Math.min(100,base*(1+.5*shock/100*(1-ready/100)))
        return <div key={label} className={label==="Selected"?"present":""}><small>{label} response</small><b>{points(test)}</b>{test>=70?"Escalate":test>=45?"Monitor":"Scheduled"}</div>
      })}</div>
      <p className="foot">Same business, same shock. The spread isolates the effect of preparedness in this scenario. Internal resilience covers succession and internal controls only.</p>
      <details><summary>Review all assumptions and calculations</summary>
      <div className="atlas"><div>{row(0,"Strategic execution")}{row(1,"Capital allocation")}{row(2,"Organization")}</div><div>{row(3,"Structural vulnerability")}{row(4,"Emerging signals")}{row(5,"Internal resilience")}</div></div>
      <p>Each step represents 25 points starting at zero. Quality averages execution, capital allocation, organizational readiness (organization and preparedness averaged), and guidance when scored ({guide??"insufficient history"}). Guidance assigns up to 60 points for accuracy and 40 for avoiding downside misses. The accuracy component falls linearly to zero at 10% absolute error.</p>
      <p>Risk = 40% structural vulnerability + 40% emerging signals + 20% lack of internal resilience. The multiplier is 1 + 0.5 × shock × (1 − preparedness), with both factors scaled to 0–1. Review thresholds are 45 and 70. These teaching assumptions have no empirical calibration.</p></details>
    </section>
    <Pairs c={c}/>
    </div>
  </>
}
