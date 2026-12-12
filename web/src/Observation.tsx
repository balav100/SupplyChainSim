import {useState} from 'react';
import {CheckCircle, Warehouse} from 'lucide-react';
import {percent,whole,type Result,type Scenario,type Sample} from './api';

export function Network({scenario}: {scenario:Scenario}) {
  return <section className="sheet network"><div className="section-head"><h2>Supplier network</h2><span>Simulated inputs</span></div>
    <div className="lanes">{scenario.suppliers.map((supplier,index) =>
      <div className="lane" key={supplier.name}><div><strong>{supplier.name}</strong><span>{supplier.risk_group}{index===0 ? ' · Primary' : ''}</span></div>
        <b>{supplier.capacity}/day</b><small>{supplier.lead_days}d · {supplier.unit_cost.toFixed(2)}/unit</small></div>)}
    </div><div className="warehouse"><Warehouse size={17}/> Fulfillment inventory</div>
  </section>;
}

export function DemandHistory({sample,sku}: {sample:Sample;sku:string}) {
  const values=sample.history.map(row=>Number(row[sku]));
  const maximum=Math.max(...values,1);
  return <section className="sheet history"><div className="section-head"><h2>Recorded demand</h2><span>Last 28 days</span></div>
    <div className="historical-bars" aria-label="Daily purchased units in the UCI Online Retail records">
      {values.map((amount,index)=><div key={index} style={{height:`${Math.max(2,amount/maximum*77)}px`}}
        title={`${String(sample.history[index].date)}: ${amount} units`}/>)}
    </div><p>Daily units for {sku} · UCI Online Retail</p></section>;
}

export function Review({result,scenario}: {result:Result;scenario:Scenario}) {
  const [chosen,setChosen]=useState(result.recommendation);
  const policy=result.alternatives.find(item=>item.policy===chosen) ?? result.alternatives[0];
  const maximum=Math.max(...policy.representative.steps.map(day=>day.demand),1);

  function download() {
    const href=URL.createObjectURL(new Blob([JSON.stringify({scenario,result},null,2)],{type:'application/json'}));
    const anchor=document.createElement('a');anchor.href=href;anchor.download='supplychainsim-results.json';anchor.click();
    window.setTimeout(()=>URL.revokeObjectURL(href),1000);
  }

  return <>
    <section className="recommended"><div><span>Recommended policy</span><h2>{result.recommendation}</h2>
      <p>Lowest mean shortage among the simulated policies. Spend stayed within the budget in all 60 trials.</p></div><button className="outline" onClick={download}>Export comparison</button></section>
    <section className="sheet"><div className="section-head"><h2>Policy comparison</h2><span>60 shared demand draws</span></div>
      <div className="table-scroll"><table><thead><tr><th>Procurement policy</th><th>Fill</th><th>Mean shortfall</th><th>90th percentile</th><th>Mean spend</th></tr></thead>
        <tbody>{result.alternatives.map(row=><tr key={row.policy} className={chosen===row.policy ? 'active':''}>
          <th scope="row"><button onClick={()=>setChosen(row.policy)} aria-pressed={chosen===row.policy}>{row.policy}</button></th>
          <td>{percent.format(row.mean_fill)}</td><td>{whole.format(row.mean_shortage)}</td><td>{whole.format(row.p90_shortage)}</td><td>{whole.format(row.mean_cost)}</td></tr>)}</tbody></table></div>
    </section>
    <section className="sheet"><div className="section-head"><h2>Representative fulfillment</h2><span>{policy.policy} · median shortage path</span></div>
      <div className="trial-bars" aria-label="Served and unmet demands from the representative trial">
        {policy.representative.steps.map(day=><div className="trial-day" key={day.day} title={`Day ${day.day}: ${day.served} served, ${day.shortage} missed`}>
          <div className="stack" style={{height:`${Math.max(2,day.demand/maximum*105)}px`,
            background:`linear-gradient(to top,#2c647d 0 ${day.served/Math.max(1,day.demand)*100}%,#d46a31 0 100%)`}}/>
          {day.day%5===0 && <small>{day.day}</small>}</div>)}
      </div>
      <div className="legend"><span><i/> Fulfilled</span><span><i/> Unmet</span></div>
      <details><summary>Daily stock flow and orders</summary><div className="table-scroll"><table><thead><tr><th>Day</th><th>Delivered</th><th>Served</th><th>Missed</th><th>Closing stock</th><th>Order quantities</th></tr></thead>
        <tbody>{policy.representative.steps.map(day=><tr key={day.day}><th scope="row">{day.day}</th><td>{day.delivered}</td><td>{day.served}</td><td>{day.shortage}</td>
          <td>{day.stock}</td><td>{day.orders.map(order=>`${scenario.suppliers[order.supplier].name} × ${order.quantity}`).join(', ') || '—'}</td></tr>)}</tbody></table></div></details>
    </section>
    <section className="sheet"><div className="section-head"><h2>Decision trace</h2><CheckCircle size={18}/></div>
      <ul className="trace">{result.trace.map(row=><li key={row.stage}><strong>{row.stage}</strong><span>{row.detail}</span></li>)}</ul>
      <p className="note">Forecast validation MAE {result.evaluation.model_mae.toFixed(1)} units versus weekly seasonal naive {result.evaluation.seasonal_mae.toFixed(1)} units. Disrupted risk group: {result.risk.risk_group}.</p>
    </section>
  </>;
}
