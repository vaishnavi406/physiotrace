"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { EXERCISES } from "@/features/physio/engine";
import { localDay } from "@/features/physio/day";
import { minRomFor } from "@/features/physio/rep-rules";
import { Icon } from "@/features/ui/icons";
import { useApi } from "./api";
import { InstructionText } from "./instruction-text";
import { ExerciseForm, type ExerciseFields } from "./exercise-form";
import { RomProgress, SessionDetail } from "./rom-progress";
import type { Prescription, Profile, Rep, SessionNote } from "./types";

type Detail = { patient: Profile; prescriptions: Prescription[]; reps: Rep[]; sessions: SessionNote[] };

// The day n days before the given YYYY-MM-DD day.
const daysBefore = (day: string, n: number) => {
  const d = new Date(day + "T12:00:00Z");
  d.setUTCDate(d.getUTCDate() - n);
  return d.toISOString().slice(0, 10);
};

// Clinician view of one patient: ROM progress (Trusted reps only), recent
// sessions with their data trust, and the exercises assigned to them.
export function PatientDetail({ patientId }: { patientId: string }) {
  const api = useApi();
  const [data, setData] = useState<Detail | null>(null);
  const [editing, setEditing] = useState<string | null>(null);
  const [message, setMessage] = useState<{ kind: "alert" | "notice"; text: string } | null>(null);
  const [range, setRange] = useState(() => ({ start: daysBefore(localDay(), 29), end: localDay() }));

  const load = useCallback(async () => {
    try {
      setData(await api<Detail>("/patients/" + patientId));
    } catch (e) {
      setMessage({ kind: "alert", text: e instanceof Error ? e.message : "This patient could not be loaded." });
    }
  }, [api, patientId]);
  useEffect(() => void load(), [load]);

  async function save(action: () => Promise<unknown>, done: string) {
    setMessage(null);
    try {
      await action();
      setEditing(null);
      setMessage({ kind: "notice", text: done });
      await load();
      return true;
    } catch (e) {
      setMessage({ kind: "alert", text: e instanceof Error ? e.message : "The exercise could not be saved." });
      return false;
    }
  }

  const saveNote = (sessionId: string, text: string) =>
    save(() => api("/sessions/" + sessionId + "/note", "PUT", { note: text }), text.trim() ? "Note saved." : "Note removed.");
  const assign = (fields: ExerciseFields) =>
    save(() => api("/prescriptions", "POST", { ...fields, patient_id: patientId }), "Exercise assigned.");
  const edit = (plan: Prescription) => (fields: ExerciseFields) =>
    save(
      () =>
        api("/prescriptions/" + plan.id, "PATCH", {
          daily_target: fields.daily_target,
          instructions: fields.instructions,
          starts_on: fields.starts_on,
          ends_on: fields.ends_on,
          min_rom: fields.min_rom,
        }),
      "Exercise updated.",
    );

  if (!data)
    return message ? <p className="alert" role="alert">{message.text}</p> : <p className="muted" role="status">Loading patient…</p>;
  const name = (rep: Rep) => EXERCISES[rep.exercise].name;
  const today = localDay();
  return (
    <>
      <Link href="/clinician" className="back-link">
        <Icon name="back" size={16} /> All patients
      </Link>
      <h1>{data.patient.display_name}</h1>
      <p className="muted">{data.patient.email}</p>
      {message && (
        <p className={message.kind} role={message.kind === "alert" ? "alert" : "status"}>
          {message.text}
        </p>
      )}

      <section className="card" aria-labelledby="progress-heading">
        <h2 id="progress-heading">Range of motion</h2>
        <RomProgress reps={data.reps} name={name} />
        <SessionDetail reps={data.reps} name={name} notes={data.sessions} onSaveNote={saveNote} />
      </section>

      <section className="card" aria-labelledby="report-heading">
        <h2 id="report-heading">Report</h2>
        <form
          className="report-range"
          onSubmit={(e) => {
            e.preventDefault();
            window.open(`/clinician/patients/${patientId}/report?start=${range.start}&end=${range.end}`, "_blank", "noopener");
          }}
        >
          <div className="field">
            <label htmlFor="report-start">From</label>
            <input id="report-start" type="date" required value={range.start} max={range.end}
              onChange={(e) => setRange((r) => ({ ...r, start: e.target.value }))} />
          </div>
          <div className="field">
            <label htmlFor="report-end">To</label>
            <input id="report-end" type="date" required value={range.end} min={range.start}
              onChange={(e) => setRange((r) => ({ ...r, end: e.target.value }))} />
          </div>
          <button className="button-primary" type="submit">Report</button>
        </form>
        <p className="muted">Opens a printable page (use your browser&apos;s Print to save a PDF) with a CSV download.</p>
      </section>

      <section className="card" aria-labelledby="exercises-heading">
        <h2 id="exercises-heading">Exercises</h2>
        {data.prescriptions.length === 0 ? (
          <p className="muted">No exercises assigned yet.</p>
        ) : (
          <ul className="list">
            {data.prescriptions.map((plan) => (
              <li key={plan.id} className="list-item">
                {editing === plan.id ? (
                  <ExerciseForm initial={plan} submitLabel="Save changes" onSubmit={edit(plan)} onCancel={() => setEditing(null)} />
                ) : (
                  <div className="list-row">
                    <span>
                      <strong>{EXERCISES[plan.exercise].name}</strong>
                      <span className="muted">
                        {plan.daily_target} reps a day · counts from {minRomFor(plan.exercise, plan.min_rom)}° ·{" "}
                        {plan.starts_on} to {plan.ends_on}
                        {plan.ends_on < today && " · ended"}
                        {plan.instructions && <> · <InstructionText text={plan.instructions} /></>}
                      </span>
                    </span>
                    <button
                      className="button-quiet"
                      onClick={() => setEditing(plan.id)}
                      aria-label={`Edit ${EXERCISES[plan.exercise].name}`}
                    >
                      Edit
                    </button>
                  </div>
                )}
              </li>
            ))}
          </ul>
        )}
        <h3>Assign an exercise</h3>
        <ExerciseForm submitLabel="Assign exercise" onSubmit={assign} />
      </section>
    </>
  );
}
