import {useEffect,useRef,useState,type FormEvent} from 'react';
import {createRoot} from 'react-dom/client';
import {ArrowRight,FileUp,Network as NetworkIcon} from 'lucide-react';
import {DemandHistory,Network,Review} from './Observation';
import {call,type Result,type Sample,type Scenario} from './api';
import './style.css';

const fields=[['initial_stock','Initial stock'],['horizon','Horizon (days)'],['disruption_start','Outage start day'],
  ['disruption_days','Outage length (days)'],['uplift_percent','Demand change (%)'],['budget','Spend cap']] as const;

function Workspace({sample}: {sample:Sample}) {
  const [scenario,setScenario]=useState(sample.scenario);
  const [saved,setSaved]=useState<{scenario:Scenario;result:Result}>();
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState('');
  const [sequence,setSequence]=useState(0);
  const input=useRef<HTMLInputElement>(null);
  async function simulate(event:FormEvent) {
    event.preventDefault();setBusy(true);setError('');
    try{setSaved({scenario,result:await call<Result>('simulate',scenario)});setSequence(value=>value+1);}
    catch(failure){setError((failure as Error).message);}
    finally{setBusy(false);}
  }
  return <main className="layout" id="main">
    <header className="head"><div className="label"><NetworkIcon size={15}/> Procurement resilience</div>
      <h1>Disruption simulator.</h1><p>Compare suppliers and recovery policies under a shared demand shock.</p></header>
    <div className="work-grid">
      <aside>
        <section className="sheet"><div className="section-head"><h2>Scenario</h2></div>
          <form onSubmit={simulate} className="scenario">
            <label>Item<select value={scenario.sku} onChange={event=>setScenario({...scenario,sku:event.target.value})}>
              {Object.entries(sample.skus).map(([key,name])=><option value={key} key={key}>{name}</option>)}</select></label>
            <div className="scenario-grid">{fields.map(([key,label])=><label key={key}>{label}<input type="number" required value={scenario[key]}
              step={key==='budget' ? '0.01':'1'} onChange={event=>setScenario({...scenario,[key]:Number(event.target.value)})}/></label>)}</div>
            <div className="actions"><button className="primary" disabled={busy}>{busy ? 'Running…':'Run simulation'} <ArrowRight size={14}/></button>
              <button className="outline" disabled={busy} type="button" onClick={()=>input.current?.click()}><FileUp size={15}/> Import JSON</button></div>
            <input ref={input} type="file" hidden accept=".json,application/json" aria-label="Import scenario JSON" onChange={async event=>{
              const file=event.target.files?.[0];event.target.value='';if(!file)return;
              try{if(file.size>8192)throw new Error();const next=JSON.parse(await file.text());
                if(!next || !Array.isArray(next.suppliers) || !Object.hasOwn(sample.skus,next.sku) ||
                  fields.some(([key])=>typeof next[key]!=='number') ||
                  next.suppliers.some((row:unknown)=>!row || typeof row!=='object' ||
                    typeof (row as Record<string,unknown>).name !== 'string' ||
                    typeof (row as Record<string,unknown>).risk_group !== 'string' ||
                    ['unit_cost','capacity','lead_days'].some(key=>typeof (row as Record<string,unknown>)[key]!=='number')))throw new Error();
                setScenario(next);setError('');
              }catch{setError('Use the sample scenario JSON as a template.');}
            }}/>
            <a className="download" href={'data:application/json,'+encodeURIComponent(JSON.stringify(sample.scenario,null,2))}
              download="supplychainsim-sample.json">Download sample scenario</a>
          </form>
        </section>
        <Network scenario={scenario}/>
        <DemandHistory sample={sample} sku={scenario.sku}/>
      </aside>
      <div className="results">
        {error&&<p className="message error" role="alert">{error}</p>}
        {busy&&<p className="message" role="status">Forecasting and checking procurement policies…</p>}
        {saved ? <Review key={sequence} result={saved.result} scenario={saved.scenario}/> :
          <section className="sheet empty"><NetworkIcon size={31}/><h2>Awaiting a simulation</h2><p>Run the sample scenario to see how the shared supplier outage affects fill rates, inventory and spend.</p></section>}
      </div>
    </div>
  </main>;
}

function App() {
  const [overview,setOverview]=useState(location.hash==='#overview');
  const [sample,setSample]=useState<Sample>();
  const [error,setError]=useState('');
  const [attempt,setAttempt]=useState(0);
  useEffect(()=>{const sync=()=>{setOverview(location.hash==='#overview');window.scrollTo(0,0);};
    window.addEventListener('hashchange',sync);return ()=>window.removeEventListener('hashchange',sync);},[]);
  useEffect(()=>{setError('');call<Sample>('sample').then(setSample).catch(failure=>setError((failure as Error).message));},[attempt]);
  return <><a className="skip" href="#main">Skip to content</a><nav><div className="layout nav">
    <a className="brand" href="#overview"><img src="/logo.svg" width={35} height={35} alt=""/>SupplyChainSim</a>
    <div className="links"><a href="#workspace" aria-current={!overview?'page':undefined}>Simulator</a><a href="#overview" aria-current={overview?'page':undefined}>Overview</a></div>
    <a className="api" href="/docs">API docs</a>
  </div></nav>{overview ? <main className="layout overview" id="main"><div><div className="label"><NetworkIcon size={15}/> Procurement resilience</div>
    <h1>Plan around a broken supply lane.</h1><p>Forecast measured retail demand, simulate shared-risk outages and validate procurement alternatives against budget and capacity.</p>
    <a className="primary" href="#workspace">Open simulator <ArrowRight size={14}/></a></div>
    <img src="/workspace.png" alt="SupplyChainSim showing a supplier outage and the results of a procurement policy comparison"/></main> :
    sample ? <Workspace sample={sample}/> : <main className="layout state" id="main">{error?<div role="alert">{error} <button className="outline" onClick={()=>setAttempt(attempt+1)}>Retry</button></div>:
      <p role="status">Loading the sample network and sales history…</p>}</main>}
    <footer className="layout"><span>SupplyChainSim</span><a href="https://doi.org/10.24432/C5BW33">UCI Online Retail</a></footer></>;
}

createRoot(document.getElementById('root')!).render(<App/>);
