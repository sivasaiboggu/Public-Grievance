import Link from "next/link";
import {notFound} from "next/navigation";
import {Wordmark} from "../../components/Wordmark";
import {portalMessages} from "../../lib/portal-messages";

const pages:Record<string,string>={
 about:"GrievanceGrid is an academic demonstration of how a resident, field team and reviewing officers can follow a civic issue together. Reports stay in the demonstration.",
 contact:"For a real civic issue, use your municipality’s official contact channel. In an emergency in India call 112. For software problems, use the project issue tracker and omit personal information.",
 privacy:"Use fictional details. The demonstration stores your account, description, location and uploaded evidence for review. Anyone with the tracking ID can see dates and status. Demo storage may reset. Avoid personal or sensitive photos.",
 terms:"Use the demonstration for learning. It cannot dispatch crews, contact emergency services or issue official decisions. Use only photographs you have permission to share.",
 accessibility:"Use the display controls on the home page or your browser’s zoom. The tracking form is keyboard accessible. Accessibility testing is ongoing. Report any barrier on the project issue tracker.",
 help:"Lodge a grievance from your citizen account. Keep the tracking ID. You can appeal a resolution or rejection once within 15 days.",
 sitemap:"Public services and information"
};
export function generateStaticParams(){return Object.keys(pages).map(info=>({info}))}
export default async function Info({params}:{params:Promise<{info:string}>}){
 const {info}=await params;
 if(!Object.hasOwn(pages,info))notFound();
 return <main className="public-sheet"><Wordmark href="/" size={32}/><h1>{info[0].toUpperCase()+info.slice(1)}</h1><p>{pages[info]}</p>
 {["contact","accessibility"].includes(info)&&<a href="https://github.com/sivasaiboggu/Public-Grievance/issues">Project issue tracker</a>}
 {info==="help"&&portalMessages.en.faq.map(([q,a])=><details key={q}><summary>{q}</summary><p>{a}</p></details>)}
 <nav>{["track","sign-in","sign-up","forgot-password","credits",...Object.keys(pages)].filter(k=>k!==info).map(k=><Link key={k} href={"/"+k}>{k.replaceAll("-"," ")}</Link>)}</nav>
 </main>
}
