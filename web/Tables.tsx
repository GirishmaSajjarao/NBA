import React,{useEffect,useRef,useState} from "react"
import {UploadCloud,Database,ShieldCheck} from "lucide-react"
import "./tables.css"

const sleep=(ms:number)=>new Promise(r=>setTimeout(r,ms))
const fmt=(n:number)=>n.toLocaleString("en-US")
const mib=(n:number)=>(n/1048576).toFixed(2)
async function request(path:string,body?:any,signal?:AbortSignal){
 for(let i=0;;i++){
   try{
     const form=body instanceof FormData
     const r=await fetch("/tables/"+path,{method:body===undefined?"GET":"POST",signal,
       body:body===undefined?undefined:form?body:JSON.stringify(body),
       headers:form?{}:{"Content-Type":"application/json"}})
     if(!r.ok){
       if(i<3&&(r.status>=500||r.status===429)){await sleep(1000*2**i);continue}
       const x=await r.json().catch(()=>({}))
       throw Error(typeof x.detail==="string"?x.detail:"Request failed ("+r.status+"). Check your settings or sign in again.")
     }
     return await r.json()
   }catch(e){
     if(signal?.aborted||!(e instanceof TypeError)||i>=3)throw e
     await sleep(1000*2**i)
   }
 }
}
export function Importer({samples,workspace,example,open}:any){
 const [file,choose]=useState<File>(),[limits,set]=useState<any>(),[note,say]=useState(""),[pc,progress]=useState(0)
 const [error,fail]=useState(""),[working,busy]=useState(false)
 const controller=useRef<AbortController>(),key=useRef("")
 useEffect(()=>{request("limits").then(set).catch(e=>fail(e.message));return ()=>controller.current?.abort()},[])
 async function submit(e:React.FormEvent<HTMLFormElement>){
   e.preventDefault()
   const f=new FormData(e.currentTarget)
   if(!file){if(!f.get("sample"))return fail("Select a file or choose a synthetic example.");example(f);return}
   if(!limits)return
   if(!file.size||file.size>limits.bytes)return fail("Choose a nonempty file up to "+mib(limits.bytes)+" MiB. Split larger files or use local processing.")
   const ctl=new AbortController();controller.current=ctl;key.current=""
   const signal=ctl.signal
   busy(true);fail("");progress(0)
   try{
     const hashes=[]
     for(let pos=0;pos<file.size;pos+=limits.chunk){
       signal.throwIfAborted()
       say("Checking file integrity")
       const digest=await crypto.subtle.digest("SHA-256",await file.slice(pos,pos+limits.chunk).arrayBuffer())
       hashes.push(Array.from(new Uint8Array(digest),b=>b.toString(16).padStart(2,"0")).join(""))
     }
     let m=await request("start",{workspace:f.get("workspace"),filename:file.name,size:file.size,hashes,sample:Number(f.get("analysis")),sheet:Number(f.get("sheet")||0)},signal)
     key.current=m.id
     let offset=m.offset
     while(offset<file.size){
       say("Uploading "+mib(offset)+" of "+mib(file.size)+" MiB")
       const part=new FormData();part.append("file",file.slice(offset,offset+limits.chunk),"part")
       offset=(await request(m.id+"/part/"+(offset/limits.chunk),part,signal)).offset
       progress(Math.floor(100*offset/file.size))
     }
     progress(100);say("Verifying upload")
     m=await request(m.id+"/finish",{},signal)
     while(["scanning","queued"].includes(m.state)){
       say(m.state==="queued"?"Queued for processing":"Scanning · "+fmt(m.rows)+" rows read")
       await sleep(1600)
       m=await request(m.id+"/status",undefined,signal)
     }
     if(m.state!=="ready")throw Error(m.error||"Processing paused. Import the same file again to resume.")
     say("Import complete")
     await open(m.version)
   }catch(e:any){fail(signal.aborted?"Transfer paused. Reimport the same file and settings to resume.":e.message);say("")}
   finally{busy(false)}
 }
 return <section className="tableTool"><h2><UploadCloud/> Import a dataset</h2>
 <p>{limits?mib(limits.bytes)+" MiB maximum · "+fmt(limits.rows)+" rows · "+limits.columns+" columns · 4 MiB verified chunks":"Loading limits"}</p>
 <form onSubmit={submit}><fieldset disabled={working}>
 <label>Workspace<input required maxLength={60} name="workspace" defaultValue={workspace||"My project"}/></label>
 <label>Synthetic example<select name="sample" disabled={!!file}><option value="">None</option>{samples.map((s:string)=><option key={s}>{s}</option>)}</select></label>
 <label className="fileZone">CSV, XLS, XLSX, JSON or Parquet<input type="file" name="file" accept=".csv,.xls,.xlsx,.json,.parquet" onChange={e=>{choose(e.target.files?.[0]);fail("");say("");progress(0)}}/>
 {file&&<b>{file.name} · {mib(file.size)} MiB</b>}</label>
 {file&&<label>Analysis rows (seed 42)<input name="analysis" type="number" min="100" required max={limits?.sample} defaultValue={Math.min(2000,limits?.sample||2000)}/></label>}
 {file&&/\.xlsx?$/i.test(file.name)&&<label>Worksheet number (first is 0)<input type="number" min="0" defaultValue={0} name="sheet"/></label>}
 <button className="primary" disabled={!limits}>Import dataset</button></fieldset></form>
 {limits?.hosted&&<p>Temporary storage. Keep a local copy. Analysis uses up to {fmt(limits.sample)} rows. For large workbooks, export CSV. Legacy XLS limit is 20 MiB.</p>}
 {working&&<div role="status">{note} · {pc}% uploaded <progress value={pc} max={100}/>
 <button onClick={()=>{controller.current?.abort();if(pc===100&&key.current)request(key.current+"/cancel",{}).catch(()=>{})}}>Pause</button>
 <button onClick={()=>{controller.current?.abort();if(key.current)request(key.current+"/cancel",{}).catch(()=>{});say("")}}>Cancel</button></div>}
 {error&&<p role="alert">{error}</p>}</section>
}
export function Scope({s}:any){
 const a=s?.source_table,t=(s?.model||s?.candidate)?.split
 if(!a)return null
 return <section className="tableTool"><h2><ShieldCheck/> {fmt(a.total)} source rows · {a.columns.length} columns</h2>
 <p>Scanned {fmt(a.total)} · Analysis {fmt(a.analyzed)} · Sampled {fmt(a.sampled)} · Duplicates {fmt(a.duplicates)} · Missing cells {fmt(Object.values(a.missing).reduce((v:number,n:any)=>v+n,0) as number)}</p>
 {a.sampled>0&&<strong>Charts, cleaning, retrieval and model fitting use a reproducible sample. The stored source remains complete.</strong>}
 {t&&<p>Training {t.train} · Validation {t.validation_unique} within training · Test {t.test} · {t.strategy}</p>}
 <details><summary>Full scan and integrity</summary><p>{a.seconds}s · {a.peak_mib} MiB observed process RSS · {a.encoding} · SHA-256 {a.sha256}</p>
 <p>Invalid numeric or time values in analysis rows: {Object.entries(a.sample_invalid||{}).filter(([k,n])=>!!n).map(([k,n])=>k+" "+n).join(", ")||"None detected"}</p><p>Missing by column: {Object.entries(a.missing).map(([k,n])=>k+" "+n).join(" · ")}</p>
 {Object.entries(a.term_counts||{}).map(([k,v]:any)=><p key={k}>{k} · full counts for sample vocabulary: {v.map(([t,n]:any)=>t+" "+n).join(", ")}</p>)}</details></section>
}
export function Store({s,q,Grid}:any){
 const a=s.source_table
 const [rows,set]=useState<any[]>([]),[page,move]=useState(0),[filter,find]=useState(""),[priority,prioritize]=useState("")
 const [job,track]=useState<any>(),[error,fail]=useState(""),[working,busy]=useState(false)
 const mounted=useRef(true)
 useEffect(()=>{mounted.current=true;return ()=>{mounted.current=false}},[])
 const done=job?.state==="ready"
 async function browse(i:number,query=filter,level=priority){
   fail("")
   try{const list=await request((done?job.id+"/results":a.id+"/preview")+"?page="+i+"&search="+encodeURIComponent(query)+"&priority="+level)
      set(list);move(i)
   }catch(e:any){fail(e.message)}
 }
 async function score(all:boolean,local=false){
   busy(true);fail("");set([]);find("");move(0);prioritize("")
   try{
     let m=await request(local?"local":"score?all_rows="+all,q)
     track(m)
     while(mounted.current&&["queued","scoring","learning"].includes(m.state)){
        await sleep(2200);m=await request(m.id+"/status");track(m)
     }
     if(m.state!=="ready")throw Error(m.error||"Paused. Choose the same scoring option to resume.")
     set(await request(m.id+"/results"))
   }catch(e:any){fail(e.message)}finally{busy(false)}
 }
 return <section className="tableTool"><h2><Database/> Stored table</h2>
 <p>Read 25 rows at a time. Scoring uses the active model and the original data. All-row forecasts may include training examples and are not validation scores.</p>
 {s.model&&<div className="row"><button disabled={working} onClick={()=>score(false)}>Score missing targets</button><button disabled={working} onClick={()=>score(true)}>Score all rows</button>
 {a.local_worker?<button disabled={working} onClick={()=>score(false,true)}>Train local incremental classifier</button>:<p>For full-source numeric classification, open the local installation and import the original file there. Worker data stays on your device.</p>}</div>}
 {job?.accuracy&&<p>Independent local run: {JSON.stringify(job.counts)}. Accuracy: {JSON.stringify(job.accuracy)}</p>}
 {job&&<p aria-live="polite">{job.state} {job.phase} · {fmt(job.rows)} / {fmt(job.total)} scanned · {fmt(job.scored)} predictions
 {working&&<button onClick={()=>request(job.id+"/cancel",{}).catch(e=>fail(e.message))}>Pause scoring</button>}
 {done&&<><a className="tableDownload" href={"/tables/"+job.id+"/download"}>Download predictions and reviews</a><button onClick={()=>{track(null);set([]);move(0)}}>Back to source</button></>}</p>}
 <form onSubmit={e=>{e.preventDefault();browse(0)}}><input aria-label="Search stored records" maxLength={100} value={filter} placeholder="Search records" onChange={e=>find(e.target.value)}/>
 {done&&<select aria-label="Priority" value={priority} onChange={e=>prioritize(e.target.value)}><option value="">All priorities</option><option>High</option><option>Normal</option><option>Low</option></select>}
 <button disabled={working}>{done?"Search results":"Browse source"}</button></form>
 {error&&<p role="alert">{error}</p>}
 {done?rows.map(r=><details key={r.source_row}><summary>Row {r.source_row} · {r.priority} · {r.recommended_action} · {r.ml_predicted_action}</summary><p>{r.rationale}</p><p>{r.review||"Awaiting review"}</p>
 {["Approve","Reject"].map(decision=><button key={decision} onClick={async()=>{try{await request(job.id+"/review?row="+r.source_row+"&decision="+decision,{});await browse(page)}catch(e:any){fail(e.message)}}}>{decision}</button>)}</details>):rows.length>0&&<Grid rows={rows.map(r=>({...r.values,"Source row":r.source_row}))}/>}
 <button disabled={!page||working} onClick={()=>browse(page-1)}>Previous</button> Page {page+1} <button disabled={rows.length!==25||working} onClick={()=>browse(page+1)}>Next</button></section>
}
