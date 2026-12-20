import React,{useState} from "react"

const stages={
  intake:["Research mandate","Issuer, question & cutoff","The PM sets the issuer and mandate. The controller matches the issuer, disclosure date and review scope. Missing sources stop the request.","PM + controller"],
  director:["Research director","Frame the decision","The director identifies the claim under review, the key assumption and an alternative explanation. The controller fixes the role sequence."],
  guidance:["Guidance","Original vs. actual","Pair the original outlook and first reported result for the same period and scope. Check bias, range misses and sample size."],
  governance:["Governance","Oversight & succession","Check decision concentration, succession arrangements and the board’s ability to challenge a decision."],
  organization:["Organization","Execution & continuity","Assess milestones and team continuity. Seek corroboration before treating employee testimony as an operating signal."],
  external:["Exposure","Shock & preparedness","Separate the size of the external shock from the actions management could take to cushion it."],
  cross:["Cross-evidence","Challenge attribution","Compare the specialist findings. Count independent sources, identify conflicting evidence and preserve the strongest competing explanation."],
  impact:["Financial impact","Trace operating effects","Identify the operating channel. Check whether a loss is already in the outlook. A proposed adjustment cannot reprice a forecast on its own."],
  reviewer:["Independent review","Test evidence & math","Inspect the frozen outputs and sources. Cross-check arithmetic. A reviewer pass cannot clear another specialist’s unresolved objection."],
  gate:["Controller checks","Verify or hold","Check source identity, completeness, version, budget and arithmetic. An unresolved check holds the case. Live mode can retry disputed roles and downstream checks for up to three rounds in total.","Harness"],
  pm:["PM decision","Adopt, reject or defer","The PM retains the exposure decision. For the simulated adjustment, choose adopt or reject before approving the recomputed numbers. Nothing places orders.","Portfolio manager"],
  output:["Brief & triggers","Preserve the decision","Record the question, evidence, downside assumption and next trigger. The desk keeps each run. The linked LAB-02 update inherits the approved PM adjustment.","Research desk"]
}
const layout=[
 ["intake",0,0],["director",1,0],["guidance",0,1],["governance",1,1],["organization",2,1],["external",3,1],
 ["cross",3,2],["impact",2,2],["reviewer",1,2],["gate",0,2],["pm",0,3],["output",1,3]
]

function MapView({current,set,run}){
  return <div className="processMap">
    <svg preserveAspectRatio="none" viewBox="0 0 1000 440" aria-hidden="true">
      <defs><marker id="flowArrow" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="5" markerHeight="5" orient="auto"><path d="M0 0L8 4L0 8Z" fill="#607b92"/></marker></defs>
      <g fill="none" stroke="#607b92" strokeWidth="1.8" markerEnd="url(#flowArrow)">
        <path d="M228 55H268"/><path d="M375 90V110H125V127"/><path d="M375 90V127"/>
        <path d="M375 110H625V127"/><path d="M625 110H875V127"/>
        <path d="M125 200V220H875V237"/><path d="M772 275H732"/><path d="M522 275H482"/><path d="M272 275H232"/>
        <path d="M125 310V347"/><path d="M228 385H268"/>
      </g>
      <path d="M375 200V220M625 200V220M875 200V220" stroke="#607b92" strokeWidth="1.8"/>
      <g fill="none" strokeWidth="1.8" strokeDasharray="5 4" markerEnd="url(#flowArrow)">
        <path d="M22 275H5V110H120" stroke="#b6603e"/>
        <path d="M478 385H988V29H482" stroke="#168278"/>
      </g>
    </svg>
    {layout.map(([id,col,row])=>{
      const [title,label,,owner]=stages[id], result=run?.results[id];
      return <button key={id} className={"flowNode "+(owner?"control ":"")+(result?.decision && result.decision!=="pass"?"flagged":"")} aria-pressed={current===id} onClick={()=>{
        set(id)
        if(window.innerWidth<=680)document.querySelector(".stepDetails")?.scrollIntoView({block:"start"})
      }} style={{"--col":col,"--row":row}}>
        <b>{title}</b><span>{label}</span>
      </button>
    })}
    <span className="loopNote reviewNote">↺ Recheck disputed findings · 3 rounds max</span>
    <span className="loopNote nextNote">↺ New disclosure opens a fresh review</span>
  </div>
}

