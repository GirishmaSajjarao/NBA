import React,{useState} from "react"
import {Play,CheckCircle2,FileText,ArrowRight,ShieldCheck} from "lucide-react"
import "./guide.css"
const help=[
 "Review the inferred schema and identify the forecast target.",
 "Fill missing numeric inputs for exploration. Original training rows are preserved.",
 "Extract weighted phrases from claim notes and inspect document counts.",
 "Compare models and three Optuna trials. Hold out entire claims to avoid entity leakage.",
 "Inspect the validation winner and holdout score below before activating this candidate.",
 "Index a synthetic procedure and retrieve the coverage verification passage.",
 "Run the supervisor with a coverage verification question. Inspect the executed tools.",
 "Approve two synthetic options for delayed claims. Request records costs 5 units and review coding costs 8. Both use a benefit of 30 and budget of 12. These are demonstration inputs.",
 "Calculate original-field SHAP contributions for a selected recommendation.",
 "Inspect the evidence and choose your decision. No action is sent to a payer.",
 "Run the labeled benchmark and output checks. Download the results below."
]
const labels=["","Clean preview","Extract keywords","Approve training","Activate winner","Index procedure","Run supervisor","Approve and rank","Explain decision","Save human review","Evaluate and report"]
function numeric(n:any){return typeof n==="number"?String(+n.toFixed(4)):"Unavailable"}
export function Start({onStart,disabled}:any){
 return <button className="demoStart" disabled={disabled} onClick={onStart}><Play size={15} fill="currentColor"/>Start Demo</button>
}
export function Guide({s,step,download,showDetail,Data}:any){
 const n=s.demo.length,final=n===s.stages.length,last=s.demo[n-1]
 return <section className="guide"><small>INTERVIEW WALKTHROUGH / SYNTHETIC CLAIMS</small>
 <h2>Healthcare revenue cycle</h2><p>{n} of {s.stages.length} stages complete</p>
 <div className="steps">{s.stages.map((name:string,i:number)=><span key={i} className={i<n?"done":i===n?"now":""}>{i<n?"\u2713 ":i+1+" "}{name}</span>)}</div>
 {!final?<><h3>{s.stages[n]}</h3><p>{help[n]}</p>
 <form onSubmit={e=>{e.preventDefault();step(s.stages[n],Object.fromEntries(new FormData(e.currentTarget)))}}>
 {n===9&&<><label>Decision<select required name="review" defaultValue=""><option value="" disabled>Choose review</option><option>Approve</option><option>Reject</option></select></label><input name="comment" placeholder="Reviewer note"/></>}
 <button className="primary">{labels[n]} <ArrowRight size={16}/></button></form></>:<><h3>Walkthrough complete</h3><p>Review validation results and failures before using a model. These are synthetic records.</p>{["pdf","csv","json","xlsx","zip"].map(k=><button key={k} onClick={()=>download(k)}>{k==="zip"?"Project ZIP":"QA "+k.toUpperCase()}</button>)}</>}
 {n>=8&&<button onClick={()=>showDetail(s.demo_row)}>Inspect recommendation</button>}
 <h3><CheckCircle2 size={16}/> {last.stage}</h3>
 {last.stage==="AutoML"?<><p>{last.result.winner} / Holdout macro F1 {numeric(last.result.test_macro_F1)}</p><Data x={last.result.trials}/></>:last.stage==="Evaluation"?<><p>{last.result.passed} of {last.result.total} separate smoke checks passed. The table shows the frozen 108-query evaluation.</p><Data x={last.result.scores}/><details><summary>Inspect checks</summary><Data x={last.result.cases}/></details></>:<Data x={last.result}/>}
 <details><summary>Completed stage history</summary>{s.demo.slice(0,-1).map((e:any)=><details key={e.stage}><summary>{e.stage}</summary><Data x={e.result}/></details>)}</details></section>
}
export function Decision({x,Shap,Data,calculate}:any){
 const r=x.record,options=r.eligibility||[],chosen=options.find((a:any)=>a.eligible&&a.name===r.recommended_action)
 return <section className="dossier" id="dossier"><small>{r.record_id} / {x.workflow}</small><h2>{r.recommended_action}</h2>
 <p>{r.rationale}</p>
 <div className="facts">{Object.entries({"Outcome":r.predicted_outcome||"No model","Model probability":numeric(r.ml_confidence),"Scenario utility":numeric(chosen?.scenario_utility),"Review":x.review?.status||(r.requires_human_review?"Pending":"Optional")}).map(([k,v]:any)=><div key={k}><small>{k}</small><b>{v}</b></div>)}</div>
 <p>{r.next_step}</p><h3>Observed state</h3><Data x={[r.current_state]}/>
 <h3>Text evidence</h3><p>{r.supporting_keywords?.join(" / ")||"No matching text features"}</p>
 <h3>Ranked options and restrictions</h3>
 {options.length?<Data x={options.map((a:any,index:number)=>({rank:a.eligible?index+1:"Excluded",action:a.name,eligibility:a.reason,forecast:a.required_label,restriction:a.requirement?a.requirement+" = "+a.equals:"None",budget:numeric(a.budget),order:a.priority,observations:a.support,historical_rate:numeric(a.rate),cost:numeric(a.cost),benefit:numeric(a.benefit),utility:numeric(a.scenario_utility),basis:a.basis}))}/>:<p>No authorized options in this workflow.</p>}
 <p>Utility uses observed rate times specified benefit minus cost. Rates describe historical associations. Similarity is a separate measure.</p>
 <h3>Training examples</h3><Data x={x.history.map((h:any)=>({index:h.index,similarity:numeric(h.similarity),observed:h.observed,...h.features}))}/>
 <h3><FileText size={16}/> Current policy evidence</h3>{x.policy.length?x.policy.map((p:any)=><article key={p.source}><b>{p.source}</b><p>{p.excerpt}</p><small>Rank fusion {numeric(p.score)}</small></article>):<p>No matching document in this revision. Retrieval does not authorize an intervention.</p>}
 {x.shap?<Shap x={x.shap}/>:x.has_model?<button className="primary" onClick={calculate}>Compute SHAP for this record</button>:<p>No model contributions available.</p>}
 <details><summary>Full decision and review</summary><Data x={{record:r,review:x.review}}/></details></section>
}
export function Supervisor({s,plan,health,check}:any){
 const [external,allow]=useState(false)
 return <section><h2><ShieldCheck size={18}/> Bounded supervisor</h2>
 <p>Read-only tools with up to five planning turns. Training, activation and policy approvals stay under your control.</p>
 <button onClick={check}>Check Gemini health</button>
 <p>{s.provider_available?"Gemini credential configured":"Local mode. Gemini credential unavailable"}</p>
 {health&&<p role="status">{health.healthy?"Gemini responded":health.reason||"Health check unsuccessful"}</p>}
 <form onSubmit={e=>{e.preventDefault();const f=new FormData(e.currentTarget);plan({question:f.get("question"),record:Number(f.get("record")||0),consent:external});allow(false)}}>
 <label>Analysis request<input name="question" required maxLength={500} placeholder="Explain this recommendation"/></label>
 {s.records.length>0&&<label>Record<select name="record">{s.records.map((r:any,i:number)=><option key={i} value={i}>{r.record_id}</option>)}</select></label>}
 {s.provider_available&&<label><input type="checkbox" checked={external} onChange={e=>allow(e.target.checked)}/> I permit sending this question, summaries, forecast labels, decision evidence and relevant document excerpts to Gemini for this request.</label>}
 <button className="primary">Run analysis</button></form></section>
}
