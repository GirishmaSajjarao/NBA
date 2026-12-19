import React,{useState,useEffect} from "react"
import {createRoot} from "react-dom/client"
import {Layers,PanelLeft,Sun,Moon,LayoutDashboard,Database,Activity,ArrowUpRight,MessageSquare,RefreshCw} from "lucide-react"
import "./style.css"
type Version={workspace:string,version:number,dataset:string,model_id?:string,dataset_id:string,saved:string}
type Field={field:string,role:string,missing_pct:number,unique:number}
type Summary={name:string,profile:{quality:number,rows:number,missing:number,duplicates:number},fields:Field[],predictions:number,decisions:number,active:number,model:string,metric:string,test:number,actions:Record<string,number>,comparison:{model:string,score:number}[],history:{stage:string,at:string,status:string}[],agents:string[],qa:{suite:string,exit:number}[]}
async function request(path:string,v?:Version,question=""){
 const r=await fetch("/"+path,v?{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({workspace:v.workspace,version:v.version,question})}:{})
 if(!r.ok)throw Error("Could not load "+path+" ("+r.status+")")
 return r.json()
}
function Bars({data}:{data:Record<string,number>}){
 const max=Math.max(.001,...Object.values(data))
 return <>{Object.entries(data).map(([name,n])=><div key={name} className="bar" title={name+" · "+n}><span>{name}</span><b>{+n.toFixed(3)}</b><div><div style={{width:Math.max(0,n/max*100)+"%"}}/></div></div>)}</>
}
function Dashboard({v,all}:{v:Version,all:Version[]}){
 const [d,set]=useState<Summary>(),[error,fail]=useState(""),[filter,search]=useState(""),[page,move]=useState(0),[sort,order]=useState<keyof Field>("missing_pct"),[asc,flip]=useState(false),[reply,answer]=useState("")
 useEffect(()=>{request("overview",v).then(set).catch(e=>fail(e.message))},[v])
 if(error)return <p role="alert">{error}</p>
 if(!d)return <section aria-busy="true">Loading revision…</section>
 const fields=d.fields.filter(f=>(f.field+" "+f.role).toLowerCase().includes(filter.toLowerCase())).sort((a,b)=>(asc?1:-1)*String(a[sort]).localeCompare(String(b[sort]),undefined,{numeric:true}))
 const group=all.filter(x=>x.workspace===v.workspace)
 const stats={"Quality score":d.profile.quality+"%","Records":d.profile.rows.toLocaleString(),"Predictions":d.predictions,"Pending review":d.active}
 return <>
 <h1>{v.workspace}</h1><p>{d.name}　 /　Revision {v.version}　 /　{new Date(v.saved).toLocaleString()}</p>
 <div className="stats">{Object.entries(stats).map(([k,n])=><section key={k}><small>{k}</small><strong>{n}</strong></section>)}</div>
 <div className="grid" id="activity">
 <section><h2>Action distribution</h2><p>{d.decisions} suggestions · current run</p>{d.decisions?<Bars data={d.actions}/>:<p>Generate decisions in the studio to compare actions.</p>}</section>
 <section><h2>Model performance</h2>{d.model?<><p>{d.model} · holdout {d.metric} <b>{d.test.toFixed(3)}</b></p><details><summary>Compare validation scores</summary><Bars data={Object.fromEntries(d.comparison.map(x=>[x.model,x.score]))}/></details></>:<p>No active model in this revision.</p>}
 <hr/><p>{new Set(group.map(x=>x.dataset_id)).size} dataset(s) · {new Set(group.map(x=>x.model_id).filter(Boolean)).size} registered model(s)</p>
 <p>{d.agents.length} investigations · {d.qa.length} QA runs</p>{d.qa.slice(-3).map((a,i)=><small key={i}>{a.suite} · exit {a.exit} </small>)}</section></div>
 <section id="data"><div className="row"><h2>Field health</h2><input aria-label="Search fields" placeholder="Search fields and roles" onChange={e=>{search(e.target.value);move(0)}}/></div>
 <p>{d.profile.missing} missing cells · {d.profile.duplicates} duplicate rows</p>
 <table><thead><tr>{(["field","role","unique","missing_pct"] as const).map(k=><th key={k}><button onClick={()=>{order(k);flip(!asc)}}>{k==="missing_pct"?"Missing %":k}{sort===k?(asc?" ↑":" ↓"):""}</button></th>)}</tr></thead>
 <tbody>{fields.slice(page*6,page*6+6).map(f=><tr key={f.field}><td>{f.field}</td><td><em>{f.role}</em></td><td>{f.unique}</td><td>{f.missing_pct}%</td></tr>)}</tbody></table>
 <div className="row"><p>{fields.length} fields</p><div><button disabled={!page} onClick={()=>move(page-1)}>Previous</button><button disabled={(page+1)*6>=fields.length} onClick={()=>move(page+1)}>Next</button></div></div></section>
 <section id="ask"><h2>Ask this revision</h2><form onSubmit={async e=>{e.preventDefault();const q=String(new FormData(e.currentTarget).get("q"));answer("Searching…");try{answer((await request("ask",v,q)).answer)}catch{answer("Request failed")}}}><input required maxLength={500} name="q" aria-label="Question" placeholder="Which columns have missing values?"/><button>Ask</button></form><pre aria-live="polite">{reply}</pre></section>
 <section><h2>Processing history</h2>{d.history.slice(-10).reverse().map((h,i)=><p key={i}>{h.stage} · {h.status} · {h.at}</p>)}</section></>
}
import {Studio} from "./Studio"
createRoot(document.getElementById("root")!).render(<Studio Dashboard={Dashboard}/>)
