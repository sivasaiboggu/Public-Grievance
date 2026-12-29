"use client";

import { useEffect } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, CircleDot, Droplets, Landmark, Milestone, Trash2 } from "lucide-react";
import { getStoredAuth, getRoleHomePath } from "../lib/auth";
import styles from "./portal.module.css";

const services = [
  [Milestone, "Road damage", "Potholes, cracks and broken road edges"],
  [Trash2, "Waste collection", "Dumped waste and overflowing bins"],
  [Droplets, "Waterlogging", "Standing water on public roads"],
  [CircleDot, "Open drains", "Missing or broken manhole covers"],
] as const;

export default function Portal() {
  const router = useRouter();
  useEffect(() => {
    const auth = getStoredAuth();
    if (auth?.access_token && auth.user?.role) router.replace(getRoleHomePath(auth.user.role));
  }, [router]);

  return (
    <div className={styles.portal}>
      <div className={styles.utility}><div className={styles.wrap}>
        <span>Municipal services · Demonstration portal</span>
        <a href="#services">Skip to services</a>
      </div></div>
      <header className={styles.wrap}>
        <div className={styles.identity}><Landmark aria-hidden size={38} /><div>GrievanceGrid<small>Public grievance redressal</small></div></div>
        <Link href="/sign-in" className={styles.signIn}>Sign in <ArrowRight size={18}/></Link>
      </header>
      <main>
        <section className={styles.hero}>
          <div className={styles.wrap}>
            <div>
              <span className={styles.kicker}>Citizen services</span>
              <h1>Report a problem in your neighbourhood</h1>
              <p>Describe the issue, mark its location and follow the work with your tracking ID.</p>
              <div className={styles.actions}>
                <Link href="/sign-up">Create a citizen account <ArrowRight size={18}/></Link>
                <Link href="/sign-in">Sign in to report or track</Link>
              </div>
            </div>
            <aside>
              <h2>Before you begin</h2>
              <ol>
                <li>Note the street and a nearby landmark.</li>
                <li>Take a photo only if it is safe.</li>
                <li>File a separate report for each issue.</li>
              </ol>
            </aside>
          </div>
        </section>
        <section id="services" className={styles.wrap} tabIndex={-1}>
          <h2>What you can report</h2>
          <ul className={styles.services}>
            {services.map(([Icon, name, detail]) => <li key={name}><Icon aria-hidden size={27}/><h3>{name}</h3><p>{detail}</p></li>)}
          </ul>
          <div className={styles.note}><strong>For demonstration only.</strong> Reports entered here do not reach a municipal office. Use sample details and keep personal information out of photos.</div>
        </section>
      </main>
      <footer className={styles.wrap}><span>GrievanceGrid · Academic project</span><Link href="/credits">Photo credits</Link></footer>
    </div>
  );
}
