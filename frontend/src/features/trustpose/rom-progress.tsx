"use client";

// Clinician view of one patient's progress: a range-of-motion chart from
// Trusted reps only, and the recent sessions with Unclear reps greyed out.
import { useState } from "react";
import { Icon } from "@/features/ui/icons";
import { NoteEditor } from "./session-note";
import { SidesLine } from "./sides-line";
import { isTrusted } from "./summary";
import type { Rep, SessionNote } from "./types";

type Name = (rep: Rep) => string;

export type Session = {
  id: string;
  started: string;
  reps: Rep[];
};

// Fixed categorical order, checked with the dataviz palette validator.
const SERIES = ["#257de0", "#f47230", "#00b894"];
const W = 560, H = 200;
const PAD = { left: 40, right: 64, top: 12, bottom: 28 };

const mean = (values: number[]) => values.reduce((s, v) => s + v, 0) / values.length;
const day = (iso: string) =>
  new Date(iso).toLocaleDateString(undefined, { month: "short", day: "numeric" });

export function sessionsOf(reps: Rep[]): Session[] {
  const byId = new Map<string, Session>();
  for (const rep of reps) {
    const session = byId.get(rep.session_id) ?? { id: rep.session_id, started: rep.created_at, reps: [] };
    session.reps.push(rep);
    if (rep.created_at < session.started) session.started = rep.created_at;
    byId.set(rep.session_id, session);
  }
  return [...byId.values()].sort((a, b) => a.started.localeCompare(b.started));
}


export function RomProgress({ reps, name }: { reps: Rep[]; name: Name }) {
  const sessions = sessionsOf(reps);
  // One line per exercise, in the order the exercises first appear.
  const exercises: string[] = [];
  for (const rep of sessions.flatMap((s) => s.reps))
    if (!exercises.includes(name(rep))) exercises.push(name(rep));
  const shown = exercises.slice(0, SERIES.length);
  const points = shown.map((exercise) =>
    sessions.map((s) => {
      const trusted = s.reps.filter((r) => name(r) === exercise && isTrusted(r));
      return trusted.length ? mean(trusted.map((r) => r.rom!)) : null;
    }),
  );
  const values = points.flat().filter((v): v is number => v !== null);
  const [hover, setHover] = useState<number | null>(null);

  if (!values.length)
    return <p className="muted">No Trusted reps yet, so there is no range of motion to chart.</p>;

  const top = Math.max(30, Math.ceil(Math.max(...values) / 30) * 30);
  const ticks = [0, top / 3, (2 * top) / 3, top];
  // Time on x: each session sits at its start time.
  const times = sessions.map((s) => Date.parse(s.started));
  const span = times[times.length - 1] - times[0];
  const x = (i: number) =>
    PAD.left + (span ? (times[i] - times[0]) / span : 0.5) * (W - PAD.left - PAD.right);
  const y = (v: number) => H - PAD.bottom - (v / top) * (H - PAD.top - PAD.bottom);
  // Each exercise joins its own sessions; sessions of other exercises are skipped.
  const path = (series: (number | null)[]) =>
    series
      .map((v, i) => (v === null ? "" : `${x(i).toFixed(1)} ${y(v).toFixed(1)}`))
      .filter(Boolean)
      .map((p, k) => (k ? "L" : "M") + p)
      .join(" ");
  const nearest = (clientX: number, box: DOMRect) => {
    const px = ((clientX - box.left) / box.width) * W;
    let best = 0;
    sessions.forEach((_, i) => {
      if (Math.abs(x(i) - px) < Math.abs(x(best) - px)) best = i;
    });
    return best;
  };

  return (
    <figure className="rom-chart">
      <figcaption>
        Range of motion per session, Trusted reps only (degrees)
        {shown.length > 1 && (
          <span className="rom-legend">
            {shown.map((exercise, k) => (
              <span key={exercise}>
                <i style={{ background: SERIES[k] }} /> {exercise}
              </span>
            ))}
          </span>
        )}
      </figcaption>
      <div className="rom-plot">
        <svg
          viewBox={`0 0 ${W} ${H}`}
          role="img"
          aria-label="Range of motion per session from Trusted reps. The session list below has the same numbers."
          onPointerMove={(e) => setHover(nearest(e.clientX, e.currentTarget.getBoundingClientRect()))}
          onPointerLeave={() => setHover(null)}
        >
          {ticks.map((t) => (
            <g key={t}>
              <line className="rom-grid" x1={PAD.left} x2={W - PAD.right} y1={y(t)} y2={y(t)} />
              <text className="rom-axis" x={PAD.left - 6} y={y(t) + 4} textAnchor="end">
                {Math.round(t)}°
              </text>
            </g>
          ))}
          {[0, sessions.length - 1].filter((i, k, all) => all.indexOf(i) === k).map((i) => (
            <text key={i} className="rom-axis" x={x(i)} y={H - 8} textAnchor="middle">
              {day(sessions[i].started)}
            </text>
          ))}
          {hover !== null && (
            <line className="rom-crosshair" x1={x(hover)} x2={x(hover)} y1={PAD.top} y2={H - PAD.bottom} />
          )}
          {points.map((series, k) => (
            <g key={shown[k]}>
              <path d={path(series)} fill="none" stroke={SERIES[k]} strokeWidth={2} strokeLinejoin="round" strokeLinecap="round" />
              {series.map((v, i) =>
                v === null ? null : (
                  <circle key={i} cx={x(i)} cy={y(v)} r={hover === i ? 5 : 4} fill={SERIES[k]} stroke="var(--surface)" strokeWidth={2} />
                ),
              )}
            </g>
          ))}
          {points.map((series, k) => {
            const last = series.findLastIndex((v) => v !== null);
            return (
              <text key={shown[k]} className="rom-end" x={x(last) + 8} y={y(series[last]!) + 4}>
                {Math.round(series[last]!)}°
              </text>
            );
          })}
        </svg>
        {hover !== null && (
          <div
            className="rom-tooltip"
            style={
              x(hover) > W / 2
                ? { right: `calc(${100 - (x(hover) / W) * 100}% + 12px)` }
                : { left: `calc(${(x(hover) / W) * 100}% + 12px)` }
            }
            role="status"
          >
            <strong>{day(sessions[hover].started)}</strong>
            {shown.map((exercise, k) => {
              const all = sessions[hover].reps.filter((r) => name(r) === exercise);
              if (!all.length) return null;
              const v = points[k][hover];
              return (
                <span key={exercise}>
                  <i style={{ background: SERIES[k] }} />
                  {exercise}: {v === null ? "no Trusted reps" : Math.round(v) + "°"} ·{" "}
                  {all.filter(isTrusted).length} of {all.length} Trusted
                </span>
              );
            })}
          </div>
        )}
      </div>
      {exercises.length > shown.length && (
        <p className="muted">
          {exercises.length - shown.length} more exercise(s) are listed in the sessions below.
        </p>
      )}
    </figure>
  );
}

