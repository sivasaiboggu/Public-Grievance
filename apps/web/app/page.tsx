"use client";
import {useEffect,useState} from "react";
import Link from "next/link";
import {Milestone,Trash2,Droplets,CircleDot,Lightbulb,GlassWater,Waves,Building2,ClipboardPen,Search,Contrast,Pause,Play,Megaphone,LogIn} from "lucide-react";
import {GridMarkIcon} from "../components/Wordmark";
import {portalMessages} from "../lib/portal-messages";
import {getApiClient} from "../lib/api";
import type {CategoryItem} from "@grievancegrid/api-client";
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
 const m=portalMessages[lang];
 useEffect(()=>{
  getApiClient().categories().then(rows=>setCategories(rows)).catch(()=>setCategories([]));
  fetch("/api/v1/public/counts").then(r=>r.ok?r.json():Promise.reject()).then(r=>setCounts([r.total,r.open,r.resolved])).catch(()=>setCounts(undefined));
 },[]);
 useEffect(()=>{
  if(paused)return;
  const timer=setInterval(()=>rotate(v=>!v),10000);
  return ()=>clearInterval(timer);
 },[paused]);
 const names=[...m.items.map(i=>i[0]),...m.extra];
 return <div className={styles.portal} data-contrast={contrast} lang={lang}>
  <div className={styles.utility}><div className={styles.wrap}>
   <a href="#services">{m.skip}</a>
   <nav aria-label="Display">
    {[90,100,125].map((n,i)=><button key={n} onClick={()=>document.documentElement.style.fontSize=n+"%"} aria-label={["A−","A","A+"][i]+" "+n+"%"}>{["A−","A","A+"][i]}</button>)}
    <button aria-pressed={contrast} aria-label={m.contrast} onClick={()=>toggle(!contrast)}><Contrast size={18}/></button>
    {(["en","hi","te"] as const).map((l,i)=><button key={l} lang={l} aria-pressed={l===lang} onClick={()=>setLang(l)}>{["English","हिन्दी","తెలుగు"][i]}</button>)}
   </nav>
  </div></div>
  <header className={styles.wrap}><div className={styles.identity}><GridMarkIcon size={48} color="currentColor"/><div>GrievanceGrid<small>{m.subtitle}</small></div></div>
   <Link href="/sign-in"><LogIn size={18}/>{m.signIn}</Link>
  </header>
  <div className={styles.note}><div className={styles.wrap}><Megaphone size={18}/><span><strong>{m.notice}</strong> · {alternate?m.faq[2][1]:m.warning}</span>
   <button onClick={()=>pause(!paused)} aria-label={paused?m.play:m.pause}>{paused?<Play size={16}/>:<Pause size={16}/>}</button>
  </div></div>
  <main id="services" tabIndex={-1}>
   <section className={styles.hero}><div className={styles.wrap}>
    <div><strong>{m.kicker}</strong><h1>{m.heading}</h1><p>{m.intro}</p>
     <div className={styles.actions}><Link href="/sign-in"><ClipboardPen size={20}/>{m.lodge}</Link><Link href="/track"><Search size={20}/>{m.track}</Link></div>
     <Link href="/sign-up">{m.create}</Link>
    </div>
    <ol>{m.process.map((s,i)=><li key={s}><b>{i+1}</b>{s}</li>)}</ol>
   </div></section>
   <section className={styles.wrap}>
    <h2>{m.services}</h2>
    <ul className={styles.services}>{categories?.map(c=>{
      const i=codes.indexOf(c.code),Icon=icons[i]??Building2;
      return <li key={c.id}><Icon size={22}/>{lang==="en"?c.label:names[i]??c.label}</li>
    })}</ul>
    {categories?.length===0&&<Link href="/help">{m.help}</Link>}
    {counts&&<dl>{counts.map((v,i)=><div key={i}><dt>{m.counts[i]}</dt><dd>{v.toLocaleString(lang)}</dd></div>)}</dl>}
    <h2>{m.help}</h2>
    {m.faq.map(([q,a])=><details key={q}><summary>{q}</summary><p>{a}</p></details>)}
   </section>
  </main>
  <footer><div className={styles.wrap}><strong>GrievanceGrid · {m.notice}</strong><a href="tel:112">{["Emergency","आपातकाल","అత్యవసర"][["en","hi","te"].indexOf(lang)]} 112</a>
  <nav>{["About","Contact","Help","Privacy","Terms","Accessibility","Sitemap"].map(s=><Link key={s} href={"/"+s.toLowerCase()}>{s}</Link>)}<Link href="/credits">{m.credits}</Link></nav></div></footer>
 </div>
}
