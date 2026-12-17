"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { EXERCISES, type Exercise } from "@/features/physio/engine";
import { useApi } from "./api";
import { summarize, UNCLEAR_REASON } from "./summary";
import { NoteView } from "./session-note";
import { SidesLine } from "./sides-line";
import { TrustBadge } from "./trust-badge";
import type { Rep, SessionNote } from "./types";

type Data = { session: SessionNote & { exercise: Exercise }; reps: Rep[] };

// Summary after Finish: reps done, ROM per rep (the side that moved most, plus
// both sides), and how many were Unclear.
export function SessionSummaryPage({ sessionId }: { sessionId: string }) {
  const api = useApi();
  const [data, setData] = useState<Data | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    api<Data>("/sessions/" + sessionId).then(setData, (e) =>
      setError(e instanceof Error ? e.message : "This summary could not be loaded."),
    );
  }, [api, sessionId]);

  if (error) return <p className="alert" role="alert">{error}</p>;
  if (!data) return <p className="muted" role="status">Loading your summary…</p>;
  const summary = summarize(data.reps);
  return (
    <>
      <h1>Session summary</h1>
      <p className="muted">{EXERCISES[data.session.exercise].name}</p>
      <NoteView note={data.session} />
      <div className="metrics">
        <div className="metric">
          <span className="metric-label">Reps done</span>
          <span className="metric-value">{summary.reps}</span>
        </div>
        <div className="metric">
          <span className="metric-label">Trusted</span>
          <span className="metric-value">{summary.trusted}</span>
        </div>
        <div className="metric">
          <span className="metric-label">Unclear</span>
          <span className="metric-value">{summary.unclear}</span>
        </div>
      </div>
      {summary.unclear > 0 && <p className="hint">{UNCLEAR_REASON} Unclear reps are not used in your progress chart.</p>}
      {summary.reps > 0 ? (
        <table className="table">
          <caption className="visually-hidden">Range of motion per rep</caption>
          <thead>
            <tr>
              <th scope="col">Rep</th>
              <th scope="col">Range of motion</th>
              <th scope="col">Data trust</th>
              <th scope="col">Each side</th>
            </tr>
          </thead>
          <tbody>
            {data.reps.map((rep, i) => (
              <tr key={rep.id} className={rep.trusted ? "" : "row-unclear"}>
                <td>{i + 1}</td>
                <td>
                  {summary.roms[i] === null ? "–" : summary.roms[i] + "°"}
                  {rep.source === "video" && typeof rep.rom_raw === "number" && (
                    <span className="muted"> (raw {Math.round(rep.rom_raw)}°, from a recorded video)</span>
                  )}
                </td>
                <td>
                  <TrustBadge trusted={rep.trusted === true} />
                </td>
                <td>
                  <SidesLine exercise={data.session.exercise} joints={rep.joint_trust} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : (
        <p className="empty">No reps were recorded in this session.</p>
      )}
      <Link className="button-primary" href="/patient">
        Back to Home
      </Link>
    </>
  );
}