// Recent sessions, newest first. Unclear reps are greyed and kept out of the chart.
// With notes and onSaveNote, the clinician can add or edit feedback on each session.
export function SessionDetail({
  reps,
  name,
  limit = 5,
  notes,
  onSaveNote,
}: {
  reps: Rep[];
  name: Name;
  limit?: number;
  notes?: SessionNote[];
  onSaveNote?: (sessionId: string, text: string) => Promise<boolean>;
}) {
  const sessions = sessionsOf(reps).reverse().slice(0, limit);
  if (!sessions.length) return null;
  return (
    <div className="session-detail">
      <h2>Recent sessions</h2>
      {sessions.map((s) => {
        const trusted = s.reps.filter(isTrusted).length;
        const note = notes?.find((n) => n.id === s.id);
        return (
          <div className="session-row" key={s.id}>
            <div className="session-row-head">
              <strong>
                {day(s.started)} · {[...new Set(s.reps.map(name))].join(", ")}
              </strong>
              <span className={"badge " + (trusted === s.reps.length ? "badge-trusted" : "badge-unclear")}>
                <Icon name={trusted === s.reps.length ? "check" : "alert"} size={16} />
                Data trust: {trusted} of {s.reps.length} reps
              </span>
            </div>
            <ul className="rep-chips">
              {[...s.reps]
                .sort((a, b) => a.created_at.localeCompare(b.created_at))
                .map((rep) => (
                  <li
                    key={rep.id}
                    className={isTrusted(rep) ? "rep-chip" : "rep-chip unclear"}
                    title={isTrusted(rep) ? "Trusted" : "Unclear: tracking was poor, not charted"}
                  >
                    {typeof rep.rom === "number" ? Math.round(rep.rom) + "°" : "no ROM"}
                    {rep.source === "video" && typeof rep.rom_raw === "number" && ` (raw ${Math.round(rep.rom_raw)}°)`}
                    {!isTrusted(rep) && " · Unclear"}
                    <SidesLine exercise={rep.exercise} joints={rep.joint_trust} />
                  </li>
                ))}
            </ul>
            {note && onSaveNote && (
              <NoteEditor key={note.clinician_note_at ?? "none"} note={note} onSave={(text) => onSaveNote(s.id, text)} />
            )}
          </div>
        );
      })}
    </div>
  );
}
