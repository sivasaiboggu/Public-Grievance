"use client";
import Link from "next/link";
import {useState,useEffect,useRef} from "react";
import {statusLabel} from "@grievancegrid/api-client";
import {Wordmark} from "../../components/Wordmark";
type Status={status:string;timeline:{day:string;status:string}[]};
export default function Track(){
 const [id,setId]=useState("");
 const [result,show]=useState<Status>();
 const [message,setMessage]=useState("");
 const request=useRef<AbortController | null>(null);
 function change(value:string){
  request.current?.abort();
  setId(value);show(undefined);setMessage("");
 }
 useEffect(()=>{
  const read=()=>change(location.hash.slice(1,51));
  read();
  window.addEventListener("hashchange",read);
  return ()=>{request.current?.abort();window.removeEventListener("hashchange",read)};
 },[]);
 return <main className="public-sheet">
  <Wordmark href="/" size={32}/>
  <h1>Track status</h1>
  <p>Enter the tracking ID on your acknowledgement. Only the status and dates are public.</p>
  <form onSubmit={async e=>{
   e.preventDefault();
   request.current?.abort();
   if(!id.trim()){setMessage("Enter a tracking ID.");return}
   const controller=new AbortController();
   request.current=controller;
   show(undefined);setMessage("Looking up report…");
   try{
    const response=await fetch("/api/v1/public/track/"+encodeURIComponent(id.trim()),{cache:"no-store",signal:controller.signal});
    if(controller.signal.aborted)return;
    if(!response.ok){setMessage(response.status===404?"No match. Check the full tracking ID.":"Please try again later.");return}
    const data=await response.json();
    if(controller.signal.aborted)return;
    show(data);setMessage("");
   }catch{if(!controller.signal.aborted)setMessage("Check your connection and retry.")}
  }}>
   <label>Tracking ID<input className="field-input" autoComplete="off" maxLength={50} required value={id} placeholder="GG-YYYY-…" onChange={e=>change(e.target.value)}/></label>
   <button className="btn-primary">Check status</button>
  </form>
  <section aria-live="polite">{message}{result&&<><h2>Currently {statusLabel(result.status)}</h2><ol>{result.timeline.map((s,i)=><li key={i}>{s.day} · {statusLabel(s.status)}</li>)}</ol></>}</section>
  <Link href="/sign-in">Sign in for notes, evidence and appeals</Link>
 </main>
}
