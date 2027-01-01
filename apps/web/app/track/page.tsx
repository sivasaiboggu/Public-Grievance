"use client";
import Link from "next/link";
import {useState,useEffect,useRef} from "react";
import {statusLabel} from "@grievancegrid/api-client";
import {languages,portalMessages,type Language} from "../../lib/portal-messages";
import {tracking} from "../../lib/tracking";
import {Wordmark} from "../../components/Wordmark";
type Status={status:string;timeline:{day:string;status:string}[]};
export default function Track(){
 const [id,setId]=useState("");
 const [result,show]=useState<Status>();
 const [message,setMessage]=useState<""|"required"|"pending"|"missing"|"later"|"network">("");
 const [lang,setLang]=useState<Language>("en");
 const m=tracking[lang];
 function language(value:string){
   if(Object.hasOwn(languages,value))setLang(value as Language);
 }
 function label(value:string){
   switch(value){
     case "submitted": case "under_review": case "in_progress": case "resolved": case "rejected":
       return m[value];
     default: return statusLabel(value);
   }
 }
 const request=useRef<AbortController | null>(null);
 function change(value:string){
  request.current?.abort();
  setId(value);show(undefined);setMessage("");
 }
 useEffect(()=>{
  const read=()=>change(location.hash.slice(1,51));
  read();
  try{language(localStorage.getItem("gg-language")??"")}catch{/* Storage is optional. */}
  window.addEventListener("hashchange",read);
  return ()=>{request.current?.abort();window.removeEventListener("hashchange",read)};
 },[]);
 return <main className="public-sheet" lang={lang}>
  <Wordmark href="/" size={32}/>
  <label>{m.language}
   <select className="field-input" style={{minHeight:44}} value={lang} onChange={e=>{
    language(e.target.value);
    try{localStorage.setItem("gg-language",e.target.value)}catch{/* Keep in memory. */}
   }}>
    {Object.entries(languages).map(([code,name])=><option key={code} value={code} lang={code}>{name}</option>)}
   </select>
  </label>
  <h1>{portalMessages[lang].track}</h1>
  <p>{m.hint}</p>
  <form onSubmit={async e=>{
   e.preventDefault();
   request.current?.abort();
   if(!id.trim()){setMessage("required");return}
   const controller=new AbortController();
   request.current=controller;
   show(undefined);setMessage("pending");
   try{
    const response=await fetch("/api/v1/public/track/"+encodeURIComponent(id.trim()),{cache:"no-store",signal:controller.signal});
    if(controller.signal.aborted)return;
    if(!response.ok){setMessage(response.status===404?"missing":"later");return}
    const data=await response.json();
    if(controller.signal.aborted)return;
    show(data);setMessage("");
   }catch{if(!controller.signal.aborted)setMessage("network")}
  }}>
   <label>{m.id}<input className="field-input" autoComplete="off" maxLength={50} required value={id} placeholder="GG-YYYY-…" onChange={e=>change(e.target.value)}/></label>
   <button className="btn-primary">{m.check}</button>
  </form>
  <section aria-live="polite">{message&&m[message]}{result&&<><h2>{m.current} {label(result.status)}</h2><ol>{result.timeline.map((s,i)=><li key={i}>{s.day} · {label(s.status)}</li>)}</ol></>}</section>
  <Link href="/sign-in">{m.login}</Link>
 </main>
}
