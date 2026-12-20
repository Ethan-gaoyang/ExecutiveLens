import React, {useState} from "react"

const amount = n=>n.toLocaleString("en-US",{maximumFractionDigits:3})
const signed = n=>(n>0?"+":"")+n.toFixed(2)+"%"
const month = d=>new Date(d+"T00:00:00Z").toLocaleDateString("en-GB",{month:"short",year:"2-digit",timeZone:"UTC"})
const scope = c=>c.other?.label || (c.ticker==="AAPL"?"Revenue archive":"Group revenue")
const category = r=>r.hit?"Inside":r.bias>0?"Above":"Below"
const Link=({url,children})=><a href={url} target="_blank" rel="noopener noreferrer">{children} ↗</a>

export function TrackPlot({rows,index,select,mini=false}) {
  const max=Math.max(4,Math.ceil(Math.max(...rows.map(r=>Math.max(Math.abs(r.bias),r.widthPct/2)))/2)*2)
  const y=n=>50-45*n/max
  const every=mini?Math.ceil(rows.length/3):Math.ceil(rows.length/6)
  return <div className={"rangePlot"+(mini?" miniPlot":"")}>
    {[-max,-max/2,0,max/2,max].map(v=><div key={v} className={"guideLine"+(!v?" zero":"")} style={{top:y(v)+"%"}}><span>{v>0?"+":""}{v}%</span></div>)}
    <div className="plotSlots">
      {rows.map((r,i)=>{
        const h=r.widthPct/2, actual=y(r.bias), label=r.end+" · "+signed(r.bias)+" · "+category(r)+" range"
        const marks=<><i className="forecastRange" style={{top:y(h)+"%",height:(y(-h)-y(h))+"%"}}/>
          <i className="deltaStem" style={{top:Math.min(actual,50)+"%",height:Math.abs(actual-50)+"%"}}/>
          <b style={{top:actual+"%"}}/>
          {(i===rows.length-1 || ((i%every===0) && (rows.length-1-i>=Math.max(1,every/2))))&&<span>{month(r.end)}</span>}</>
        const cls="plotSlot "+category(r)+(index===i?" selected":"")
        return mini?<div key={r.end} title={label} className={cls}>{marks}</div>:
          <button key={r.end} type="button" aria-label={label} title={label} className={cls} aria-pressed={index===i} onClick={()=>select(i)}>{marks}</button>
      })}
    </div>
  </div>
}

export function Commitments({c}) {
  const a=c.other
  return <section className="separateTargets">
    <header><h2>{a.label}</h2><small>{c.name}</small></header>
    <p>{a.note}</p>
    <div className="targetRows">{a.items.map(row=><div key={row.label} className="targetRow">
      <div><b>{row.label}</b><time>{row.end}</time></div>
      <div><small>Original target</small><p>{row.target}</p></div>
      <div><small>Reported</small><strong>{row.unit==="USDm"?"$":""}{amount(row.value)}{row.unit==="USDm"?"m":" "+row.unit}</strong></div>
      <span className={"stamp "+(row.outcome==="Missed"?"hot":"")}>{row.outcome}</span>
      {row.baseline && <Link url={row.baseline}>Prior year</Link>}
    </div>)}</div>
    <div className="actions sources"><Link url={a.source}>Outlook · {a.issued}</Link><Link url={a.result}>Results · {a.reported}</Link></div>
    <p className="foot">Excluded from consolidated revenue accuracy. {c.guidance.note}.</p>
  </section>
}

