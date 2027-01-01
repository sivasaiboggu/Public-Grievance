"use client";
import {useEffect,useState} from "react";
import Link from "next/link";
import {Milestone,Trash2,Droplets,CircleDot,Lightbulb,GlassWater,Waves,Building2,ClipboardPen,Search,Contrast,Pause,Play,Megaphone,LogIn} from "lucide-react";
import {GridMarkIcon} from "../components/Wordmark";
import {portalMessages,languages,directory,type Language} from "../lib/portal-messages";
import {getApiClient} from "../lib/api";
import type {CategoryItem} from "@grievancegrid/api-client";
import CivicScene from "./CivicScene";
import styles from "./portal.module.css";

const icons=[Milestone,Trash2,Droplets,CircleDot,Lightbulb,GlassWater,Waves,Building2];
const codes=["road_damage","garbage","waterlogging","open_drain","street_light","water_supply","drainage","damaged_property"];

export default function Portal(){
 const [lang,setLang]=useState<keyof typeof portalMessages>("en");
 const [paused,pause]=useState(false);
 const [alternate,rotate]=useState(false);
 const [contrast,toggle]=useState(false);
 const [counts,setCounts]=useState<number[]>();
 const [categories,setCategories]=useState<CategoryItem[]>();
 const [query,search]=useState("");
 const [refresh,reload]=useState(0);
 const [font,resize]=useState(100);
 const m=portalMessages[lang];
 const [filter,empty,target,hours,emergency,choose,offline,retry,stats]=directory[lang];
 function language(l:Language){
  setLang(l);search("");
  try{localStorage.setItem("gg-language",l)}catch{/* Browser storage is optional. */}
 }
 useEffect(()=>{
   try{
    const saved=localStorage.getItem("gg-language");
    if(saved && Object.hasOwn(languages,saved))setLang(saved as Language);
   }catch{/* No stored language. */}
   if(window.matchMedia("(prefers-reduced-motion: reduce)").matches)pause(true);
 },[]);
 useEffect(()=>{
   const root=document.documentElement, previous=root.style.fontSize;
   root.style.fontSize=font+"%";
   return ()=>{root.style.fontSize=previous};
 },[font]);
 useEffect(()=>{
  let active=true;
  getApiClient().categories().then(rows=>active&&setCategories(rows)).catch(()=>active&&setCategories([]));
  fetch("/api/v1/public/counts").then(r=>r.ok?r.json():Promise.reject()).then(r=>active&&setCounts([r.total,r.open,r.resolved])).catch(()=>active&&setCounts(undefined));
  return ()=>{active=false};
 },[refresh]);
 useEffect(()=>{
  if(paused)return;
  const timer=setInterval(()=>rotate(v=>!v),10000);
  return ()=>clearInterval(timer);
 },[paused]);
 const names=[...m.items.map(i=>i[0]),...m.extra];
 const services=categories?.map(c=>{
   const i=codes.indexOf(c.code);
   const title=lang==="en"?c.label:names[i]??c.label;
   return {...c,title,Icon:icons[i]??Building2};
 }).filter(c=>[c.title,c.label,c.description].join(" ").toLowerCase().includes(query.trim().toLowerCase()));
 return <div className={styles.portal} data-contrast={contrast} data-paused={paused} lang={lang}>
  <div className={styles.utility}><div className={styles.wrap}>
   <a href="#services">{m.skip}</a>
   <nav aria-label="Display">
    {[90,100,125].map((n,i)=><button key={n} aria-pressed={font===n} onClick={()=>resize(n)} aria-label={["A−","A","A+"][i]+" "+n+"%"}>{["A−","A","A+"][i]}</button>)}
    <button aria-pressed={contrast} aria-label={m.contrast} onClick={()=>toggle(!contrast)}><Contrast size={18}/></button>
    {(Object.keys(languages) as Language[]).map(l=><button key={l} lang={l} aria-pressed={l===lang} onClick={()=>language(l)}>{languages[l]}</button>)}
   </nav>
  </div></div>
  <header className={styles.wrap}><div className={styles.identity}><GridMarkIcon size={48} color="currentColor"/><div>GrievanceGrid<small>{m.subtitle}</small></div></div>
   <Link href="/sign-in"><LogIn size={18}/>{m.signIn}</Link>
  </header>
  <div className={styles.note}><div className={styles.wrap}><Megaphone size={18}/><span key={String(alternate)}><strong>{m.notice}</strong> · {alternate?m.faq[2][1]:m.warning}</span>
   <button onClick={()=>pause(!paused)} aria-label={paused?m.play:m.pause}>{paused?<Play size={16}/>:<Pause size={16}/>}</button>
  </div></div>
  <main>
   <section className={styles.hero}><div className={styles.wrap}>
    <div><strong>{m.kicker}</strong><h1>{m.heading}</h1><p>{m.intro}</p>
     <div className={styles.actions}><Link href="/sign-in"><ClipboardPen size={20}/>{m.lodge}</Link><Link href="/track"><Search size={20}/>{m.track}</Link></div>
     <Link href="/sign-up">{m.create}</Link>
    </div>
    <CivicScene/>
   </div></section>
   <div className={styles.steps}><ol className={styles.wrap}>{m.process.map((s,i)=><li key={s}><b>{i+1}</b>{s}</li>)}</ol></div>
   <section className={styles.wrap} id="services" tabIndex={-1}>
    <div className={styles.finder}>
     <h2>{m.services}</h2>
     <label><Search size={19}/><input type="search" aria-label={filter} placeholder={filter} value={query} onChange={e=>search(e.target.value)} maxLength={80}/></label>
    </div>
    {!categories ? <progress aria-label={m.services}/> : !categories.length ?
      <div role="status">{offline} <button onClick={()=>{setCategories(undefined);reload(n=>n+1)}}>{retry}</button></div>
     : !services?.length ? <p role="status">{empty}</p> :
     <ul className={styles.services}>{services.map(({id,code,Icon,title,target_hours})=>
      <li key={id}><Link href={"/sign-in#service="+encodeURIComponent(code)} aria-label={choose+" · "+title}>
       <Icon size={24} aria-hidden/><span>{title}<small>{target} · {target_hours.toLocaleString(lang)} {hours}</small></span>
      </Link></li>)}</ul>}
    {counts&&<h2>{stats}</h2>}
    {counts&&<dl>{counts.map((v,i)=><div key={i}><dt>{m.counts[i]}</dt><dd>{v.toLocaleString(lang)}</dd></div>)}</dl>}
    <h2>{m.help}</h2>
    {m.faq.map(([q,a])=><details key={q}><summary>{q}</summary><p>{a}</p></details>)}
   </section>
  </main>
  <footer><div className={styles.wrap}><strong>GrievanceGrid · {m.notice}</strong><a href="tel:112">{emergency} 112</a>
  <nav lang="en">{["About","Contact","Help","Privacy","Terms","Accessibility","Sitemap"].map(s=><Link key={s} href={"/"+s.toLowerCase()}>{s}</Link>)}<Link href="/credits">{m.credits}</Link></nav></div></footer>
 </div>
}
