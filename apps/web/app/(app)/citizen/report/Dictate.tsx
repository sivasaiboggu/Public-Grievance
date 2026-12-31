"use client";
import {useEffect,useRef,useState} from "react";
import {toast} from "sonner";
type Recognition={lang:string;start:()=>void;abort:()=>void;onresult:(e:{results:ArrayLike<ArrayLike<{transcript:string}>>})=>void;onend:()=>void;onerror:()=>void};
type SpeechWindow=Window&{SpeechRecognition?:new()=>Recognition;webkitSpeechRecognition?:new()=>Recognition};

export function Dictate({append}:{append:(words:string)=>void}){
 const mic=useRef<Recognition|null>(null);
 const [lang,choose]=useState("en-IN");
 const [active,setActive]=useState(false);
 const [supported,setSupported]=useState(false);
 useEffect(()=>{
   const browser=window as SpeechWindow;
   setSupported(Boolean(browser.SpeechRecognition||browser.webkitSpeechRecognition));
   return ()=>mic.current?.abort();
 },[]);
 if(!supported)return <small>Voice input is unavailable here. Type your description above.</small>;
 function start(){
   if(active){mic.current?.abort();return}
   const browser=window as SpeechWindow;
   const Speech=browser.SpeechRecognition||browser.webkitSpeechRecognition;
   if(!Speech)return;
   const session=new Speech();
   mic.current=session;
   session.lang=lang;
   session.onresult=e=>append(e.results[0][0].transcript);
   session.onend=()=>setActive(false);
   session.onerror=()=>{setActive(false);toast.info("Voice input stopped. You can type instead.")};
   try{session.start();setActive(true)}catch{session.onerror()}
 }
 return <details><summary>Voice input</summary>
  <p>Your browser may send audio to its speech service. Leave out personal information and check the text before submitting.</p>
  <select aria-label="Spoken language" value={lang} onChange={e=>choose(e.target.value)}>
    <option value="en-IN">English</option><option value="hi-IN">हिन्दी</option><option value="te-IN">తెలుగు</option>
  </select>
  <button type="button" className="btn-secondary" onClick={start}>{active?"Stop listening":"Start dictation"}</button>
 </details>
}
