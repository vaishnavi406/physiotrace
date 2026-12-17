"use client";

import { useState } from "react";
import { EXERCISES, type Exercise } from "@/features/physio/engine";
import { localDay } from "@/features/physio/day";
import { DEFAULT_MIN_ROM } from "@/features/physio/rep-rules";
import type { Prescription } from "./types";

export type ExerciseFields = Pick<Prescription, "daily_target" | "instructions" | "starts_on" | "ends_on" | "min_rom"> & {
  exercise: Exercise;
};

const inMonths = (months: number) => {
  const d = new Date();
  d.setMonth(d.getMonth() + months);
  return d.toISOString().slice(0, 10);
};

// Assign a new exercise, or edit one (the exercise itself is fixed once assigned).
export function ExerciseForm({
  initial,
  submitLabel,
  onSubmit,
  onCancel,
}: {
  initial?: Prescription;
  submitLabel: string;
  onSubmit: (fields: ExerciseFields) => Promise<boolean>;
  onCancel?: () => void;
}) {
  const id = initial?.id ?? "new";
  const [fields, setFields] = useState<ExerciseFields>({
    exercise: initial?.exercise ?? "squat",
    daily_target: initial?.daily_target ?? 10,
    instructions: initial?.instructions ?? "",
    starts_on: initial?.starts_on ?? localDay(),
    ends_on: initial?.ends_on ?? inMonths(1),
    // Prefilled with the exercise default; empty means "use the default".
    min_rom: initial ? (initial.min_rom ?? DEFAULT_MIN_ROM[initial.exercise]) : DEFAULT_MIN_ROM.squat,
  });
  const [busy, setBusy] = useState(false);
  const set = <K extends keyof ExerciseFields>(key: K, value: ExerciseFields[K]) =>
    setFields((f) => ({ ...f, [key]: value }));

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setBusy(true);
    const ok = await onSubmit(fields);
    setBusy(false);
    if (ok && !initial) setFields((f) => ({ ...f, instructions: "" }));
  }

  return (
    <form className="form form-grid" onSubmit={submit}>
      <div className="field">
        <label htmlFor={`exercise-${id}`}>Exercise</label>
        <select
          id={`exercise-${id}`}
          value={fields.exercise}
          onChange={(e) => {
            const exercise = e.target.value as Exercise;
            setFields((f) => ({ ...f, exercise, min_rom: DEFAULT_MIN_ROM[exercise] }));
          }}
          disabled={Boolean(initial)}
        >
          {(Object.keys(EXERCISES) as Exercise[]).map((key) => (
            <option key={key} value={key}>
              {EXERCISES[key].name}
            </option>
          ))}
        </select>
      </div>
      <div className="field">
        <label htmlFor={`target-${id}`}>Reps a day</label>
        <input
          id={`target-${id}`}
          type="number"
          min={1}
          max={200}
          value={fields.daily_target}
          onChange={(e) => set("daily_target", Number(e.target.value))}
          required
        />
      </div>
      <div className="field">
        <label htmlFor={`start-${id}`}>Start date</label>
        <input id={`start-${id}`} type="date" value={fields.starts_on} onChange={(e) => set("starts_on", e.target.value)} required />
      </div>
      <div className="field">
        <label htmlFor={`end-${id}`}>End date</label>
        <input id={`end-${id}`} type="date" value={fields.ends_on} onChange={(e) => set("ends_on", e.target.value)} required />
      </div>
      <div className="field">
        <label htmlFor={`minrom-${id}`}>Minimum range (°)</label>
        <input
          id={`minrom-${id}`}
          type="number"
          min={0}
          max={180}
          value={fields.min_rom ?? ""}
          onChange={(e) => set("min_rom", e.target.value === "" ? null : Number(e.target.value))}
          aria-describedby={`minrom-hint-${id}`}
        />
        <small id={`minrom-hint-${id}`}>
          Smaller movements are not counted as reps. Default {DEFAULT_MIN_ROM[fields.exercise]}°; lower it for
          patients early in recovery.
        </small>
      </div>
      <div className="field field-wide">
        <label htmlFor={`notes-${id}`}>Instructions for the patient (optional)</label>
        <input
          id={`notes-${id}`}
          value={fields.instructions}
          maxLength={2000}
          onChange={(e) => set("instructions", e.target.value)}
          aria-describedby={`notes-hint-${id}`}
        />
        <small id={`notes-hint-${id}`}>
          To show a demo, paste a link to a video (for example https://www.pexels.com/video/...). The patient sees
          &ldquo;Watch the demo video&rdquo;.
        </small>
      </div>
      <div className="form-actions field-wide">
        <button className="button-primary" type="submit" disabled={busy}>
          {busy ? "Saving…" : submitLabel}
        </button>
        {onCancel && (
          <button className="button-quiet" type="button" onClick={onCancel}>
            Cancel
          </button>
        )}
      </div>
    </form>
  );
}
