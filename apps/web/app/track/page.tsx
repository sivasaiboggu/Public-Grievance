"use client";
import Link from "next/link";
import {useState,useEffect} from "react";
import {statusLabel} from "@grievancegrid/api-client";
import {Wordmark} from "../../components/Wordmark";
type Status={status:string;timeline:{day:string;status:string}[]};
export default function Track(){
 const [id,setId]=useState("");
 const [result,show]=useState<Status>();
 const [message,setMessage]=useState("");
 useEffect(()=>setId(location.hash.slice(1)),[]);
 return <main className="public-sheet">
  <Wordmark href="/" size={32}/>
  <h1>Track status</h1>
  <p>Enter the tracking ID on your acknowledgement. Only the status and dates are public.</p>
  <form onSubmit={async e=>{
   e.preventDefault();show(undefined);setMessage("Looking up report…");
   try{
    const response=await fetch("/api/v1/public/track/"+encodeURIComponent(id.trim()),{cache:"no-store"});
    if(!response.ok){setMessage(response.status===404?"No match. Check the full tracking ID.":"Please try again later.");return}
    show(await response.json());setMessage("");
   }catch{setMessage("Check your connection and retry.")}
  }}>
   <label>Tracking ID<input className="field-input" autoComplete="off" maxLength={50} required value={id} placeholder="GG-YYYY-…" onChange={e=>{setId(e.target.value);show(undefined)}}/></label>
   <button className="btn-primary">Check status</button>
  </form>
  <section aria-live="polite">{message}{result&&<><h2>Currently {statusLabel(result.status)}</h2><ol>{result.timeline.map((s,i)=><li key={i}>{s.day} · {statusLabel(s.status)}</li>)}</ol></>}</section>
  <Link href="/sign-in">Sign in for notes, evidence and appeals</Link>
 </main>
}
