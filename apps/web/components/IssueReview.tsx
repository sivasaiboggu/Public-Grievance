"use client";
import { useState, useEffect } from "react";
import { toast } from "sonner";
import { categories } from "../lib/portal";
import { getStoredAuth } from "../lib/auth";

const labels: Record<string, string> = {
  pending: "Awaiting work",
  resolved: "Resolved",
  partial: "Partially resolved",
  unresolved: "Unresolved",
};
const title = (id: string) =>
  categories.find(([code]) => code === id)?.[1] ?? id;
type Review = {
  revision: number;
  outcomes: Record<string, string>;
  text?: string[];
  rationale?: string;
  consent?: boolean;
  disagreement?: boolean;
  photos?: {
    before?: string[] | null;
    after?: string[] | null;
    similar?: boolean;
  };
};
async function request<T>(
  path: string,
  method = "GET",
  data?: unknown,
  signal?: AbortSignal,
): Promise<T> {
  const res = await fetch(
    (process.env.NEXT_PUBLIC_API_URL ?? "") + "/api/v1/" + path,
    {
      method,
      signal,
      headers: {
        Authorization: "Bearer " + getStoredAuth()?.access_token,
        "Content-Type": "application/json",
      },
      body: data ? JSON.stringify(data) : undefined,
    },
  );
  if (!res.ok) {
    const error = await res.json().catch(() => null);
    throw new Error(
      typeof error?.detail === "string"
        ? error.detail
        : "Could not complete the request. Try again.",
    );
  }
  return res.json();
}
export function DraftHints({
  text,
  category,
}: {
  text: string;
  category: string;
}) {
  const [hints, setHints] = useState<string[]>([]);
  useEffect(() => {
    const ctrl = new AbortController();
    setHints([]);
    const timer = setTimeout(() => {
      if (text.trim().length >= 15)
        request<{ categories: string[] }>(
          "issue-hints",
          "POST",
          { text },
          ctrl.signal,
        )
          .then((r) => setHints(r.categories))
          .catch(() => {});
    }, 650);
    return () => {
      clearTimeout(timer);
      ctrl.abort();
    };
  }, [text]);
  const other = hints.filter((code) => code !== category);
  return other.length ? (
    <p className="hint" role="status">
      Your description may also mention {other.map(title).join(", ")}. Check the
      main category and describe each issue separately. Your selection stays
      unchanged.
    </p>
  ) : null;
}
const describe = (list?: string[] | null) =>
  list === undefined
    ? "No photo"
    : list === null
      ? "Manual check needed"
      : list.length
        ? list.map(title).join(", ")
        : "No clear suggestion";
