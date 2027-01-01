import {portalMessages,type Language} from "./portal-messages";
export type Reply={answer:string;href:string;label:string};
type Example=Reply & {terms:string};
const examples:Example[]=[];
function topic(terms:string,answer:string,href="/help",label="Read portal help"){
  examples.push({terms,answer,href,label});
}
const faq=portalMessages.en.faq;
topic("track tracking status progress update updates timeline number receipt reference acknowledgement id",faq[0][1]+" For public status, enter your tracking ID on the tracking page.","/track","Track status");
topic("wrong incorrect change prediction category service correct classification match predicted","Write a title and a description first. Use Correct this match to change a suggestion. If nothing matches, open Browse services.");
topic("close closed closure complete completed resolved decides decision review officer evidence",faq[2][1]);
topic("appeal appeals rejected rejection dispute dissatisfied challenge reopen resolution","Open the resolved or rejected report and choose File an appeal. Explain the problem within 15 days. Only one appeal is allowed per report.","/citizen","My reports");
topic("draft drafts save later resume restore offline","Turn on Save a draft on a personal device. Return within 24 hours in the same browser and account. Reattach the photo before submitting.");
topic("photo photos picture pictures image upload attachment camera unsafe safely evidence jpeg png","Use a JPEG or PNG up to 8 MiB. Avoid faces, number plates and documents. If a photo is unsafe, use the safety option and explain why.");
topic("login password forgot credentials register account signup sign email demo sample","Open Sample sign-in details and choose a profile. Sample citizen sessions start fresh. Staff exercises use fictional cases. Email recovery is off in this demo.","/sign-in","Open sign-in");
topic("location map coordinates gps landmark address latitude longitude","Mark the location on the map or enter coordinates manually. Add a street or landmark so the team can find it.");
topic("file lodge complain write submit create new raise complaint grievance issue problem start reporting","Start with a short title and at least 20 characters describing one issue. Mark its location, attach a safe photo if available, then review and submit.","/citizen/report","Start a report");
topic("privacy private personal sensitive data phone details information","Use fictional details in this demo. Leave out phone numbers, identity documents and private addresses. The portal does not forward reports to a municipality.","/privacy","Privacy");
topic("emergency danger urgent ambulance fire immediate","This portal cannot dispatch help. For immediate danger in India, call 112.","/contact","Contact information");
for (const [i,terms] of ["pothole potholes road cracked asphalt","garbage rubbish trash waste litter bin","waterlogging flooded flooding waterlogged stagnation","manhole uncovered open drain","streetlight streetlights lamp lighting light lights","supply pipe leak leaking leakage","sewage blocked drainage sewer","bench property bus shelter"].entries()){
 const name=i<4?portalMessages.en.items[i][0]:portalMessages.en.extra[i-4];
 topic(terms,"Possible service: "+name+". Describe where the issue is, when it began and what is affected. The report form checks available services.","/citizen/report","Start a report");
}
for(const [code,m] of Object.entries(portalMessages)){
 if(code==="en")continue;
 m.faq.forEach(([q,a],i)=>topic(q,a,i===0?"/track":"/help",i===0?m.track:m.help));
}
// Local TF-IDF nearest-neighbour retrieval over reviewed guidance only.
const stop=new Set("how what can the and for my you help with when where this have from report that are please about get want need should which who complaint complaints question portal".split(" "));
function tokens(s:string){
 return Array.from(new Set((s.normalize("NFC").toLowerCase().match(/[\p{L}\p{M}]+/gu)??[]).filter(w=>w.length>2&&!stop.has(w))));
}
const corpus=examples.map(e=>tokens(e.terms));
const idf=new Map([...new Set(corpus.flat())].map(t=>[t,Math.log((1+corpus.length)/(1+corpus.filter(c=>c.includes(t)).length))+1]));
const weight=(t:string)=>(idf.get(t)??1)**2;
const norm=(t:string[])=>Math.sqrt(t.reduce((a,w)=>a+weight(w),0))||1;
export function reply(question:string,lang:Language):Reply{
 const normalized=question.trim().toLowerCase().replace(/\bregister (?:a |my )?(?:complaint|grievance|report)\b/g,"file complaint").replace(/\bpot holes?\b/g,"pothole")
   .replace(/\b(standing water|water logging|water stagnation)\b/g,"waterlogging")
   .replace(/\bsign[ -]?in\b/g,"login");
 if(/^(hi|hey|hello|namaste|who are you|what is your name|help|help with my report)[!?. ]*$/.test(normalized))return {answer:"Hello! I can help with reports, photos, tracking and appeals. What would you like to do?",href:"/help",label:"Read portal help"};
 if(/\b(?:my case|my reports|my complaints)\b/.test(normalized)&&/\b(?:open|access|find|see|view)\b/.test(normalized))return {answer:faq[0][1],href:"/citizen",label:"My reports"};
 if(/\b(?:when|how long|deadline|due date)\b/.test(normalized)&&/\b(?:closed|resolved|done|finished|fixed|takes?|resolution|deadline|due date)\b/.test(normalized))return {answer:"The service directory lists target hours. For an individual report, check its timeline. I can’t promise a completion date.",href:"/track",label:"Track status"};
 const q=tokens(normalized);
 const ranked=corpus.map((terms,i)=>({i,score:q.reduce((a,t)=>a+(terms.includes(t)?weight(t):0),0)/(norm(q)*norm(terms))})).sort((a,b)=>b.score-a.score);
 const best=ranked[0];
 const exact=portalMessages[lang].faq.findIndex(([prompt])=>prompt===question);
 if(exact>=0)return {answer:portalMessages[lang].faq[exact][1],href:exact===0?"/track":"/help",label:exact===0?portalMessages[lang].track:portalMessages[lang].help};
 if(best.score<.19||best.score-ranked[1].score<.015)
   return {answer:"I couldn’t find a clear answer in portal help. Try one topic, such as tracking, photos or appeals.",href:"/contact",label:"Contact information"};
 const e=examples[best.i];
 return {answer:e.answer,href:e.href,label:e.label};
}
