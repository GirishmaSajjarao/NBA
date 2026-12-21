import React,{useState} from "react"
import {Layers,Eye,EyeOff,ArrowRight,LoaderCircle,MailCheck} from "lucide-react"
import "./auth.css"

export function BrandMark(){
 return <span className="brandMark" aria-label="NEXTGEN AI logo"><svg viewBox="0 0 32 32" role="img"><path d="M16 2 29 9.5v13L16 30 3 22.5v-13L16 2Z" fill="none" stroke="currentColor" strokeWidth="2"/><path d="m9 20 4-8 4 8 3-8 3 8" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/></svg></span>
}

export function Login({api,enter}:any){
 const [join,toggle]=useState(false),[visible,show]=useState(false),[busy,wait]=useState(false)
 const [data,set]=useState<Record<string,string>>({}),[touched,touch]=useState<Record<string,boolean>>({})
 const [error,fail]=useState("")
 const password=data.password||"",name=(data.name||"").trim(),full=(data.full_name||"").trim()
 const messages:Record<string,string>={}
 if(join){
   if(full.length<2||full.length>100||!/\p{L}/u.test(full))messages.full_name="Enter your full name (2-100 characters)."
   if(!/^[A-Za-z0-9_.-]{3,48}$/.test(name))messages.name="Use 3-48 letters, numbers, dots, underscores or hyphens."
   if(!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test((data.email||"").trim()))messages.email="Enter a valid email address."
   if(data.confirm_password!==password)messages.confirm_password="Passwords do not match."
 }else if(!name)messages.name="Enter your username or email address."
 if(!password.trim()||password.length<12||password.length>128)messages.password="Use 12 to 128 characters."
 const strength=!password?0:password.length<12||new Set(password).size<5?1:password.length>=16&&new Set(password).size>=9?3:2
 const field=(key:string,label:string,complete:string,type="text")=>{
   const issue=touched[key]&&messages[key]
   return <div className="authField" key={key}>
     <label htmlFor={key}>{label}</label>
     <div className="authInput"><input id={key} name={key} autoComplete={complete} required
       type={type==="password"&&visible?"text":type} value={data[key]||""}
       aria-invalid={!!issue} aria-describedby={issue?key+"-issue":undefined}
       onBlur={()=>touch(t=>({...t,[key]:true}))}
       onChange={e=>{set({...data,[key]:e.target.value});fail("")}}/>
       {key==="password"&&<button type="button" aria-label={visible?"Hide password":"Show password"} aria-pressed={visible} onClick={()=>show(!visible)}>{visible?<EyeOff/>:<Eye/>}</button>}
     </div>
     {issue&&<small id={key+"-issue"}>{issue}</small>}
   </div>
 }
 async function submit(e:React.FormEvent){
   e.preventDefault()
   if(busy)return
   const keys=Object.keys(messages)
   if(keys.length){touch(Object.fromEntries(keys.map(k=>[k,true])));document.getElementById(keys[0])?.focus();return}
   wait(true);fail("")
   try{
     if(join)await api("auth/register",data)
     const user=await api("auth/login",{name,password})
     enter({...user,welcome:join?"Account created. Welcome to NEXTGEN AI.":"Signed in successfully."})
   }catch(err:any){fail(err.message)}finally{wait(false)}
 }
 return <div className="authShell"><div className="authPanel">
   <div className="authBrand"><strong><BrandMark/> NEXTGEN AI</strong>
     <div className="authArt" aria-hidden="true">{[0,1,2,3].map(i=><i key={i} style={{top:i*26}}/>)}</div>
     <div><h2>From evidence<br/>to action.</h2><p>Explore datasets, compare models and review recommendations in one workspace.</p></div>
   </div>
   <div className="authBody">
     <h1>{join?"Create your account":"Welcome back"}</h1>
     <p>{join?"Set up your personal workspace.":"Sign in to your decision workspace."}</p>
     <form noValidate onSubmit={submit} aria-busy={busy}>
       {join&&field("full_name","Full name","name")}
       {field("name",join?"Username":"Username or email","username")}
       {join&&field("email","Email address","email","email")}
       {field("password","Password",join?"new-password":"current-password","password")}
       {join&&<><div className="authMeter" aria-live="polite"><meter max={3} value={strength} aria-label="Password strength"/>{["12 characters minimum","Weak","Fair","Strong"][strength]}</div>
       {field("confirm_password","Confirm password","new-password","password")}</>}
       {error&&<small role="alert">{error}</small>}
       <button className="authSubmit" disabled={busy}>{busy?<><LoaderCircle className="authSpin"/>Please wait</>:<>{join?"Register and sign in":"Sign in"}<ArrowRight/></>}</button>
     </form>
     <div className="authSwitch">{join?"Already registered?":"New here?"} <button disabled={busy} onClick={()=>{toggle(!join);set({});touch({});fail("");show(false)}}>{join?"Sign in":"Create account"}</button></div>
   </div>
 </div></div>
}

export function Identity({user,api}:any){
 const [message,notify]=useState(user.welcome),[sent,setSent]=useState(false),[busy,wait]=useState(false),[verified,mark]=useState(user.email_verified)
 async function request(code?:string){
   wait(true)
   try{
     if(code!==undefined){await api("auth/verify",{code});mark(true);notify("Email verified.")}
     else{await api("auth/send-code",{});setSent(true);notify("Check your inbox for a six-digit code.")}
   }catch(e:any){notify(e.message)}finally{wait(false)}
 }
 return <div className="identity">{message&&<span aria-live="polite">{message} </span>}
 {user.email&&<><MailCheck size={15}/> {verified?"Email verified":"Email unverified"}
 {!verified&&user.verification_available&&<><button disabled={busy} onClick={()=>request()}>{sent?"Resend code":"Verify email"}</button>
 {sent&&<form onSubmit={e=>{e.preventDefault();request(String(new FormData(e.currentTarget).get("code")))}}><input required name="code" aria-label="Verification code" inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}"/><button disabled={busy}>Confirm code</button></form>}</>}</>}</div>
}
