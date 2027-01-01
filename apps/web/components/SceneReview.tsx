"use client";
import {ScanLine,FileText,Camera} from "lucide-react";
import type {useScene} from "../lib/scene";

export function SceneReview({scene,codes,photoCode,mode,label,choose,selected}:{
  scene:ReturnType<typeof useScene>;codes:string[];photoCode:string;mode:string;
  label:(code:string)=>string;choose:(code:string)=>void;selected:string;
}){
  const state=scene.result?.state;
  if(!state)return null;
  const context=photoCode==="waterlogging"?" · Pilot":photoCode==="open_drain"?" · Experimental":"";
  const cue=photoCode==="garbage"?"Visible waste alone does not establish dumping.":
    photoCode==="waterlogging"?"Check that the water is on the road, not just a reflection.":
    photoCode==="open_drain"?"Check for a missing cover or exposed opening. Stay away from the edge.":
    photoCode==="road_damage"?"Check that the damaged road surface is visible.":"";
  return <section className="scene-review" aria-label="Evidence comparison" data-state={state}>
    <strong><ScanLine size={19}/> Category check</strong>
    <div className="scene-pair">
      <div><small><FileText size={15}/> Description</small>{codes.map(label).join(", ")||"No clear match"}</div>
      <div><small><Camera size={15}/> Photo</small>{state==="pending"?"Analysing…":photoCode?label(photoCode)+context:
        state==="low_contrast"?"Low contrast":state==="offline"||state==="disabled"?"Unavailable":"No clear match"}</div>
    </div>
    <p role="status">{state==="pending"?"Comparing the photo with its mirrored view…":
      state==="offline"?"Photo check unavailable. You can continue with the text or retry.":
      state==="disabled"?"Photo matching is off. Use the description.":
      !photoCode?"The photo gives no reliable suggestion. Use the description or check the service list.":
      mode==="agree"?"Text and photo agree. Check the category before submitting.":
      mode==="overlap"?"The photo matches one of the issues in the text. File separate reports for other issues.":
      mode==="conflict"?"The photo and description suggest different services. Review both before continuing.":
      "The photo suggests a service. Confirm it describes your issue."}</p>
    {cue&&<small>{cue}</small>}
    {state==="offline"&&<button type="button" className="btn btn-secondary" onClick={scene.retry}>Retry photo check</button>}
    {photoCode&&<div className="scene-choices">
      {[...new Set([...codes,photoCode])].map(c=><button type="button" key={c} className="btn btn-secondary" aria-pressed={selected===c} onClick={()=>choose(c)}>
        {selected===c?"Selected · ":"Use "}{label(c)}
      </button>)}
    </div>}
    {selected&&<div className="scene-verdict">Report category · {label(selected)}</div>}
  </section>
}
