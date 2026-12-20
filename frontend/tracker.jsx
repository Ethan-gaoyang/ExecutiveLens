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

function QuarterHistory({ticker,rows}) {
  const published=rows.filter(x=>x.actual!=null)
  const [selected,choose]=useState(published.at(-1).period)
  const current=rows.find(x=>x.period===selected)
  const margin=ticker==="AAPL", vehicles=ticker==="TSLA", capex=ticker==="GOOGL"
  const metric=margin?"Gross margin":vehicles?"Vehicle deliveries":capex?"Cash capital expenditures":"Quarterly revenue"
  const money=n=>n==null?"Pending":"$"+amount(n)+"m"
  const fmt=n=>n==null?"Pending":margin?n.toFixed(2)+"%":vehicles?amount(n):money(n)
  const target=x=>x.lo==null?"No paired range":x.point?"≈ "+fmt(x.lo):x.hi==null?"≥ "+fmt(x.lo):fmt(x.lo)+" – "+fmt(x.hi)
  const status=x=>x.actual==null?"Pending":x.lo==null?"Reported":x.point?"Estimate":x.actual<x.lo?"Below":x.hi==null?"Met":x.actual>x.hi?"Above":"Inside"
  const paired=published.filter(x=>x.hi!=null)
  const midpoint=x=>(x.lo+x.hi)/2
  const gap=x=>x.hi==null||x.actual==null?"—":margin?((x.actual-midpoint(x))>0?"+":"")+(x.actual-midpoint(x)).toFixed(2)+" pp":signed(100*(x.actual/midpoint(x)-1))
  const yoy=x=>{
    const past=rows[rows.indexOf(x)-4]?.actual
    return !past || x.actual==null?"—":margin?(x.actual-past).toFixed(2)+" pp":signed(100*(x.actual/past-1))
  }
  return <section className="quarters">
    <header><h2>{metric}</h2><small>2022–2026 · {published.length} of 20 reported</small></header>
    <div className="qLayout">
      <div>
        <div className="qMatrix">
          {["Year","Q1","Q2","Q3","Q4"].map(q=><small key={q}>{q}</small>)}
          {rows.map((x,i)=><React.Fragment key={x.period}>
            {i%4===0&&<b>{x.period.slice(0,4)}</b>}
            <button type="button" className={"qData "+status(x)} aria-pressed={x===current} key={x.period}
              aria-label={[x.period,fmt(x.actual),status(x)].join(" · ")} onClick={()=>choose(x.period)}>
              <strong>{x.actual==null?"—":fmt(x.actual)}</strong><span>{status(x)}</span>
            </button>
          </React.Fragment>)}
        </div>
        <p className="foot">Select any quarter to inspect its sources. Periods follow the calendar quarter of the reporting month, allowing for fiscal week shifts. Snapshot through 20 December 2026.</p>
      </div>
      <div className="qDetail" aria-live="polite">
        <header><h2>{current.period}</h2><small>{current.end||"Awaiting results"}</small></header>
        <div className="line"><span>Quarter outlook</span><b>{target(current)}</b></div>
        <div className="line"><span>Actual</span><b>{fmt(current.actual)}</b></div>
        {current.hi!=null&&<div className="line"><span>vs. midpoint</span><b>{gap(current)}</b></div>}
        <div className="line"><span>Year over year</span><b>{yoy(current)}</b></div>
        {current.ytd!=null&&<div className="line"><span>Year to date</span><b>{fmt(current.ytd)}</b></div>}
        {(vehicles||margin||capex)&&<div className="line"><span>Group revenue</span><b>{money(current.revenue)}</b></div>}
        {current.context&&<p>{current.context}</p>}
        <div className="actions sources">
          {current.source&&<Link url={current.source}>{vehicles?"Update":"Outlook"} · {current.issued}</Link>}
          {current.deliverySource&&<Link url={current.deliverySource}>Deliveries</Link>}
          {current.result&&<Link url={current.result}>Filed · {current.filed}</Link>}
          {current.prior&&<Link url={current.prior}>Prior cumulative filing</Link>}
        </div>
      </div>
    </div>
    <details className="quarterTable">
      <summary>All 20 quarters · {paired.length} reported ranges · {paired.filter(x=>status(x)==="Inside").length} inside range</summary>
      <p className="foot">Above and below refer to the range boundaries. Deviation uses the midpoint. Single estimates, floors and annual targets stay separate. Margin changes use percentage points.</p>
      <div className="scroll"><table><thead><tr>{["Quarter","Quarter outlook","Actual","vs. midpoint","YoY","Revenue","Status"].map(v=><th key={v}>{v}</th>)}</tr></thead>
        <tbody>{[...rows].reverse().map(x=><tr key={x.period} className={x===current?"periodSelected":""}>
          <td>{x.period}</td><td>{x.source?<Link url={x.source}>{x.lo==null?"Context":target(x)}</Link>:target(x)}</td>
          <td>{x.result?<Link url={x.deliverySource||x.result}>{fmt(x.actual)}</Link>:"Pending"}</td>
          <td>{gap(x)}</td><td>{yoy(x)}</td><td>{x.result?<Link url={x.result}>{money(x.revenue)}</Link>:"Pending"}</td><td>{status(x)}</td>
        </tr>)}</tbody></table></div>
    </details>
  </section>
}

export function Tracker({s,t,T,company}) {
  const c=s.cases[t]
  if(!c)return <section><h2>{t} has no paired track record</h2><p>Select one of the ten covered cases.</p><Chooser {...{s,t,T}}/></section>
  const rows=s.guidance[t]
  return <>
    <Chooser {...{s,t,T}}/>
    <div className="scopeLine">
      <h2>{c.name}</h2>
      <button className="text" onClick={()=>company(t)}>Open {t} brief</button>
    </div>
    <QuarterHistory key={t} ticker={t} rows={s.quarters[t]}/>
    <h2>Historical case study · {scope(c)}</h2>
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
