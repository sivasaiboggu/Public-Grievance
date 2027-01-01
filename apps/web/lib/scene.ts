import {useEffect,useState} from "react";
import {getStoredAuth} from "./auth";

type Outcome={state:"match";code:string}|{state:"pending"|"disabled"|"uncertain"|"low_contrast"|"offline"};
type Preview=Outcome & {file:File;attempt:number};

async function thumbnail(file:File){
  const bitmap=await createImageBitmap(file);
  try{
    const canvas=document.createElement("canvas");
    canvas.width=canvas.height=224;
    const ctx=canvas.getContext("2d");
    if(!ctx)throw new Error();
    ctx.imageSmoothingQuality="high";
    ctx.drawImage(bitmap,0,0,224,224);
    return await new Promise<Blob>((resolve,reject)=>canvas.toBlob(blob=>blob?resolve(blob):reject(),"image/png"));
  }finally{bitmap.close()}
}

export function useScene(file:File|null){
  const [attempt,retry]=useState(0);
  const [saved,save]=useState<Preview>();
  useEffect(()=>{
    if(!file)return;
    const controller=new AbortController();
    let active=true;
    const timeout=window.setTimeout(()=>{
      controller.abort();
      if(active)save({file,attempt,state:"offline"});
    },15000);
    async function predict(photo:File):Promise<Outcome>{
      const token=getStoredAuth()?.access_token;
      if(!token)throw new Error();
      const data=new FormData();
      data.append("file",await thumbnail(photo),"preview.png");
      const response=await fetch((process.env.NEXT_PUBLIC_API_URL??"")+"/api/v1/topics/photo",{
        method:"POST",body:data,headers:{Authorization:"Bearer "+token},signal:controller.signal,
      });
      if(!response.ok)throw new Error();
      const result=await response.json();
      if(result.state==="match"&&typeof result.code==="string")return {state:"match",code:result.code};
      if(result.state==="disabled"||result.state==="uncertain"||result.state==="low_contrast")return {state:result.state};
      throw new Error();
    }
    predict(file).then(result=>{
      if(active&&!controller.signal.aborted)save({file,attempt,...result});
    }).catch(()=>{if(active)save({file,attempt,state:"offline"})}).finally(()=>window.clearTimeout(timeout));
    return ()=>{active=false;window.clearTimeout(timeout);controller.abort()};
  },[file,attempt]);
  const result:Outcome|undefined=!file?undefined:saved?.file===file&&saved.attempt===attempt?saved:{state:"pending"};
  return {result,retry:()=>retry(n=>n+1)};
}

export function combine(codes:string[],image:string){
  const text=codes.length===1?codes[0]:"";
  if(!image)return {code:text,mode:"text"};
  if(!codes.length)return {code:image,mode:"image"};
  if(codes.includes(image))return {code:image,mode:codes.length===1?"agree":"overlap"};
  return {code:text,mode:"conflict"};
}
