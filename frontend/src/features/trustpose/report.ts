// Clinician report: totals, ROM per exercise from Trusted reps only, and a CSV
// with one row per rep. No keypoints and no video ever reach this code.
import { EXERCISES, type BuiltinExercise } from "../physio/engine.ts";
import { sidesOf } from "../physio/rep-rules.ts";
import { isTrusted } from "./summary.ts";
import type { Rep } from "./types.ts";

export const REPORT_NOTE = "Measurements from webcam pose estimation; Unclear reps are excluded from ROM figures.";
export const FEEDBACK_NOTE = "Feedback is advice from your clinician, not a diagnosis.";

type ReportRep = Pick<Rep, "session_id" | "exercise" | "exercise_day" | "created_at" | "rom" | "trusted" | "trusted_share" | "joint_trust">;
export type Stats = { count: number; mean: number; min: number; max: number } | null;
export type ExerciseRom = { exercise: BuiltinExercise; name: string; reps: number; trusted: number; rom: Stats; left: Stats; right: Stats };
export type Report = { sessions: number; reps: number; trusted: number; unclear: number; exercises: ExerciseRom[] };

export function stats(values: number[]): Stats {
  if (!values.length) return null;
  const mean = values.reduce((sum, v) => sum + v, 0) / values.length;
  return { count: values.length, mean, min: Math.min(...values), max: Math.max(...values) };
}

// ROM is the headline (the Trusted side that moved most). Each side's figures use
// only Trusted reps, and within them only the sides that are Trusted themselves.
export function buildReport(reps: ReportRep[]): Report {
  const trustedReps = reps.filter(isTrusted);
  const exercises = [...new Set(reps.map((r) => r.exercise))].map((exercise) => {
    const all = reps.filter((r) => r.exercise === exercise);
    const trusted = trustedReps.filter((r) => r.exercise === exercise);
    const sides = trusted.map((r) => sidesOf(exercise, r.joint_trust)).filter((s) => s !== null);
    const side = (i: 0 | 1) => stats(sides.filter((s) => s[i].trusted).map((s) => s[i].rom));
    return {
      exercise,
      name: EXERCISES[exercise].name,
      reps: all.length,
      trusted: trusted.length,
      rom: stats(trusted.map((r) => r.rom!)),
      left: side(0),
      right: side(1),
    };
  });
  return {
    sessions: new Set(reps.map((r) => r.session_id)).size,
    reps: reps.length,
    trusted: trustedReps.length,
    unclear: reps.length - trustedReps.length,
    exercises,
  };
}

export const CSV_COLUMNS = ["date", "time", "exercise", "rom_deg", "left_deg", "right_deg", "trusted", "trusted_ratio"] as const;

const cell = (value: string | number | null) => {
  const text = value === null ? "" : String(value);
  return /[",\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
};
const round = (v: number | null | undefined, digits = 1) =>
  typeof v === "number" ? Number(v.toFixed(digits)) : null;

// Oldest first. date = the patient's local exercise day; time = when it was saved (UTC).
export function toCsv(reps: ReportRep[]): string {
  const rows = [...reps]
    .sort((a, b) => a.created_at.localeCompare(b.created_at))
    .map((r) => {
      const sides = sidesOf(r.exercise, r.joint_trust);
      return [
        r.exercise_day,
        r.created_at.slice(11, 19),
        r.exercise,
        round(r.rom),
        sides ? sides[0].rom : null,
        sides ? sides[1].rom : null,
        isTrusted(r) ? "yes" : "no",
        round(r.trusted_share, 2),
      ];
    });
  return [CSV_COLUMNS.join(","), ...rows.map((row) => row.map(cell).join(","))].join("\n") + "\n";
}
