import {Importer,Scope,Store} from "./Tables"
import {Login,Identity,BrandMark} from "./Auth"
import React,{useState,useEffect,useRef} from "react"
import {Layers,Sun,Moon,PanelLeft,ArrowRight,Search,LogOut,RefreshCw,ChevronRight} from "lucide-react"
import "./studio.css"
import {Guide,Start,Decision,Supervisor} from "./Guide"

const pages=["Overview","Datasets","Task discovery","Data quality","Exploration","Features","Language","Knowledge","AutoML","Models","Explain","Agents","Actions","Simulator","Review","Copilot","Monitoring","Evaluation","Reports"]
const groups:any={0:"Workspace",2:"Understand",8:"Model",11:"Decide",16:"Operate"}
const val=(v:any)=>v==null?"-":typeof v==="object"?JSON.stringify(v):typeof v==="number"?String(+v.toFixed(5)):String(v)
export function Grid({rows=[]}:{rows?:any[]}){
 if(!rows?.length)return <p>No entries in this revision.</p>
 const cols=Object.keys(rows[0])
 return <div className="scroll"><table><thead><tr>{cols.map(k=><th key={k}>{k.replaceAll("_"," ")}</th>)}</tr></thead><tbody>{rows.map((r,i)=><tr key={i}>{cols.map(k=><td key={k}>{val(r[k])}</td>)}</tr>)}</tbody></table></div>
}
function TaskRows({tasks=[],onTrain}:any){
 return <div className="taskRows">{tasks.map((task:any)=><article className="taskRow" key={task.task_id}>
  <div><h3>{task.name}</h3><p>{task.objective} · {task.status} · suitability {task.suitability}</p><p>{task.reason}</p></div>
  <details><summary>Evidence and blockers</summary><Data x={{evidence:task.evidence,blockers:task.blockers,task_family:task.task_family}}/></details>
  {task.trainable&&task.suggested_config?<button className="primary" onClick={()=>onTrain(task)}>Train this task</button>:<small>Training unavailable until the required evidence exists.</small>}
 </article>)}</div>
}
function Data({x}:{x:any}){
 if(Array.isArray(x)&&x.length&&typeof x[0]==="object"&&x[0])return <Grid rows={x}/>
 return <pre>{JSON.stringify(x,null,2)}</pre>
}
function StageOutputs({artifacts=[],download}:any){
 const rows=Object.entries(artifacts).reverse() as any[]
 if(!rows.length)return null
 return <Box title="Saved workflow outputs"><p>These outputs are persisted with the selected revision and can be downloaded or reused after refresh.</p>{rows.map(([stage,value]:any)=><div className="stageOutput" key={stage}><b>{stage}</b><small>{value.status} · {value.at}</small><button onClick={()=>download(stage)}>Download JSON</button></div>)}</Box>
}
async function api(path:string,payload?:any,blob=false){
 const form=payload instanceof FormData
 const res=await fetch("/"+path,payload===undefined?{}:{method:"POST",headers:form?{}:{"Content-Type":"application/json"},body:form?payload:JSON.stringify(payload)})
 if(!res.ok){const x=await res.json().catch(()=>({detail:"Service unavailable. Check the server log."}));throw Error(Array.isArray(x.detail)?x.detail.map((v:any)=>v.msg).join(" · "):x.detail)}
 return blob?res.blob():res.json()
}
function Select({label,name,items,initial="",optional=false,onChange}:any){
 return <label>{label}<select name={name} defaultValue={initial} onChange={e=>onChange?.(e.target.value)}>{optional&&<option value="">None</option>}{items.map((v:any)=><option key={v} value={v}>{v}</option>)}</select></label>
}
function Box({title,children}:any){return <section><h2>{title}</h2>{children}</section>}
function Fields({submit,children,button}:any){return <form onSubmit={e=>{e.preventDefault();submit(new FormData(e.currentTarget))}}>{children}<button className="primary">{button}</button></form>}
function Diagnostics({x}:any){
 return <Box title="Holdout diagnostics"><h3>Calibration</h3>{x.calibration.length>0&&<svg viewBox="0 0 340 260" width="100%" style={{maxWidth:520}} aria-label="Reliability diagram"><path d="M45 10 V220 H300 M45 220 L300 10" stroke="currentColor" fill="none"/><text x="100" y="248" fill="currentColor">Mean confidence</text><text transform="translate(24 176) rotate(-90)" fill="currentColor">Accuracy</text>{x.calibration.map((p:any,i:number)=><circle key={i} cx={45+p.confidence*255} cy={220-p.accuracy*210} r={5} fill="#765cee"><title>{val(p)}</title></circle>)}</svg>}<Grid rows={x.calibration}/><h3>Permutation importance</h3><Data x={x.importance}/><h3>Partial dependence · {x.output}</h3><Grid rows={x.partial_dependence}/><h3>Learning curve · independent rows only</h3><Grid rows={x.learning_curve}/><h3>Errors</h3><Grid rows={x.errors}/></Box>
}
function Shap({x}:any){
 let position=x.baseline
 const max=Math.max(...x.points.flat().map(Math.abs),.00001)
 const bound=Math.max(1,Math.abs(x.baseline)+x.local.reduce((a:number,b:number)=>a+Math.abs(b),0))
 return <Box title="Permutation SHAP"><p>Output {x.label} · baseline {val(x.baseline)} · {val(x.score)} · sample {x.sample}. Associations only.</p>
 <Grid rows={x.fields.map((field:string,i:number)=>({field,local:x.local[i],mean_absolute:x.mean_absolute[i]}))}/>
 <h3>Waterfall</h3>{x.fields.map((f:string,i:number)=>{const before=position;position+=x.local[i];return <div className="bar" key={f}>{f}?{val(x.local[i])}<div><div style={{background:x.local[i]>0?"#5367ef":"#df7051",width:Math.abs(x.local[i])*50/bound+"%",marginLeft:50+Math.min(before,position)*50/bound+"%"}}/></div></div>})}
 <h3>Contribution distribution</h3>{x.fields.map((f:string,i:number)=><div key={f}>{f}<div className="swarm">{x.points.map((row:number[],j:number)=><i key={j} title={val(row[i])} style={{left:50+row[i]*47/max+"%",top:(j*7)%24,background:row[i]<0?"#df7051":"#5367ef"}}/>)}</div></div>)}</Box>
}
export function Studio({Dashboard}:any){
 const [user,login]=useState<any>(),[page,go]=useState("Overview"),[all,setAll]=useState<any[]>([]),[v,choose]=useState<any>(),[s,set]=useState<any>(),[samples,list]=useState<string[]>([])
 const [error,fail]=useState(""),[busy,wait]=useState(""),[dark,theme]=useState(localStorage.theme==="dark"),[mini,collapse]=useState(false),[filter,search]=useState(""),[result,show]=useState<any>(),[record,select]=useState(0),[job,track]=useState(""),[query,find]=useState(""),[mobile,menu]=useState(false)
 const [guide,setGuide]=useState(false),[detail,inspect]=useState<any>(),[health,setHealth]=useState<any>()
 const [options,policies]=useState<any[]>([]),[offset,move]=useState(0)
 const q=v&&{workspace:v.workspace,version:v.version}
 const fields=s?.fields.map((f:any)=>f.field)||[], m=s?.model
 const versions=all.filter(a=>a.workspace===v?.workspace)
 function navigate(p:string){setGuide(false);inspect(null);go(p);show(null);fail("");menu(false);search("");window.scrollTo(0,0)}
 async function perform(label:string,fn:Function){wait(label);fail("");try{await fn()}catch(e:any){fail(e.message)}finally{wait("")}}
 async function load(id?:number){
    const versions=await api("versions"),chosen=versions.find((x:any)=>x.version===id)||versions[0]
    const state=chosen&&await api("project",chosen)
    inspect(null);setAll(versions);choose(chosen);set(state);policies(state?.policies||[]);show(null);select(0);move(0)
    if(!chosen){setGuide(false);go("Datasets")}
 }
 useEffect(()=>{api("me").then(login).catch(()=>login(null))},[])
 useEffect(()=>{if(user)perform("Opening workspace",async()=>{list(await api("samples"));await load()})},[user])
 useEffect(()=>{if(user&&v)find(localStorage.getItem(user.id+"-"+v.workspace+"-filter")||"")},[v?.workspace])
 function focusDecision(index:number){
    perform("Retrieving decision evidence",async()=>{
      const data=await api("dossier?index="+index,q);inspect(data);select(index);show(null)
      setTimeout(()=>document.getElementById("dossier")?.scrollIntoView({block:"start"}),100)
    })
 }
 function launch(){perform("Discovering synthetic claims",async()=>{
    const id=await api("guided/start",{});await load(id.version);go("Overview");setGuide(true);menu(false);window.scrollTo(0,0)
 })}
 function advance(stage:string,inputs:any){perform(stage+" in progress",async()=>{
    const a=await api("guided/step",{...q,stage,approved:true,...inputs})
    await load(a.version);window.scrollTo(0,0)
 })}
 function run(op:string,args:any={},next?:string){
    perform("Running "+op,async()=>{
        const response=await api("run",{...q,op,...args})
        if(response.version){await load(response.version);if(response.artifact)show(response);if(next)navigate(next)}
        else show(response)
    })
 }
 function upload(path:string,f:FormData){
    perform("Processing file",async()=>{
      if(path!=="import"){f.set("workspace",v.workspace);f.set("version",v.version)}
      if(!(f.get("file") as File)?.name)f.delete("file")
      const a=await api(path,f);await load(a.version)
      if(path==="import")navigate("Overview")
    })
 }
 function train(f:FormData){
    const data:any=Object.fromEntries(f)
    perform("Training · validation and candidate comparison",async()=>{
        const objective={...data,features:f.getAll("feature"),families:f.getAll("family"),entity:data.entity||null,time:data.time||null,bins:f.has("bins"),frequency:f.has("frequency")}
        delete objective.feature;delete objective.family
        const {id}=await api("train",{...q,approved:true,objective});track(id)
        try{for(let i=0;i<400;i++){
            await new Promise(r=>setTimeout(r,1200))
            const j=await api("job/"+id,{})
            if(j.stage)wait("Training "+j.stage+" - "+Math.floor(j.progress*100)+"% of candidate search");if(j.version)await load(j.version)
            if(j.state==="ready"){navigate("Models");return}
            if(j.state==="failed"||j.state==="cancelled")throw Error(j.error||j.state)
        }throw Error("Polling ended. Refresh revisions to check status.")}finally{track("")}
    })
 }
 function trainTask(task:any){
    const cfg={...task.suggested_config,features:task.suggested_config.features||[],families:[],bins:false,frequency:false,trials:3,trees:100}
    if(cfg.objective==="Anomaly detection"||cfg.objective==="Clustering"){
      perform("Training "+task.name,async()=>{const result=await api("train-task",{...q,task_id:task.task_id,approved:true});await load(result.version);navigate("Task discovery")})
      return
    }
    perform("Training recommended task",async()=>{
      const {id}=await api("train",{...q,approved:true,objective:cfg});track(id)
      try{for(let i=0;i<400;i++){
        await new Promise(r=>setTimeout(r,1200));const j=await api("job/"+id,{})
        if(j.stage)wait("Training "+j.stage+" - "+Math.floor(j.progress*100)+"% of candidate search");if(j.version)await load(j.version)
        if(j.state==="ready"){navigate("Models");return}
        if(j.state==="failed"||j.state==="cancelled")throw Error(j.error||j.state)
      }throw Error("Polling ended. Refresh revisions to check status.")}finally{track("")}
    })
 }
 function download(kind:string){perform("Preparing download",async()=>{
    const blob=await api("report?kind="+kind,q,true);const a=document.createElement("a");a.href=URL.createObjectURL(blob);const ext=kind==="raw"||kind==="cleaned"?"csv":kind;a.download="nextgen-"+v.version+"."+ext;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000)
 })}
 function downloadArtifact(stage:string){perform("Preparing "+stage+" output",async()=>{
   const blob=await api("report?kind=artifact&stage="+encodeURIComponent(stage),q,true);const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="nextgen-"+stage+"-"+v.version+".json";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000)
 })}
 if(user===undefined)return <p>Opening...</p>
 if(!user)return <Login enter={login} api={api}/>
 const current=s?.records[record]
 const filtered=(s?.records||[]).map((r:any,i:number)=>({...r,i})).filter((r:any)=>JSON.stringify(r).toLowerCase().includes(query.toLowerCase()))
 const pick=<label>Record<select value={record} onChange={e=>{select(+e.target.value);inspect(null);show(null)}}>{s?.records.map((r:any,i:number)=><option key={i} value={i}>{r.record_id}</option>)}</select></label>
 const queue=<Box title="Decision queue"><input aria-label="Filter decisions" placeholder="Search ID, forecast or action" value={query} onChange={e=>{find(e.target.value);move(0);localStorage.setItem(user.id+"-"+v.workspace+"-filter",e.target.value)}}/>
 <p>{filtered.length} matches · select a row to inspect evidence</p>{filtered.slice(offset,offset+10).map((r:any)=><button className={"decision "+(r.i===record?"chosen":"")} key={r.i} onClick={()=>{focusDecision(r.i)}}><b>{r.record_id}</b><span>{r.recommended_action}</span><small>{r.ml_predicted_action}</small></button>)}
 <button disabled={!offset} onClick={()=>move(offset-10)}>Previous</button><button disabled={offset+10>=filtered.length} onClick={()=>move(offset+10)}>Next</button></Box>
 return <div className={"studio "+(dark?"dark ":"")+(mini?"mini ":"")+(mobile?"open":"")}>
 <aside><h2><BrandMark/><span>NEXTGEN AI 4.0</span></h2>
 <input aria-label="Search navigation" placeholder="Find a tool" value={filter} onChange={e=>search(e.target.value)}/>
 {pages.map((p,i)=>p.toLowerCase().includes(filter.toLowerCase())&&<React.Fragment key={p}>{groups[i]&&!filter&&<small>{groups[i]}</small>}<button title={p} aria-current={page===p?"page":undefined} onClick={()=>navigate(p)}><b>{String(i+1).padStart(2,"0")}</b><span>{p}</span></button></React.Fragment>)}</aside>
 <main><header><button aria-label="Menu" onClick={()=>window.innerWidth<901?menu(!mobile):collapse(!mini)}><PanelLeft/></button>
 <select disabled={!!busy} aria-label="Workspace revision" value={v?.version||""} onChange={e=>{setGuide(false);perform("Opening revision",()=>load(+e.target.value))}}>{all.map(x=><option value={x.version} key={x.version}>{x.workspace} / v{x.version} · {x.dataset}</option>)}</select>
 <Start onStart={launch} disabled={!!busy}/><button aria-label="Refresh" onClick={()=>{setGuide(false);perform("Refreshing",()=>load())}}><RefreshCw/></button><button aria-label="Theme" onClick={()=>{localStorage.theme=dark?"light":"dark";theme(!dark)}}>{dark?<Sun/>:<Moon/>}</button>
 <button aria-label="Sign out" title={user.name} onClick={async()=>{await api("auth/logout",{});location.reload()}}><LogOut/></button></header>
 <Identity user={user} api={api}/><p className="crumb">{user.name} / {v?.workspace||"Projects"} / {page}</p>
 <Scope s={s}/>{s&&<StageOutputs artifacts={s.artifacts} download={downloadArtifact}/>} {page!=="Overview"&&<h1>{page}</h1>}
 {busy&&<div role="status">{busy} <progress/>{job&&<button onClick={()=>api("job/"+job+"?cancel=true",{})}>Cancel training</button>}</div>}
 {error&&<p role="alert">{error}</p>}
 <fieldset disabled={!!busy} key={page+"-"+v?.version}>
 {s?.demo?.length>0&&!guide&&<button onClick={()=>{go("Overview");setGuide(true)}}>Resume guided demo</button>}
 {s&&guide&&<Guide s={s} step={advance} download={download} showDetail={focusDecision} Data={Data}/>}
 {page==="Datasets"&&<><Importer samples={samples} workspace={v?.workspace} example={(f:FormData)=>upload("import",f)} open={async(id:number)=>{await load(id);navigate("Overview")}}/><Grid rows={all.slice(0,40)}/></>}
 {!s&&page!=="Datasets"&&!busy&&<button onClick={()=>navigate("Datasets")}>Import a dataset to begin</button>}
 {s&&<>
 {page==="Overview"&&!guide&&<Dashboard v={v} all={all}/>}
 {s.source_table&&["Datasets","Actions","Review"].includes(page)&&<Store s={s} q={q} Grid={Grid}/>}
 {page==="Datasets"&&<Box title="Preview"><Grid rows={s.preview}/></Box>}
 {page==="Task discovery"&&<><Box title="Dataset-suitable tasks"><p>Recommendations are derived from the uploaded schema, target candidates, row counts and temporal evidence. A recommendation is a suitability signal, not a trained model or business guarantee.</p><TaskRows tasks={s.tasks||[]} onTrain={trainTask}/><button onClick={()=>download("tasks")}>Download task assessment</button></Box><Box title="How to continue"><p>Train a recommended task to create a real candidate model, then review and activate it before predictions and Next Best Action.</p><button className="primary" onClick={()=>navigate("AutoML")}>Configure a task manually</button></Box></>}
 {page==="Data quality"&&<><div className="grid"><Box title="Original"><Data x={s.original}/></Box><Box title="Exploratory view"><Data x={s.quality}/></Box></div><Box title="Clean exploratory data"><p>Training always uses original rows with fold-specific transformations.</p><button onClick={()=>download("raw")}>Download original CSV</button><button onClick={()=>download("cleaned")}>Download current cleaned CSV</button><Fields submit={(f:FormData)=>run("clean",{method:f.get("method"),outlier:f.get("outlier"),clip:f.has("clip"),case:f.has("case"),empty:!f.has("keepEmpty"),value:f.get("value"),approved:f.has("dup")})} button="Apply cleaning"><Select label="Imputation" name="method" items={["Leave","Mean","Median","Mode","Constant","KNN"]}/><Select label="Outlier rule" name="outlier" items={["IQR","Z-score","MAD"]}/><label>Constant value<input name="value" defaultValue="0"/></label><label><input type="checkbox" name="clip"/> Clip numeric outliers</label><label><input type="checkbox" name="case"/> Case-fold categories</label><label><input type="checkbox" name="keepEmpty"/> Keep all-empty columns</label><label><input type="checkbox" name="dup"/> Remove duplicate rows</label></Fields><button onClick={()=>run("reset")}>Restore original</button></Box><Grid rows={s.fields}/></>}
 {page==="Exploration"&&<><Box title="Distribution summary"><Grid rows={s.summary}/></Box><Box title="Correlation"><div className="scroll"><table><tbody>{Object.entries(s.correlation).map(([field,row]:any)=><tr key={field}><th>{field}</th>{Object.entries(row).map(([key,n]:any)=><td key={key} title={key} style={{background:"rgba("+(n>0?"90,88,230,":"255,119,90,")+Math.abs(n)*.5+")"}}>{key} {val(n)}</td>)}</tr>)}</tbody></table></div></Box><Box title="Randomized experiment"><p>Use only independently randomized assignment with complete outcomes. Try randomized.csv.</p><Fields submit={(f:FormData)=>run("effect",{...Object.fromEntries(f),approved:true})} button="Estimate difference in means"><Select label="Assignment" name="text" items={fields} initial="treatment"/><Select label="Outcome" name="source" items={fields} initial="outcome"/><label><input type="checkbox" required/> I confirm randomized assignment</label></Fields></Box></>}
 {page==="Features"&&<Box title="Schema and transformations"><Grid rows={s.fields}/><p>Reassigning a role resets dependent models in the new revision.</p><Fields submit={(f:FormData)=>run("roles",Object.fromEntries(f))} button="Confirm role"><Select label="Column" name="text" items={fields}/><Select label="Role" name="method" items={["numeric","category","text","boolean","date","datetime","identifier","ignore"]}/></Fields></Box>}
 {page==="Language"&&<Box title="Text intelligence"><Fields submit={(f:FormData)=>run("nlp",Object.fromEntries(f))} button="Extract terms"><Select label="Text field" items={fields} name="text" initial={s.texts[0]}/></Fields><Fields submit={(f:FormData)=>run("entities",Object.fromEntries(f))} button="Extract named entities"><Select label="English text" items={fields} name="text" initial={s.texts[0]}/></Fields><button onClick={()=>run("cluster")}>Cluster indexed passages</button><p>Build the index in Knowledge. Train intent models with labeled text in AutoML.</p></Box>}
 {page==="Knowledge"&&<><Box title="Documents"><Fields submit={(f:FormData)=>upload("document",f)} button="Index document"><input required type="file" name="file" accept=".txt,.pdf,.docx"/><label>Chunk length<input type="number" name="size" defaultValue={960}/></label><label>Overlap<input type="number" name="overlap" defaultValue={160}/></label></Fields>
 {s.documents.map((d:any)=><p key={d.name}>{d.name} · v{d.version} · {d.chunks} chunks <button onClick={()=>run("delete",{text:d.name})}>Remove from new revision</button></p>)}
 <button onClick={()=>run("index")}>Build lexical index</button><button onClick={()=>run("index",{semantic:true})}>Build MiniLM index</button></Box>
 <Box title="Evidence search"><Fields submit={(f:FormData)=>run("search",{...Object.fromEntries(f),rerank:f.has("rerank")})} button="Search evidence"><input name="text" placeholder="Question" required/><input name="source" placeholder="Filter source"/><Select label="Method" name="method" items={["hybrid","tfidf","bm25",...(s.semantic?["semantic"]:[])]}/><label><input type="checkbox" name="rerank"/> Rerank by term coverage</label></Fields></Box></>}
 {page==="AutoML"&&<><Box title="Target candidates"><Grid rows={s.targets}/></Box><Box title="Training configuration"><Fields submit={train} button="Approve and train candidate">
 <Select label="Objective" name="objective" items={["Classification","Regression","Historical action","Next event"]}/><Select label="Target" name="target" items={fields} initial={fields.includes("outcome")?"outcome":s.targets[0]?.field}/><Select label="Group" name="entity" items={fields} optional initial={fields.includes("entity_id")?"entity_id":""}/><Select label="Observation time" name="time" items={fields} optional/>
 <p>Confirm only inputs known at prediction time. Time takes precedence over grouping.</p>
 {s.fields.filter((a:any)=>["numeric","category","boolean","text","date","datetime"].includes(a.role)).map((a:any)=><label key={a.field}><input type="checkbox" name="feature" value={a.field}/> {a.field}</label>)}
 <label><input type="checkbox" name="frequency"/> Frequency encoding</label><label><input type="checkbox" name="bins"/> Quantile bins</label>
 <label>Optuna trials<input name="trials" type="number" defaultValue={3} min={0} max={30}/></label><label>Maximum trees<input name="trees" type="number" step={10} defaultValue={100} min={30} max={300}/></label>
 <p>Optional tuning families. External boosters require additional packages.</p>{["linear","forest","extra","svm","gradient","xgboost","lightgbm","catboost"].map(x=><label key={x}><input type="checkbox" name="family" value={x}/> {x}</label>)}</Fields></Box></>}
 {page==="Models"&&<>{[s.candidate,m].map((a,i)=>a&&<Box key={i} title={(i?"Active · ":"Candidate · ")+a.algorithm}><p>{a.id} · {a.seconds.toFixed(2)} s · {a.split.strategy} · {a.split.metric}</p><Grid rows={a.comparison}/><details><summary>Trials and evaluation</summary><Grid rows={a.trials}/><Data x={a}/></details>{!i&&<button className="primary" onClick={()=>run("activate",{approved:true},"Actions")}>Activate candidate</button>}</Box>)}<Box title="Revision history"><p>To roll back, select an earlier revision in the top bar and restore it.</p><button onClick={()=>run("rollback",{approved:true})}>Restore selected revision</button><Fields button="Compare" submit={(f:FormData)=>run("compare",{index:Number(f.get("index"))})}><Select name="index" label="Compare revision" items={versions.map(a=>a.version)}/></Fields><Grid rows={versions}/></Box></>}
 {page==="Explain"&&<Box title="Feature contributions"><p>Choose a decision, or use the first pending or holdout row. Model sensitivity does not establish causality.</p>{current&&pick}<button onClick={()=>run("shap",{index:record})}>Calculate SHAP</button><Fields button="Evaluate holdout" submit={(f:FormData)=>run("diagnostics",Object.fromEntries(f))}><Select label="Partial dependence" items={m?.inputs||[]} name="text" optional/></Fields></Box>}
 {page==="Agents"&&<><Supervisor s={s} health={health} check={()=>perform("Checking provider",async()=>setHealth(await api("provider/health",{})))} plan={(goal:any)=>perform("Executing evidence tools",async()=>{const a=await api("plan",{...q,goal});await load(a.version)})}/><Box title="Supervisor"><Fields button="Run investigation" submit={(f:FormData)=>run("agents",Object.fromEntries(f))}><input name="text" placeholder="Optional retrieval goal"/></Fields></Box>{s.runs.slice().reverse().map((r:any)=><Box key={r.id} title={r.state+" · "+r.id.slice(0,8)}>{r.provider&&<><p>{r.provider} / {r.tokens==null?"Token count unavailable":r.tokens+" tokens"}</p><Data x={r.findings}/></>}{r.trace.map((a:any,i:number)=><details key={i}><summary>{a.agent} · {a.tool} · {a.status} · attempt {a.attempt} · {a.ms} ms</summary><Data x={a.evidence||a.error}/></details>)}</Box>)}</>}
 {page==="Actions"&&<><Box title="Policy editor"><p>Lower order wins. Ties use historical rates or scenario utility when all eligible options have cost, benefit and sufficient support. All suggestions require review.</p>
 <Fields button="Add draft option" submit={(f:FormData)=>{const a:any=Object.fromEntries(f);for(const k of ["cost","budget","benefit"])if(a[k]==="")a[k]=null;policies([...options,a])}}><Select name="label" items={m?.classes||[]} label="Forecast"/><input required name="name" placeholder="Historical action value"/><input required name="step" placeholder="Instruction"/><Select name="field" label="Requirement" items={m?.inputs||[]} optional/><input name="equals" placeholder="Must equal"/>{["order","cost","budget","benefit"].map(k=><label key={k}>{k}<input type="number" name={k} defaultValue={k==="order"?1:""} min={0}/></label>)}</Fields>
 {options.map((p:any,i:number)=><p key={i}>{val(p)}<button onClick={()=>policies(options.filter((_,j)=>i!==j))}>Remove draft</button></p>)}
 <Fields button="Authorize policy" submit={(f:FormData)=>run("policy",{...Object.fromEntries(f),options,approved:true})}><Select label="Historical action" items={fields} name="text" initial={s.policy?.action||"historical_action"}/><Select label="Observed outcome" items={fields} name="source" initial={s.policy?.outcome||"outcome"}/><Select label="Optional context" name="context" items={m?.inputs||[]} initial={s.policy?.context||""} optional/><input required name="method" placeholder="Desired outcome" defaultValue={s.policy?.desired}/></Fields></Box>
 <Box title="Generate recommendations"><button className="primary" onClick={()=>run("decide",{approved:true})}>Generate for eligible rows</button><Fields button="Score batch" submit={(f:FormData)=>upload("batch",f)}><input type="file" name="file" required/></Fields></Box>{queue}</>}
 {page==="Simulator"&&<Box title="What-if analysis">{current&&pick}<p>Use editable numeric or category fields. Compare model outputs without changing the source.</p><Fields button="Compare scenarios" submit={(f:FormData)=>run("simulate",{index:record,edits:Object.fromEntries([...f].filter(([k,v])=>v!==""))})}>{m?.inputs.map((c:string)=><label key={c}>{c}<input name={c}/></label>)}</Fields></Box>}
 {page==="Review"&&<>{queue}{current&&<Box title={current.record_id+" · "+current.recommended_action}><Fields button="Save review" submit={(f:FormData)=>run("review",{index:record,method:f.get("status"),text:f.get("comment"),edits:Object.fromEntries(f)})}><Select label="Decision" name="status" items={["Approve","Reject","Edit"]}/><input name="action" placeholder="Edited action"/><input name="comment" placeholder="Comments"/><input name="taken" placeholder="Actual action"/><input name="outcome" placeholder="Observed outcome"/></Fields></Box>}<Grid rows={s.reviews}/></>}
 {page==="Copilot"&&<Box title="Workspace copilot"><Fields button="Ask" submit={(f:FormData)=>run("ask",Object.fromEntries(f))}><input name="text" required placeholder="Compare models, explain a record ID or find policy evidence"/></Fields>{s.chat.slice().reverse().map((a:any,i:number)=><div key={i}><h3>{a.question}</h3><small>{a.tool} · {a.source} · {a.at}</small><Data x={a.answer}/></div>)}</Box>}
 {page==="Monitoring"&&<Box title="Training versus scored records"><button onClick={()=>run("monitor")}>Inspect drift and feedback</button></Box>}
 {page==="Evaluation"&&<><Box title="Evaluation laboratory"><button onClick={()=>run("evaluate")}>Run deterministic evaluation</button><button onClick={()=>run("evaluate",{semantic:true})}>Compare MiniLM</button>
 {user.role==="admin"?<Fields button="Run restricted tests" submit={(f:FormData)=>run("qa",Object.fromEntries(f))}><Select label="Suite" name="method" items={["Unit","Integration","API","Data quality","ML","Leakage","NLP","RAG","GenAI","Agents","Security","Performance","Browser","End-to-end"]}/></Fields>:<p>Test execution requires an administrator account.</p>}</Box>
 {s.qa.slice().reverse().map((a:any)=><Box key={a.id} title={a.suite+" · "+a.passed+"/"+a.total}><p>{a.id} · {a.at} · {a.model} · {a.seconds.toFixed(2)} s</p><Grid rows={a.scores}/><Grid rows={a.cases}/></Box>)}</>}
 {page==="Reports"&&<Box title="Private exports"><p>Contains project data. Keep model artifacts in trusted storage.</p><button className="primary" onClick={()=>download("zip")}>Download project ZIP</button>{m&&<button onClick={()=>download("model")}>Download model summary</button>}{s.qa.length>0&&<><h3>Latest QA run</h3>{["csv","xlsx","json","pdf"].map(k=><button key={k} onClick={()=>download(k)}>{k.toUpperCase()}</button>)}</>}</Box>}
 </>}
 {detail&&<Decision x={detail} Shap={Shap} Data={Data} calculate={()=>perform("Calculating SHAP",async()=>{const shap=await api("run",{...q,op:"shap",index:detail.index});inspect({...detail,shap})})}/>}
 {result&&(result.calibration?<Diagnostics x={result}/>:result.points?<Shap x={result}/>:<Box title="Evidence"><Data x={result}/></Box>)}
 </fieldset></main></div>
}