export function IssueReview({
  tracking,
  primary,
  officer = false,
  onSaved,
}: {
  tracking: string;
  primary: string;
  officer?: boolean;
  onSaved?: () => void;
}) {
  const [review, setReview] = useState<Review>();
  const [choices, setChoices] = useState<Record<string, string>>({});
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const [retry, reload] = useState(0);
  const path = "reports/" + encodeURIComponent(tracking) + "/";
  useEffect(() => {
    const ctrl = new AbortController();
    setFailed(false);
    request<Review>(path + "issues", "GET", undefined, ctrl.signal)
      .then((data) => {
        setReview(data);
        setNote(data.rationale || "");
        setChoices(
          data.revision
            ? data.outcomes
            : { [primary === "manhole" ? "open_drain" : primary]: "pending" },
        );
      })
      .catch(() => {
        if (!ctrl.signal.aborted) setFailed(true);
      });
    return () => ctrl.abort();
  }, [path, primary, retry]);
  if (failed)
    return (
      <p role="alert">
        Issue review unavailable.{" "}
        <button className="btn-secondary" onClick={() => reload(retry + 1)}>
          Retry
        </button>
      </p>
    );
  if (!review) return <p role="status">Loading issue review…</p>;
  async function save() {
    if (!review) return;
    setBusy(true);
    try {
      if (officer) {
        const result = await request<{ revision: number }>(
          path + "issues",
          "POST",
          {
            revision: review.revision,
            outcomes: choices,
            rationale: note.trim(),
          },
        );
        setReview({ ...review, revision: result.revision, outcomes: choices });
        onSaved?.();
        toast.success("Issue review saved. Report status is unchanged.");
      } else {
        const result = await request<{ consent: boolean }>(
          path + "research",
          "PUT",
          { enabled: !review.consent },
        );
        setReview({ ...review, consent: result.consent });
        toast.success(
          result.consent
            ? "Research sharing enabled."
            : "Research sharing disabled.",
        );
      }
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Try again.");
    } finally {
      setBusy(false);
    }
  }
  if (!officer)
    return (
      <section className="issue-review">
        <h3>Issue review</h3>
        {!review.revision && <p>Waiting for an officer to check the issues.</p>}
        {Object.entries(review.outcomes).map(([id, value]) => (
          <div key={id}>
            <strong>{title(id)}</strong> · {labels[value]}
          </div>
        ))}
        <details>
          <summary>Research sharing · {review.consent ? "On" : "Off"}</summary>
          <label>
            <input
              type="checkbox"
              disabled={busy}
              checked={!!review.consent}
              onChange={save}
            />{" "}
            Share category labels and officer outcomes for academic research.
          </label>
          <p>
            Optional. Exports exclude photos, names, notes, reference numbers
            and locations. Turning this off excludes your report from future
            exports.
          </p>
        </details>
      </section>
    );
  return (
    <section className="issue-review">
      <h3>Review individual issues</h3>
      <p>
        Advisory matches only. Waterlogging is a pilot and manhole detection is
        experimental.
      </p>
      <div className="hint">
        <div>Text · {describe(review.text)}</div>
        <div>Before · {describe(review.photos?.before)}</div>
        <div>After · {describe(review.photos?.after)}</div>
        {review.disagreement && (
          <strong>Text and photo differ. Check both.</strong>
        )}
        {review.photos?.similar && (
          <strong>Photos look similar. Check for reused evidence.</strong>
        )}
      </div>
      <p>
        Check the evidence yourself. An absent match does not prove a repair.
      </p>
      {categories.map(([code, name]) => (
        <label key={code}>
          {name}
          <select
            value={choices[code] || ""}
            onChange={(e) => {
              const next = { ...choices };
              if (e.target.value) next[code] = e.target.value;
              else delete next[code];
              setChoices(next);
            }}
          >
            <option value="">Not reported</option>
            {Object.entries(labels).map(([value, label]) => (
              <option value={value} key={value}>
                {label}
              </option>
            ))}
          </select>
        </label>
      ))}
      <label>
        Reason for decision
        <textarea
          value={note}
          minLength={8}
          maxLength={500}
          onChange={(e) => setNote(e.target.value)}
          placeholder="Describe the evidence in at least 8 characters."
        />
      </label>
      <button
        type="button"
        className="btn-secondary"
        onClick={save}
        disabled={
          busy || note.trim().length < 8 || !Object.keys(choices).length
        }
      >
        {busy ? "Saving…" : "Save issue review"}
      </button>
    </section>
  );
}
export function ResearchExport() {
  return (
    <button
      type="button"
      className="btn-secondary"
      onClick={async () => {
        try {
          const data = await request<unknown[]>("admin/research/labels");
          if (!data.length) {
            toast.info("No reviewed reports have research consent yet.");
            return;
          }
          const link = document.createElement("a");
          link.href = URL.createObjectURL(
            new Blob([JSON.stringify(data)], { type: "application/json" }),
          );
          link.download = "reviewed-labels.json";
          link.click();
          setTimeout(() => URL.revokeObjectURL(link.href), 5000);
        } catch {
          toast.error("Could not export research labels.");
        }
      }}
    >
      Export consented labels
    </button>
  );
}
