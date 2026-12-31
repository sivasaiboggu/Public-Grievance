"use client";
import { useState,useEffect } from "react";
import {getApiClient, showToastError} from "../../../lib/api";
import {toast} from "sonner";

export default function WardEditor(){
  const [names,setNames]=useState<string>();
  useEffect(()=>{getApiClient().wards().then(rows=>setNames(rows.join("\n"))).catch(err=>showToastError(err))},[]);
  return <form className="card" onSubmit={async e=>{
    e.preventDefault();
    if(names===undefined)return;
    try{
      const rows=await getApiClient().saveWards(names.split("\n").map(s=>s.trim()).filter(Boolean));
      setNames(rows.join("\n"));
      toast.success("Ward list saved");
    }catch(err){showToastError(err)}
  }}>
    <h2>Wards</h2>
    <p>New reports use the longest ward name found in the landmark. Existing reports keep their recorded ward.</p>
    <label>Ward names, one per line<textarea disabled={names===undefined} className="field-input" rows={4} value={names??""} onChange={e=>setNames(e.target.value)}/></label>
    <button className="btn-secondary" disabled={names===undefined}>Save wards</button>
  </form>;
}
