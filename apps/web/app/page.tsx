"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, CircleDot, Droplets, Landmark, Milestone, Trash2 } from "lucide-react";
import { getStoredAuth, getRoleHomePath } from "../lib/auth";
import { portalMessages } from "../lib/portal-messages";
import styles from "./portal.module.css";

const icons = [Milestone, Trash2, Droplets, CircleDot];

export default function Portal() {
  const router = useRouter();
  const [language, setLanguage] = useState<keyof typeof portalMessages>("en");
  const m = portalMessages[language];
  useEffect(() => {
    const auth = getStoredAuth();
    if (auth?.access_token && auth.user?.role) router.replace(getRoleHomePath(auth.user.role));
  }, [router]);

  return (
    <div className={styles.portal} lang={language}>
      <div className={styles.utility}><div className={styles.wrap}>
        <span>{m.utility}</span>
        <nav><a href="#services">{m.skip}</a>
          <button type="button" lang={language === "en" ? "hi" : "en"}
            onClick={() => setLanguage(language === "en" ? "hi" : "en")}>
            {language === "en" ? "हिन्दी" : "English"}
          </button>
        </nav>
      </div></div>
      <header className={styles.wrap}>
        <div className={styles.identity}><Landmark aria-hidden size={38}/><div>GrievanceGrid<small>{m.subtitle}</small></div></div>
        <Link href="/sign-in" className={styles.signIn}>{m.signIn}<ArrowRight aria-hidden size={18}/></Link>
      </header>
      <main>
        <section className={styles.hero}>
          <div className={styles.wrap}>
            <div>
              <span className={styles.kicker}>{m.kicker}</span>
              <h1>{m.heading}</h1>
              <p>{m.intro}</p>
              <div className={styles.actions}>
                <Link href="/sign-up">{m.create}<ArrowRight aria-hidden size={18}/></Link>
                <Link href="/sign-in">{m.track}</Link>
              </div>
            </div>
            <aside>
              <h2>{m.prepare}</h2>
              <ol>{m.steps.map(step => <li key={step}>{step}</li>)}</ol>
            </aside>
          </div>
        </section>
        <section id="services" className={styles.wrap} tabIndex={-1}>
          <h2>{m.services}</h2>
          <ul className={styles.services}>
            {m.items.map(([name,detail],index) => {
              const Icon = icons[index];
              return <li key={name}><Icon aria-hidden size={27}/><h3>{name}</h3><p>{detail}</p></li>;
            })}
          </ul>
          <div className={styles.note}><strong>{m.notice}. </strong>{m.warning}</div>
        </section>
        <section className={styles.wrap}>
          <h2>{m.help}</h2>
          {m.faq.map(([question,answer]) => <details key={question}>
            <summary>{question}</summary><p>{answer}</p>
          </details>)}
        </section>
      </main>
      <footer className={styles.wrap}><span>GrievanceGrid · {m.notice}</span><Link href="/credits">{m.credits}</Link></footer>
    </div>
  );
}
