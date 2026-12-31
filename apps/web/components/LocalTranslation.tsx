"use client";
import {useState} from "react";
type Translator={translate:(source:string)=>Promise<string>;destroy:()=>void};
type Device=Window&{Translator?:{create:(config:{sourceLanguage:string;targetLanguage:string})=>Promise<Translator>}};

export function LocalTranslation({original}:{original:string}){
 const [source,setSource]=useState("hi");
 const [result,setResult]=useState("");
 const [busy,setBusy]=useState(false);
 async function translate(){
   let model:Translator|undefined;
   setBusy(true);setResult("");
   try{
     const api=(window as Device).Translator;
     if(!api)throw new Error();
     model=await api.create({sourceLanguage:source,targetLanguage:"en"});
     setResult(await model.translate(original));
   }catch{
     setResult("Local translation unavailable. Review the original description above.");
   }finally{model?.destroy();setBusy(false)}
 }
 return <details><summary>Translate to English</summary>
  <p>Uses your browser’s local translator where available. It may download a language pack. Check the original before acting.</p>
  <select disabled={busy} value={source} aria-label="Original language" onChange={e=>{setSource(e.target.value);setResult("")}}>
   <option value="hi">Hindi</option><option value="te">Telugu</option>
  </select>
  <button type="button" disabled={busy} className="btn-secondary" onClick={translate}>{busy?"Translating…":"Translate"}</button>
  <p role="status">{result}</p>
 </details>
}