function Revenue({c,rows,company}) {
  const [i,S]=useState(rows.length-1)
  const r=rows[i], avg=f=>rows.reduce((n,x)=>n+f(x),0)/rows.length
  const below=rows.filter(x=>category(x)==="Below").length
  const inside=rows.filter(x=>x.hit).length
  const width=r.width, state=category(r)
  return <>
    <div className="trackGrid">
      <section>
        <header><h2>Actual vs. guidance midpoint</h2><small>{rows.length} quarters</small></header>
        <div className="plotKey"><span>Guidance range</span><span>Above</span><span>Inside</span><span>Below</span></div>
        <TrackPlot rows={rows} index={i} select={S}/>
        <div className="statLine">
          <div><small>Mean absolute error</small><strong>{avg(x=>Math.abs(x.bias)).toFixed(2)}%</strong></div>
          <div><small>Signed bias</small><strong>{signed(avg(x=>x.bias))}</strong></div>
          <div><small>Within range</small><strong>{inside} / {rows.length}</strong></div>
          <div><small>Below range</small><strong>{below} / {rows.length}</strong></div>
        </div>
      </section>
      <section aria-live="polite" className="periodNote">
        <header><small>Period ended {r.end}</small><span className={"stamp "+(state==="Below"?"hot":"")}>{state} range</span></header>
        <h2>{signed(r.bias)}</h2>
        <p>Reported revenue was ${amount(Math.abs(r.actual-r.mid))}m {r.actual<r.mid?"below":r.actual===r.mid?"from":"above"} the midpoint.</p>
        <div className="line"><Link url={r.source}>Outlook</Link><b>${amount(r.mid-width)}–{amount(r.mid+width)}m</b></div>
        <div className="line"><Link url={r.result}>Actual</Link><b>${amount(r.actual)}m</b></div>
        <p className="foot">Issued {r.issued} · Reported {r.reported}</p>
        <button onClick={()=>company(c.ticker)}>Open {c.ticker} brief</button>
      </section>
    </div>
    <section>
      <header><h2>Quarterly ledger</h2><small>Revenue · USD millions</small></header>
      <p className="foot">Select a point above to inspect a quarter. The original midpoint is the baseline. M1 adjusts for past signed errors available on the issue date. Both headline errors use the original midpoint as their denominator. An upside surprise alone cannot establish forecasting skill.</p>
      <div className="scroll"><table><thead><tr>{["Period end","Outlook","Midpoint","M1","Reported","Deviation","Result"].map(k=><th key={k}>{k}</th>)}</tr></thead>
        <tbody>{[...rows].reverse().map(x=><tr key={x.end} className={x===r?"periodSelected":""}>
          <td>{x.end}</td><td><Link url={x.source}>{amount(x.mid-x.width)}–{amount(x.mid+x.width)}</Link></td>
          <td>{amount(x.mid)}</td><td>{amount(x.m1)}</td><td><Link url={x.result}>{amount(x.actual)}</Link></td>
          <td>{signed(x.bias)}</td><td><span className={"resultDot "+category(x)}>{category(x)}</span></td>
        </tr>)}</tbody>
      </table></div>
    </section>
  </>
}

export function Tracker({s,t,T,company}) {
  const c=s.cases[t]
  if(!c)return <section><h2>{t} has no paired track record</h2><p>Select one of the ten covered cases.</p><Chooser {...{s,t,T}}/></section>
  const rows=s.guidance[t]
  return <>
    <Chooser {...{s,t,T}}/>
    <div className="scopeLine">
      <h2>{c.name}</h2>{!c.other&&<span>{scope(c)}</span>}
      {c.other?<button className="text" onClick={()=>company(t)}>Open {t} brief</button>:<span>{month(rows[0].end)} – {month(rows.at(-1).end)}</span>}
    </div>
    {c.other?<Commitments c={c}/>:<>
      {t==="AAPL" && <p className="trackCaveat">Apple published these numerical ranges in 2019. The archive is too old to score the 2025 leadership case. <Link url="https://www.sec.gov/Archives/edgar/data/320193/000032019320000096/R39.htm">Quarterly results</Link></p>}
      {t==="SMCI" && <p className="trackCaveat">These comparisons use the original FY2024 forecasts and reported quarterly releases. Later revisions do not replace the original outlook.</p>}
      {rows.length>c.rows.length && <p className="trackCaveat">This research series extends beyond the {c.date} brief. The brief only uses the {c.rows.length} results available at that time.</p>}
      <Revenue key={t} {...{c,rows,company}}/>
    </>}
  </>
}

function Chooser({s,t,T}) {
  return <div className="chooser" role="group" aria-label="Guidance coverage">{Object.values(s.cases).map(c=>
    <button aria-pressed={t===c.ticker} key={c.ticker} onClick={()=>T(c.ticker)} title={c.name+" · "+scope(c)}>{c.ticker}</button>)}</div>
}
