import Link from "next/link";
import {Wordmark} from "./Wordmark";

export function AccountIntro(){
  return <aside className="account-intro">
    <Wordmark href="/" size={36} inverted/>
    <div>
      <h2>Public grievance redressal</h2>
      <p>Use fictional details and a unique test password. This portal does not send reports to municipal offices.</p>
      <Link href="/track">Track a report without signing in</Link>
    </div>
  </aside>
}
