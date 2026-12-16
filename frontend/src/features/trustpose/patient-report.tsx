"use client";

import { useEffect, useState } from "react";
import { EXERCISES } from "@/features/physio/engine";
import { minRomFor } from "@/features/physio/rep-rules";
import { useApi } from "./api";
import { buildReport, REPORT_NOTE, toCsv, type Stats } from "./report";
import { isTrusted } from "./summary";
import type { Prescription, Profile, Rep, SessionNote } from "./types";

type Data = { patient: Profile; start: string; end: string; prescriptions: Prescription[]; reps: Rep[]; sessions: SessionNote[] };

const deg = (s: Stats, key: "mean" | "min" | "max") => (s ? Math.round(s[key]) + "°" : "–");
const range = (s: Stats) => (s ? `${deg(s, "mean")} (${deg(s, "min")} to ${deg(s, "max")})` : "–");
const day = (iso: string) => new Date(iso).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });

// Print-friendly clinician report for one patient and date range. Keypoints and
// video are never requested; the CSV is built in the browser from rep summaries.
export function PatientReport({ patientId, start, end }: { patientId: string; start: string; end: string }) {
  const api = useApi();
  const [data, setData] = useState<Data | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    api<Data>(`/patients/${patientId}/report?start=${start}&end=${end}`).then(setData, (e) =>
      setError(e instanceof Error ? e.message : "The report could not be loaded."),
    );
  }, [api, patientId, start, end]);

  if (error) return <p className="alert" role="alert">{error}</p>;
  if (!data) return <p className="muted" role="status">Loading report…</p>;

  const report = buildReport(data.reps);
  const plans = data.prescriptions.filter((p) => p.starts_on <= data.end && p.ends_on >= data.start);
  const repsOf = (sessionId: string) => data.reps.filter((r) => r.session_id === sessionId);

  function download() {
    const url = URL.createObjectURL(new Blob([toCsv(data!.reps)], { type: "text/csv;charset=utf-8" }));
    const link = Object.assign(document.createElement("a"), {
      href: url,
      download: `trustpose-${data!.patient.display_name.replace(/\W+/g, "-").toLowerCase()}-${data!.start}-to-${data!.end}.csv`,
    });
    link.click();
    URL.revokeObjectURL(url);
  }

  return (
    <article className="report">
      <div className="report-actions no-print">
        <button className="button-primary" onClick={() => window.print()}>Print or save as PDF</button>
        <button className="button-quiet" onClick={download}>Download CSV</button>
      </div>
      <h1>Progress report: {data.patient.display_name}</h1>
      <p className="muted">
        {data.start} to {data.end}
        {data.patient.email && <> · {data.patient.email}</>}
      </p>
      <p className="report-note">{REPORT_NOTE}</p>

      <h2>Plan</h2>
      {plans.length === 0 ? (
        <p className="muted">No exercises assigned in this period.</p>
      ) : (
        <ul className="report-plan">
          {plans.map((p) => (
            <li key={p.id}>
              <strong>{EXERCISES[p.exercise].name}</strong>: {p.daily_target} reps a day, counts from{" "}
              {minRomFor(p.exercise, p.min_rom)}°, {p.starts_on} to {p.ends_on}
              {p.instructions && <>. Instruction: {p.instructions}</>}
            </li>
          ))}
        </ul>
      )}

      <h2>Totals</h2>
      <table className="table">
        <tbody>
          <tr><th scope="row">Sessions</th><td>{report.sessions}</td></tr>
          <tr><th scope="row">Reps</th><td>{report.reps}</td></tr>
          <tr><th scope="row">Trusted</th><td>{report.trusted}</td></tr>
          <tr><th scope="row">Unclear</th><td>{report.unclear}</td></tr>
        </tbody>
      </table>

      <h2>Range of motion, Trusted reps only</h2>
      {report.exercises.length === 0 ? (
        <p className="muted">No reps in this period.</p>
      ) : (
        <table className="table">
          <thead>
            <tr>
              <th scope="col">Exercise</th>
              <th scope="col">Trusted / all reps</th>
              <th scope="col">ROM mean (min to max)</th>
              <th scope="col">Left</th>
              <th scope="col">Right</th>
            </tr>
          </thead>
          <tbody>
            {report.exercises.map((e) => (
              <tr key={e.exercise}>
                <td>{e.name}</td>
                <td>{e.trusted} / {e.reps}</td>
                <td>{range(e.rom)}</td>
                <td>{range(e.left)}</td>
                <td>{range(e.right)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <p className="muted">ROM is the side that moved most among Trusted sides. Left and right use only sides that were Trusted.</p>

      <h2>Sessions</h2>
      {data.sessions.length === 0 ? (
        <p className="muted">No sessions in this period.</p>
      ) : (
        <table className="table">
          <thead>
            <tr>
              <th scope="col">Date</th>
              <th scope="col">Exercise</th>
              <th scope="col">Reps (Trusted)</th>
              <th scope="col">Mean ROM, Trusted</th>
              <th scope="col">Clinician note</th>
            </tr>
          </thead>
          <tbody>
            {data.sessions.map((s) => {
              const reps = repsOf(s.id);
              const trusted = reps.filter(isTrusted);
              const mean = trusted.length ? trusted.reduce((sum, r) => sum + r.rom!, 0) / trusted.length : null;
              return (
                <tr key={s.id}>
                  <td>{day(s.started_at)}</td>
                  <td>{EXERCISES[s.exercise].name}</td>
                  <td>{reps.length} ({trusted.length})</td>
                  <td>{mean === null ? "–" : Math.round(mean) + "°"}</td>
                  <td>{s.clinician_note ?? ""}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
      <p className="muted report-footer">Generated {new Date().toLocaleString()} by TrustPose. {REPORT_NOTE}</p>
    </article>
  );
}