export function Workflow({s,t,T,go,I}){
  const [stage,select]=useState("director")
  const [source,mode]=useState("case")
  const issuer=s.cases[t]?t:""
  const trial=source==="trial"
  const run=trial?{results:s.recording,stage:"escalated"}:
    s.caseRuns?.[issuer]||s.runs.find(x=>x.key==="case:"+issuer && x.mode==="rules" && !x.stale)
  const o=run?.results?.[stage]
  const [title,,detail,owner]=stages[stage]
  const record=trial?"LAB-01 · recorded model":issuer?issuer+" · local rules":"Uncovered issuer"
  return <>
    <div className="flowTools">
      <label>Evidence <select value={trial?"trial":issuer} onChange={e=>{
        const k=e.target.value
        mode(k==="trial"?"trial":"case")
        if(k!=="trial")T(k)
        select(k==="trial"?"cross":"director")
      }}>
        {!issuer && <option value="" disabled>Choose an issuer</option>}
        {Object.values(s.cases).map(c=><option key={c.ticker} value={c.ticker}>{c.name} · rules</option>)}
        <option value="trial">LAB-01 · recorded model dissent</option>
      </select></label>
      <button className="text" onClick={()=>{mode(trial?"case":"trial");select(trial?"director":"cross")}}>{trial?"Back to company":"Inspect a disputed case"}</button>
    </div>
    <section className="workflowSheet" id="agent-map">
      <header><h2>From a management claim to a portfolio review</h2><span className="keyFlow"><i/>Agent <i/>Human or controller</span></header>
      <MapView current={stage} set={select} run={run}/>
      <p className="foot">Four specialists share the same evidence. The desk checkpoints one role at a time. A focused update can skip unrelated roles.</p>
    </section>
    <section className="stepDetails" aria-live="polite">
      <div><button className="text mobileReturn" onClick={()=>document.getElementById("agent-map").scrollIntoView()}>↑ Back to map</button><small>{owner||"Agent responsibility"}</small><h2>{title}</h2><p>{detail}</p></div>
      <div><small>{record}</small>
        {o?<><p><b>{o.decision.toUpperCase()}</b> &nbsp; {o.finding}</p><p>Next check · {o.check}</p></>:
         <p>{trial?"The case stays on hold. Governance and cross-evidence checks remain unresolved.":run?"Saved checks · "+Object.keys(run.results).length+" of 8. "+(run.stage||"review")+".":"Open a covered company and run its assessment to inspect the saved checks."}</p>}
        <button className="text" onClick={()=>{if(trial)I(s.runs.find(r=>r.mode==="recorded")?.id||"");go(trial?5:3)}}>{trial?"See Operations":"Open company research"}</button>
      </div>
    </section>
    {!trial && issuer && <section className="readThrough">
      <header><h2>What reaches the PM</h2><small>{issuer} · original scenario inputs</small></header>
      <div className="atlas">
        <div><b>Long-term quality · {s.cases[issuer].scores.quality.toFixed(1)}/100</b><p>{s.cases[issuer].question}</p>
          <p className="foot">Execution, capital allocation, organizational readiness and eligible guidance history.</p></div>
        <div><b>Near-term risk · {s.cases[issuer].scores.risk.toFixed(1)}/100</b><p>{s.cases[issuer].trigger}</p>
          <p className="foot">Structural exposure, emerging signals and internal resilience, adjusted for shock preparedness.</p></div>
      </div>
      <button className="text" onClick={()=>go(3)}>Test the assumptions in the brief</button>
    </section>}
    <div className="processNotes">
      <div><b>Evidence loop</b><p>Missing support goes back for review. The host can seek two targeted follow-ups. The live model receives only supplied evidence.</p></div>
      <div><b>Recovery loop</b><p>After an interruption, verify the saved inputs and resume the missing role. Completed results survive a worker restart.</p></div>
      <div><b>Learning loop</b><p>Compare alternative bias windows on two samples. The founder can adopt a better method or roll back a release.</p></div>
    </div>
  </>
}
