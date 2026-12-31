"use client";
import {useState} from "react";
import {QRCodeSVG} from "qrcode.react";
import {toast} from "sonner";
import type {Detail} from "@grievancegrid/api-client";
import {getApiClient,showToastError} from "../../../../../lib/api";

export function ResidentActions({detail}:{detail:Detail}){
 const [busy,setBusy]=useState(false);
 const [sent,setSent]=useState(false);
 const closed=["resolved","rejected"].includes(detail.status);
 const action=closed?"feedback":"reminder";
 return <section>
   <div className="receipt">
     <h2>GrievanceGrid · Academic demonstration</h2>
     <p>Acknowledgement · {detail.tracking_id}</p>
     <p>{detail.title}</p>
     <p>Received {new Date(detail.received_at).toLocaleString()}</p>
     <QRCodeSVG title="Public tracking link" value={window.location.origin+"/track#"+detail.tracking_id} marginSize={4} size={176}/>
     <p>Scan to check dates and status. Keep this receipt private.</p>
   </div>
   <button type="button" className="btn-secondary" onClick={()=>window.print()}>Print acknowledgement</button>
   {sent?<p role="status">Message sent to the reviewing team.</p>:<form className="resident-note" onSubmit={async e=>{
    e.preventDefault();
    const note=String(new FormData(e.currentTarget).get("note")).trim();
    setBusy(true);
    try{
      const result=await getApiClient().residentNote(detail.tracking_id,action,note);
      toast.success(result.message);setSent(true);
    }catch(err){showToastError(err)}finally{setBusy(false)}
   }}>
     <label>{closed?"Feedback on this decision":"Reminder to the reviewing officer"}
       <textarea name="note" className="field-input" required minLength={5} maxLength={500}/>
     </label>
     <button type="submit" disabled={busy} className="btn-secondary">Send {action}</button>
   </form>}
 </section>
}
