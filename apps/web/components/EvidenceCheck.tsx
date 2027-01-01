"use client";
import {useEffect,useState} from "react";
import {ScanEye} from "lucide-react";

// Advisory only. Inspect a tiny copy in memory, never change the submitted file.
export function EvidenceCheck({photo}:{photo:File}){
 const [result,show]=useState<{file:File;message:string}>();
 useEffect(()=>{
   let active=true;
   async function inspect(){
     const bitmap=await createImageBitmap(photo);
     try{
       const canvas=document.createElement("canvas");
       canvas.width=96;canvas.height=96;
       const ctx=canvas.getContext("2d",{willReadFrequently:true});
       if(!ctx)throw new Error();
       ctx.drawImage(bitmap,0,0,96,96);
       const pixels=ctx.getImageData(0,0,96,96).data;
       let sum=0,squares=0;
       for(let i=0;i<pixels.length;i+=4){
         const y=.2126*pixels[i]+.7152*pixels[i+1]+.0722*pixels[i+2];
         sum+=y;squares+=y*y;
       }
       const mean=sum/9216;
       const warnings=[];
       if(Math.min(bitmap.width,bitmap.height)<320)warnings.push("Small image. Details may be hard to see.");
       if(mean<45)warnings.push("Very dark. Try better lighting if safe.");
       else if(mean>225)warnings.push("Very bright. Check for glare.");
       else if(Math.sqrt(Math.max(0,squares/9216-mean*mean))<18)warnings.push("Low contrast. Check whether the issue is visible.");
       if(active)show({file:photo,message:bitmap.width+" × "+bitmap.height+" · "+(warnings.join(" ")||"No size, brightness or contrast warning.")});
     }finally{bitmap.close()}
   }
   inspect().catch(()=>{if(active)show({file:photo,message:"Automatic check unavailable. Review the preview manually."})});
   return ()=>{active=false};
 },[photo]);
 return <div className="topic-result" role="status"><strong><ScanEye size={16}/> Photo check on this device</strong><div>{result?.file===photo?result.message:"Checking photo…"}</div></div>
}
