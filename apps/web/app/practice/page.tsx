"use client";
import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { ArrowLeft, ClipboardList, HardHat, ChartColumn, Scale, Settings2 } from "lucide-react";
import {
  roles,
  services,
  teams,
  stages,
  seed,
  storageKey,
  type Exercise,
  type Job,
} from "../../lib/practice";
import { Wordmark } from "../../components/Wordmark";
import styles from "./work.module.css";

const icons = [ClipboardList, HardHat, ChartColumn, Scale, Settings2];
type Role = (typeof roles)[number];

export default function Practice() {
  const router = useRouter();
  const [role, setRole] = useState<Role>();
  const [state, setState] = useState(seed);
  const [message, announce] = useState("");
  useEffect(() => {
    try {
      const found = roles.find((r) => r.id === sessionStorage.getItem("gg-practice"));
      if (found && process.env.NEXT_PUBLIC_DISPOSABLE_DEMO === "1") {
        const raw = sessionStorage.getItem(storageKey);
        if (raw) setState(JSON.parse(raw));
        setRole(found);
        return;
      }
    } catch {
      /* Storage is required. */
    }
    router.replace("/sign-in");
  }, [router]);
  if (!role)
    return (
      <main className="public-sheet" role="status">
        Opening workspace…
      </main>
    );
  function change(next: Role) {
    try {
      sessionStorage.setItem("gg-practice", next.id);
      setRole(next);
      announce("");
    } catch {
      announce("Storage unavailable. Your role did not change.");
    }
  }
  function save(next: Exercise, notice: string) {
    try {
      sessionStorage.setItem(storageKey, JSON.stringify(next));
      setState(next);
      announce(notice);
    } catch {
      announce("Could not save this change. Check browser storage.");
    }
  }
  const Icon = icons[roles.indexOf(role)];
  return (
    <main className={styles.desk}>
      <header>
        <Wordmark href="/" />
        <button
          className="btn-secondary"
          onClick={() => {
            sessionStorage.removeItem("gg-practice");
            sessionStorage.removeItem(storageKey);
            router.replace("/sign-in");
          }}
        >
          <ArrowLeft size={16} /> Sign out
        </button>
      </header>
      <div className={styles.banner}>
        <Icon size={36} />
        <div>
          <small>STAFF PRACTICE · FICTIONAL DATA</small>
          <h1>{role.name}</h1>
          <p>{role.task}</p>
        </div>
      </div>
      <nav aria-label="Switch practice role">
        {roles.map((r) => (
          <button key={r.id} aria-pressed={role === r} onClick={() => change(r)}>
            {r.name}
          </button>
        ))}
      </nav>
      <p className={styles.notice}>
        Switch roles to follow the same sample cases. Changes stay in this tab until sign-out. Do not enter
        personal information.
      </p>
      <div role="status" className={styles.status}>
        {message}
      </div>
      <Workspace key={role.id} role={role} state={state} save={save} />
    </main>
  );
}

