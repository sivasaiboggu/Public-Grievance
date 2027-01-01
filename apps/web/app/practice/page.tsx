"use client";
import {useState,useEffect} from "react";
import {useRouter} from "next/navigation";
import {ArrowLeft,CheckCircle,ClipboardList} from "lucide-react";
import {cases,roles} from "../../lib/practice";
import {Wordmark} from "../../components/Wordmark";

type Decision={action:string;note:string};
export default function Practice(){
  const router=useRouter();
  const [role,setRole]=useState<typeof roles[number]>();
  const [index,choose]=useState(0);
  const [records,save]=useState<Record<number,Decision>>({});
  const [note,write]=useState("");
  const [action,setAction]=useState("");
  useEffect(()=>{
    try {
      const found=roles.find(r=>r.id===sessionStorage.getItem("gg-practice"));
      if(found && process.env.NEXT_PUBLIC_DISPOSABLE_DEMO==="1"){setRole(found);return}
    } catch {/* Storage is required for this exercise. */}
    router.replace("/sign-in");
  },[router]);
  if(!role)return <main className="public-sheet" role="status">Opening workspace…</main>;
  const item=cases[index], record=records[index], done=Object.keys(records).length;
  const admin=role.id==="admin";
  function select(i:number){choose(i);write("");setAction("")}
  return <main className="practice">
    <header><Wordmark href="/"/><button className="btn-secondary" onClick={()=>{
      sessionStorage.removeItem("gg-practice");router.replace("/sign-in")
    }}><ArrowLeft size={16}/> Sign out</button></header>
    <section className="practice-head">
      <small>STAFF PRACTICE · FICTIONAL DATA</small>
      <h1>{role.name}</h1><p>{role.task}</p>
      <progress aria-label="Exercise progress" value={done} max={cases.length}/> {done} of {cases.length} reviewed
    </section>
    <div className="practice-grid">
      <nav aria-label="Practice queue">
        <h2>{admin?"Service directory":"Case queue"}</h2>
        {cases.map((c,i)=><button key={c.title} aria-pressed={index===i} onClick={()=>{if(index!==i)select(i)}}>
          {records[i]?<CheckCircle size={20}/>:<ClipboardList size={20}/>}
          <span>{admin?c.team:c.title}<small>{records[i]?"Reviewed":role.stage} · {c.place}</small></span>
        </button>)}
      </nav>
      <article key={index} className="report-step">
        <small>Sample {index+1} / {item.place}</small>
        <h2>{admin?item.team:item.title}</h2><p>{item.detail}</p>
        <p><strong>Service team</strong> · {item.team}</p>
        {role.id==="appeals"&&<blockquote>“{item.appeal}”</blockquote>}
        {record?<section role="status" className="topic-result"><strong>Practice decision saved</strong>
          <p>{record.action}</p><p>{record.note}</p>
          <button className="btn-secondary" onClick={()=>{const copy={...records};delete copy[index];save(copy);write(record.note);setAction(record.action)}}>Revise decision</button>
        </section>:<form onSubmit={e=>{e.preventDefault();if(action&&note.trim().length>=5)save({...records,[index]:{action,note:note.trim()}})}}>
          <label>Next action<select required value={action} onChange={e=>setAction(e.target.value)}>
            <option value="">Choose an action</option>{role.decisions.map(d=><option key={d}>{d}</option>)}
          </select></label>
          <label>Reason or work note<textarea rows={3} value={note} required maxLength={500} onChange={e=>write(e.target.value)} placeholder="Use at least five characters"/></label>
          <button className="btn btn-primary" disabled={!action||note.trim().length<5}>Save practice decision</button>
        </form>}
      </article>
    </div>
    <p>Practice only. Changes stay on this page and clear on refresh or sign-out. No live records are affected.</p>
  </main>
}
