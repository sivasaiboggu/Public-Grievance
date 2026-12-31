"use client";
import {useState} from "react";
import Link from "next/link";
import {portalMessages} from "../lib/portal-messages";

const entries=[...portalMessages.en.faq,
 ["How can I appeal a decision?","Open your resolved or rejected report and choose File an appeal within 15 days. Only one appeal is allowed per report."],
 ["Can I save a draft?","Choose Save a draft on your personal device. Reopen the form within 24 hours. Reattach photos before submitting."],
 ["How do I track a report?","Open Track status and enter the tracking ID printed on the acknowledgement. Sign in for details."],
 ["How can I change my password?","Use Forgot password from the sign-in page. Reset links require a configured email service."]];
export function HelpSearch(){
 const [question,ask]=useState("");
 const words=question.toLowerCase().match(/[a-z]{3,}/g)?.filter(w=>!["how","can","the","what","where","are","for","with","report","does","when","why","and","you","your","about","get","from","this","that"].includes(w))??[];
 const matches=!question.trim()?entries:entries.filter(([q,a])=>words.some(w=>(q+" "+a).toLowerCase().includes(w)));
 return <section>
   <label>Search portal help<input className="field-input" type="search" value={question} onChange={e=>ask(e.target.value)} placeholder="Try appeal, draft or tracking"/></label>
   <p role="status">{matches.length?matches.length+" help topics":"No matching guidance."}</p>
   {!matches.length&&<Link href="/contact">Contact and emergency information</Link>}
   {matches.map(([q,a])=><details key={q} open={Boolean(question.trim())}><summary>{q}</summary><p>{a}</p></details>)}
 </section>
}
