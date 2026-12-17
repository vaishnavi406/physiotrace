"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { EXERCISES } from "@/features/physio/engine";
import { localDay } from "@/features/physio/day";
import { useApi } from "./api";
import { InstructionText } from "./instruction-text";
import { NoteView } from "./session-note";
import type { Prescription, Rep, SessionNote } from "./types";

type Today = {
  prescriptions: Prescription[];
  reps: Rep[];
  clinicians: { id: string; display_name: string }[];
  latest_note: SessionNote | null;
};

// Patient Home: today's exercises with a Start button, and who can see the measurements.
export function PatientHome() {
  const api = useApi();
  const router = useRouter();
  const [data, setData] = useState<Today | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      setData(await api<Today>("/today?day=" + localDay()));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Today's plan could not be loaded.");
    }
  }, [api]);
  useEffect(() => void load(), [load]);

  async function start(plan: Prescription) {
    setBusy(plan.id);
    setError("");
    try {
      const session = await api<{ id: string }>("/sessions", "POST", {
        prescription_id: plan.id,
        timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
      });
      router.push("/patient/session/" + session.id);
    } catch (e) {
      setError(e instanceof Error ? e.message : "The session could not start.");
      setBusy(null);
    }
  }

  async function removeClinician(id: string, name: string) {
    if (!window.confirm(`Stop sharing your measurements with ${name}?`)) return;
    try {
      await api("/clinicians/" + id, "DELETE");
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "The clinician could not be removed.");
    }
  }

  return (
    <>
      <h1>Today</h1>
      {error && <p className="alert" role="alert">{error}</p>}
      {!data ? (
        !error && <p className="muted" role="status">Loading today’s exercises…</p>
      ) : (
        <>
          <section aria-labelledby="exercises-heading">
            <h2 id="exercises-heading" className="visually-hidden">Today’s exercises</h2>
            {data.prescriptions.length === 0 ? (
              <p className="empty">No exercises for today. Your clinician assigns them.</p>
            ) : (
              <ul className="list">
                {data.prescriptions.map((plan) => {
                  const done = data.reps.filter((r) => r.prescription_id === plan.id).length;
                  return (
                    <li key={plan.id} className="list-row">
                      <div>
                        <strong>{EXERCISES[plan.exercise].name}</strong>
                        <span className="muted">
                          {done} of {plan.daily_target} reps today
                        </span>
                        {plan.instructions && (
                          <span className="clinician-instruction">
                            <strong>From your clinician:</strong> <InstructionText text={plan.instructions} />
                          </span>
                        )}
                      </div>
                      <button
                        className="button-primary"
                        onClick={() => void start(plan)}
                        disabled={busy !== null}
                        aria-label={`Start ${EXERCISES[plan.exercise].name}`}
                      >
                        {busy === plan.id ? "Starting…" : "Start"}
                      </button>
                    </li>
                  );
                })}
              </ul>
            )}
          </section>
          {data.latest_note && (
            <section className="section">
              <NoteView
                note={data.latest_note}
                title={`Latest feedback from your clinician (${EXERCISES[data.latest_note.exercise].name})`}
              />
            </section>
          )}
          <section className="section" aria-labelledby="clinician-heading">
            <h2 id="clinician-heading">Shared with</h2>
            {data.clinicians.length === 0 ? (
              <p className="muted">No clinician yet. A clinician adds you with the email you signed up with.</p>
            ) : (
              <ul className="list">
                {data.clinicians.map((c) => (
                  <li key={c.id} className="list-row">
                    <span>Your clinician: {c.display_name}</span>
                    <button className="button-quiet" onClick={() => void removeClinician(c.id, c.display_name)}>
                      Remove
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </>
      )}
    </>
  );
}
