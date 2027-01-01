"use client";
import {useEffect,useRef,useState} from "react";
import {usePathname} from "next/navigation";
import Link from "next/link";
import {ArrowUpRight,MessagesSquare,Send,X,RotateCcw} from "lucide-react";
import {reply,type Reply} from "../lib/guide";
import {languages,portalMessages,type Language} from "../lib/portal-messages";
import {getStoredAuth} from "../lib/auth";

export function Guide(){
 const path=usePathname();
 return <Conversation key={path}/>;
}
function Conversation(){
 const panel=useRef<HTMLDialogElement>(null);
 const log=useRef<HTMLDivElement>(null);
 const [lang,change]=useState<Language>("en");
 const [turns,update]=useState<(Reply&{question:string})[]>([]);
 const [value,edit]=useState("");
 useEffect(()=>{if(log.current)log.current.scrollTop=log.current.scrollHeight},[turns]);
 function ask(input:string){
   const question=input.trim();
   if(!question)return;
   const answer=reply(question,lang);
   if((answer.href==="/citizen"||answer.href.startsWith("/citizen/"))&&getStoredAuth()?.user.role!=="citizen"){
     answer.href="/sign-in";answer.label="Citizen sign-in";
   }
   update(old=>[...old.slice(-9),{question,...answer}]);edit("");
 }
 return <>
  <button type="button" className="guide-launch" aria-label="Ask Grid Guide" onClick={()=>{
    try{const l=localStorage.getItem("gg-language");if(l&&Object.hasOwn(languages,l))change(l as Language)}catch{}
    panel.current?.showModal();
  }}><MessagesSquare size={21}/><span>Ask Grid Guide</span></button>
  <dialog ref={panel} aria-labelledby="guide-title" className="guide">
   <header><MessagesSquare/><strong id="guide-title">Grid Guide</strong>
    <button aria-label="Clear conversation" onClick={()=>{update([]);edit("")}}><RotateCcw size={18}/></button>
    <button aria-label="Close guide" onClick={()=>panel.current?.close()}><X/></button></header>
   <div ref={log} className="guide-log" role="log">
    <p>Ask about a service or a report. I match questions to portal guidance on this device. I can’t view cases or submit reports.</p>
    {!turns.length&&<div className="guide-start">
     {(lang==="en"?["How do I register a complaint?","What if my category is wrong?","When will my report be resolved?"]:portalMessages[lang].faq.map(([q])=>q)).map(q=>
       <button type="button" key={q} onClick={()=>ask(q)}>{q}<ArrowUpRight size={16}/></button>)}
    </div>}
    {turns.map((turn,i)=><div key={i+turn.question} className="guide-turn"><p>{turn.question}</p><section>{turn.answer}
      <Link href={turn.href} onClick={()=>panel.current?.close()}>{turn.label} →</Link></section></div>)}
   </div>
   {(lang==="en"||turns.length>0)&&<div className="guide-topics">{(lang==="en"?["Track status","Photo rules","Appeal","Save a draft"]:portalMessages[lang].faq.map(x=>x[0])).map(q=><button key={q} onClick={()=>ask(q)}>{q}</button>)}</div>}
   <form onSubmit={e=>{e.preventDefault();ask(value)}}>
    <input value={value} onChange={e=>edit(e.target.value)} aria-label="Ask about the portal" placeholder="Ask a question…" autoComplete="off" maxLength={280}/>
    <button disabled={!value.trim()} aria-label="Send question"><Send size={19}/></button>
   </form>
  </dialog>
 </>
}