function Workspace({
  role,
  state,
  save,
}: {
  role: Role;
  state: Exercise;
  save: (s: Exercise, msg: string) => void;
}) {
  const { jobs, routes, changes } = state;
  const [selected, select] = useState<number>();
  const [query, search] = useState("");
  const [lateOnly, filter] = useState(false);
  const due = (j: Job) => routes[j.service].hours - j.age;
  const open = jobs.filter((j) => j.stage !== "closed");
  const late = open.filter((j) => due(j) < 0);
  const queue = jobs
    .map((j, id) => ({ ...j, id }))
    .filter((j) => {
      switch (role.id) {
        case "field":
          return j.stage === "assigned" || j.stage === "visit";
        case "appeals":
          return j.stage === "appeal";
        case "senior":
          return j.stage !== "closed" && (!lateOnly || due(j) < 0);
        default:
          return (
            (j.stage === "new" || j.stage === "review") &&
            (j.title + " " + j.place).toLowerCase().includes(query.toLowerCase().trim())
          );
      }
    })
    .sort((a, b) => due(a) - due(b));
  const job = queue.find((j) => j.id === selected) ?? queue[0];
  function update(patch: Partial<Job>, action: string, note: string) {
    const history = [...job.history, role.name + " · " + action + " — " + note];
    save(
      { ...state, jobs: jobs.map((item, i) => (i === job.id ? { ...item, ...patch, history } : item)) },
      job.title + " · " + action,
    );
  }
  if (role.id === "admin")
    return (
      <>
        <h2>Service directory</h2>
        <div className={styles.cards}>
          {routes.map((route, i) => (
            <form
              key={i}
              onSubmit={(e) => {
                e.preventDefault();
                const data = new FormData(e.currentTarget);
                const team = String(data.get("team")),
                  hours = Number(data.get("hours"));
                if (!teams.includes(team) || !Number.isInteger(hours) || hours < 1 || hours > 720) return;
                const change = services[i] + " · " + team + " · " + hours + " h";
                save(
                  {
                    ...state,
                    routes: routes.map((old, k) => (k === i ? { team, hours } : old)),
                    changes: [change, ...changes],
                  },
                  "Updated " + change,
                );
              }}
            >
              <h3>{services[i]}</h3>
              <small>{open.filter((j) => j.service === i).length} open reports</small>
              <label>
                Default team
                <select name="team" defaultValue={route.team}>
                  {teams.map((t) => (
                    <option key={t}>{t}</option>
                  ))}
                </select>
              </label>
              <label>
                Target hours
                <input type="number" name="hours" required min={1} max={720} defaultValue={route.hours} />
              </label>
              <button className="btn-primary">Save service</button>
            </form>
          ))}
        </div>
        <p>Targets apply to open samples. Team defaults apply to new assignments only.</p>
        <h2>Directory history</h2>
        {changes.length ? (
          <ol>
            {changes.map((c, i) => (
              <li key={i}>{c}</li>
            ))}
          </ol>
        ) : (
          <p>No changes recorded.</p>
        )}
      </>
    );
  return (
    <>
      {role.id === "senior" && (
        <>
          <div className={styles.cards}>
            {[
              ["Open reports", open.length],
              ["Past target", late.length],
              ["Closed", jobs.length - open.length],
            ].map(([k, n]) => (
              <article key={k}>
                <small>{k}</small>
                <strong className={styles.number}>{n}</strong>
              </article>
            ))}
          </div>
          <h2>Team workload</h2>
          {[...teams, "Unassigned"].map((t) => {
            const n = open.filter((j) => (j.team ?? "Unassigned") === t).length;
            return (
              <div key={t} className={styles.bar}>
                {t}
                <progress aria-label={t} value={n} max={jobs.length} />
                {n}
              </div>
            );
          })}
          <button aria-pressed={lateOnly} onClick={() => filter(!lateOnly)}>
            Past target only
          </button>
        </>
      )}
      {role.id === "officer" && (
        <label className={styles.find}>
          Search incoming reports
          <input
            type="search"
            placeholder="Street or issue"
            value={query}
            onChange={(e) => search(e.target.value)}
          />
        </label>
      )}
      <h2>
        {
          {
            field: "Site visits",
            officer: "Review queue",
            senior: "Follow-up register",
            appeals: "Appeals docket",
          }[role.id]
        }{" "}
        · {queue.length}
      </h2>
      {!job ? (
        <article>No matching cases in this queue.</article>
      ) : (
        <div className={role.id === "field" ? styles.visits : styles.split}>
          <div className={styles.queue}>
            {queue.map((j) => (
              <button key={j.id} aria-pressed={job.id === j.id} onClick={() => select(j.id)}>
                <small>
                  GG-{101 + j.id} · {stages[j.stage]}
                </small>
                <b>{role.id === "field" ? j.place : j.title}</b>
                <span>
                  {role.id === "field" ? j.title : j.place} · {Math.abs(due(j))} h{" "}
                  {due(j) < 0 ? "late" : "left"}
                </span>
              </button>
            ))}
          </div>
          <article key={job.id + job.stage + job.history.length}>
            <small>
              {job.place} · {job.team ?? "Unassigned"} · {job.age} h since filing
            </small>
            <h2>{job.title}</h2>
            <p>{job.detail}</p>
            {job.finding && (
              <blockquote>
                <b>{job.stage === "appeal" ? "Original decision" : "Site finding"}</b>
                <p>{job.finding}</p>
              </blockquote>
            )}
            {job.objection && (
              <blockquote>
                <b>Citizen objection</b>
                <p>{job.objection}</p>
              </blockquote>
            )}
            {job.followUp && (
              <p>
                <b>Supervisor follow-up</b> · {job.followUp}
              </p>
            )}
            <Decision job={job} role={role.id} team={routes[job.service].team} update={update} />
            {job.history.length > 0 && (
              <details>
                <summary>Case history ({job.history.length})</summary>
                <ol>
                  {job.history.map((s, i) => (
                    <li key={i}>{s}</li>
                  ))}
                </ol>
              </details>
            )}
          </article>
        </div>
      )}
    </>
  );
}

function Decision({
  job,
  role,
  team,
  update,
}: {
  job: Job;
  role: string;
  team: string;
  update: (patch: Partial<Job>, action: string, note: string) => void;
}) {
  const [note, write] = useState("");
  const [unit, assign] = useState(team);
  if (role === "field" && job.stage === "assigned")
    return (
      <button
        className="btn-primary"
        onClick={() => update({ stage: "visit" }, "Visit started", job.place)}
      >
        Start site visit
      </button>
    );
  function action(title: string, patch: Partial<Job>) {
    return (
      <button
        className="btn-primary"
        disabled={note.trim().length < 5}
        onClick={() => update(patch, title, note.trim())}
      >
        {title}
      </button>
    );
  }
  return (
    <>
      {role === "officer" && job.stage === "new" && (
        <label>
          Assign to team
          <select value={unit} onChange={(e) => assign(e.target.value)}>
            {teams.map((t) => (
              <option key={t}>{t}</option>
            ))}
          </select>
        </label>
      )}
      <label>
        {
          {
            officer: "Decision reason",
            field: "Work completed on site",
            senior: "Follow-up instruction",
            appeals: "Written appeal decision",
          }[role]
        }
        <textarea
          rows={3}
          maxLength={500}
          placeholder="Enter at least five characters"
          value={note}
          onChange={(e) => write(e.target.value)}
        />
      </label>
      <div className={styles.actions}>
        {role === "field" && action("Send work for review", { stage: "review", finding: note.trim() })}
        {role === "senior" && action("Record follow-up", { followUp: note.trim() })}
        {role === "officer" &&
          (job.stage === "new" ? (
            action("Assign to " + unit, { stage: "assigned", team: unit })
          ) : (
            <>
              {action("Approve and close", { stage: "closed" })}
              {action("Return to field", { stage: "assigned" })}
            </>
          ))}
        {role === "appeals" && (
          <>
            {action("Reopen for review", { stage: "new", team: undefined })}
            {action("Uphold decision", { stage: "closed" })}
          </>
        )}
      </div>
    </>
  );
}
