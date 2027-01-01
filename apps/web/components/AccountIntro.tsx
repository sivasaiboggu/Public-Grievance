import CivicScene from "../app/CivicScene";
import Link from "next/link";
import {Wordmark} from "./Wordmark";

export function AccountIntro(){
  return <aside className="account-intro">
    <Wordmark href="/" size={36} inverted/>
    <div>
      <h2>Report a local issue</h2>
      <p>Describe the issue and we’ll suggest the service. Follow updates with your tracking ID. Sample reports stay on this portal.</p>
      <Link href="/track">Track a report without signing in</Link>
    </div>
    <div className="account-scene"><CivicScene/></div>
  </aside>
}
