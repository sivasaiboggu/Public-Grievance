"use client";
import { useRef, useState } from "react";
import { useRouter } from "next/navigation";
import {
  ArrowRight,
  ChevronRight,
  CircleDot,
  Construction,
  FilePenLine,
  MapPin,
  Menu,
  Plus,
  Search,
  Trash2,
  UserRound,
  Waves,
  X,
} from "lucide-react";
import { Wordmark } from "../components/Wordmark";
import { getStoredAuth, getRoleHomePath } from "../lib/auth";
import {
  categories,
  destination,
  intentKey,
  questions,
  steps,
} from "../lib/portal";

const icons = [Construction, Trash2, Waves, CircleDot];
export default function Portal() {
  const router = useRouter();
  const modal = useRef<HTMLDialogElement>(null);
  const [menu, open] = useState(false);
  const [scale, resize] = useState(100);
  const [code, setCode] = useState("");
  const [invalid, warn] = useState(false);
  function start(action: string) {
    sessionStorage.setItem(intentKey, action);
    const auth = getStoredAuth();
    modal.current?.close();
    router.push(
      auth
        ? destination(auth.user.role, getRoleHomePath(auth.user.role))
        : "/sign-in",
    );
  }
  return (
    <div className="portal" id="top">
      <header>
        <div className="utility">
          <div className="bound">
            <span>
              <MapPin size={15} /> Kochi, Kerala <i /> Academic demo
            </span>
            <div>
              <a href="#main">Skip to content</a>
              {[90, 100, 115].map((n, i) => (
                <button
                  key={n}
                  aria-label={
                    ["Smaller text", "Default text", "Larger text"][i]
                  }
                  aria-pressed={scale === n}
                  onClick={() => {
                    resize(n);
                    document.documentElement.style.fontSize = n + "%";
                  }}
                >
                  {["A−", "A", "A+"][i]}
                </button>
              ))}
            </div>
          </div>
        </div>
        <div className="mast bound">
          <Wordmark />
          <nav
            aria-label="Main"
            id="links"
            className={menu ? "expanded" : ""}
            onClick={() => open(false)}
          >
            <a href="#top" aria-current="page">
              Home
            </a>
            <a href="#services">Services</a>
            <a href="#process">How it works</a>
            <a href="#help">FAQs</a>
          </nav>
          <button className="btn-primary login" onClick={() => start("")}>
            <UserRound size={18} /> Sign in
          </button>
          <button
            className="btn-ghost hamburger"
            aria-label="Toggle navigation"
            aria-controls="links"
            aria-expanded={menu}
            onClick={() => open(!menu)}
          >
            {menu ? <X /> : <Menu />}
          </button>
        </div>
      </header>
      <main id="main" tabIndex={-1}>
        <section className="waterfront">
          <div className="bound">
            <div className="intro">
              <span className="kicker">Citizen services</span>
              <h1>
                Public Grievance
                <br />
                Redressal Portal
              </h1>
              <p>
                Report a civic issue in your neighbourhood and track the work
                from submission to resolution.
              </p>
              <div className="actions">
                <button className="btn-primary" onClick={() => start("file")}>
                  <FilePenLine size={19} />
                  Lodge grievance
                </button>
                <button
                  className="btn-secondary"
                  onClick={() => {
                    warn(false);
                    modal.current?.showModal();
                  }}
                >
                  <Search size={19} />
                  Track status
                </button>
              </div>
            </div>
          </div>
          <div
            className="harbour"
            role="img"
            aria-label="Illustration of a ferry passing the Kochi waterfront"
          />
        </section>
        <section className="bound directory" id="services">
          <h2>Report by category</h2>
          <div className="categories">
            {categories.map(([key, name, summary], i) => {
              const Icon = icons[i];
              return (
                <button key={key} onClick={() => start(key)}>
                  <span>
                    <Icon size={29} strokeWidth={1.65} />
                  </span>
                  <strong>{name}</strong>
                  <small>{summary}</small>
                  <ChevronRight size={20} aria-hidden />
                </button>
              );
            })}
          </div>
        </section>
        <section id="process">
          <div className="bound">
            <h2>How it works</h2>
            <ol>
              {steps.map(([name, detail], i) => (
                <li key={name}>
                  <b>0{i + 1}</b>
                  <h3>{name}</h3>
                  <p>{detail}</p>
                </li>
              ))}
            </ol>
          </div>
        </section>
        <section className="bound" id="help">
          <h2>Frequently asked questions</h2>
          <div>
            {questions.map(([q, a]) => (
              <details key={q}>
                <summary>
                  {q}
                  <Plus size={19} />
                </summary>
                <p>{a}</p>
              </details>
            ))}
          </div>
        </section>
      </main>
      <footer>
        <div className="bound">
          <Wordmark inverted />
          <span>Academic demonstration · No government affiliation</span>
          <a href="#top">Back to top ↑</a>
        </div>
      </footer>
      <dialog ref={modal} aria-labelledby="track-title">
        <button
          className="btn-ghost close"
          aria-label="Close"
          onClick={() => modal.current?.close()}
        >
          <X size={20} />
        </button>
        <h2 id="track-title">Track status</h2>
        <p>
          Enter your reference number, then sign in with the account that filed
          the report.
        </p>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            const value = code.trim().toUpperCase();
            if (!/^GG-[A-Z0-9-]{4,29}$/.test(value)) {
              warn(true);
              return;
            }
            start(value);
          }}
        >
          <label>
            Reference number
            <input
              required
              maxLength={32}
              value={code}
              onChange={(e) => {
                setCode(e.target.value);
                warn(false);
              }}
              placeholder="GG-YYYY-…"
              aria-invalid={invalid}
            />
          </label>
          {invalid && (
            <p role="alert">
              Check the reference number. It should start with GG-.
            </p>
          )}
          <button className="btn-primary">
            Continue <ArrowRight size={18} />
          </button>
        </form>
        <button className="btn-ghost" onClick={() => start("")}>
          Find a report in my account
        </button>
      </dialog>
    </div>
  );
}
