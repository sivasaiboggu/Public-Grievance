"use client";

import { useEffect, useState } from "react";
import { statusLabel, type AppealCase } from "@grievancegrid/api-client";
import { getApiClient, showToastError } from "../../../lib/api";

import styles from "./appeals.module.css";

export default function Appeals() {
  const [cases, setCases] = useState<AppealCase[]>();
  const [error, setError] = useState(false);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [query, setQuery] = useState("");
  const results = cases?.filter((item) =>
    [item.tracking_id, item.title, item.description, item.reason, ...item.events.map((event) => event.note)]
      .join(" ")
      .toLocaleLowerCase()
      .includes(query.trim().toLocaleLowerCase()),
  );
  function load() {
    setError(false);
    getApiClient()
      .appeals()
      .then(setCases)
      .catch(() => setError(true));
  }
  useEffect(load, []);
  return (
    <section className={styles.docket}>
      <header>
        <small>APPELLATE OFFICER · INDEPENDENT REVIEW</small>
        <h1>Appeals for review</h1>
        <p>
          Oldest first. Accepting an appeal returns the report to officer review. Upholding the original
          decision leaves its status unchanged.
        </p>
      </header>
      <label>
        Search appeals and case history
        <input
          type="search"
          className="field-input"
          placeholder="Tracking ID, title or case note"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
      </label>
      <p role="status">
        {notice} {cases && !error && `${results?.length} of ${cases.length} pending appeals`}
      </p>
      {error ? (
        <button className="btn-secondary" onClick={load}>
          Retry loading appeals
        </button>
      ) : !cases ? (
        <p>Loading appeals…</p>
      ) : !cases.length ? (
        <p>No pending appeals.</p>
      ) : !results?.length ? (
        <p>No matching appeals.</p>
      ) : (
        results.map((item) => (
          <article className="card" key={item.id}>
            <h2>{item.title}</h2>
            <p>
              {item.tracking_id} · {statusLabel(item.status)} · Filed{" "}
              {new Date(item.filed_at).toLocaleDateString()}
            </p>
            <p>{item.description}</p>
            <details>
              <summary>Case history</summary>
              <ol>
                {item.events.map((e, i) => (
                  <li key={i}>
                    {new Date(e.at).toLocaleString()} · {statusLabel(e.status)} — {e.note}
                  </li>
                ))}
              </ol>
            </details>
            <h3>Reason for appeal</h3>
            <p>{item.reason}</p>
            <form
              onSubmit={async (event) => {
                event.preventDefault();
                const data = new FormData(event.currentTarget);
                const outcome = data.get("outcome") === "accepted" ? "accepted" : "upheld";
                setBusy(true);
                try {
                  await getApiClient().decideAppeal(item.id, outcome, String(data.get("reason")).trim());
                  setCases((current) => current?.filter((c) => c.id !== item.id));
                  setNotice(
                    item.tracking_id +
                      " · " +
                      (outcome === "accepted" ? "Reopened for review" : "Original decision upheld"),
                  );
                  load();
                } catch (err) {
                  showToastError(err);
                } finally {
                  setBusy(false);
                }
              }}
            >
              <label>
                Decision
                <select required className="field-input" name="outcome" defaultValue="">
                  <option value="" disabled>
                    Choose a decision
                  </option>
                  <option value="accepted">Accept appeal and reopen</option>
                  <option value="upheld">Uphold original decision</option>
                </select>
              </label>
              <label>
                Reason shared with the citizen
                <textarea className="field-input" name="reason" minLength={10} maxLength={1500} required />
              </label>
              <button className="btn-primary" disabled={busy}>
                Record decision
              </button>
            </form>
          </article>
        ))
      )}
    </section>
  );
}
