"use client";

import { useId, useState } from "react";
import { FEEDBACK_NOTE } from "./report";
import type { SessionNote } from "./types";

export const NOTE_MAX = 500;
const when = (iso: string) =>
  new Date(iso).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });

// What the patient sees: the clinician's note with the advice disclaimer.
export function NoteView({ note, title = "Feedback from your clinician" }: { note: SessionNote; title?: string }) {
  if (!note.clinician_note) return null;
  return (
    <aside className="clinician-note" aria-label={title}>
      <strong>{title}</strong>
      {note.clinician_note_at && <span className="muted"> · {when(note.clinician_note_at)}</span>}
      <p>{note.clinician_note}</p>
      <small className="muted">{FEEDBACK_NOTE}</small>
    </aside>
  );
}

// The clinician's editor on one session in the patient detail page.
export function NoteEditor({ note, onSave }: { note: SessionNote; onSave: (text: string) => Promise<boolean> }) {
  const id = useId();
  const [open, setOpen] = useState(false);
  const [text, setText] = useState(note.clinician_note ?? "");
  const [busy, setBusy] = useState(false);

  if (!open)
    return (
      <div className="note-row">
        {note.clinician_note ? <p className="note-text">Note: {note.clinician_note}</p> : null}
        <button className="button-quiet" onClick={() => setOpen(true)}>
          {note.clinician_note ? "Edit note" : "Add note"}
        </button>
      </div>
    );
  return (
    <form
      className="note-form"
      onSubmit={async (e) => {
        e.preventDefault();
        setBusy(true);
        if (await onSave(text)) setOpen(false);
        setBusy(false);
      }}
    >
      <label htmlFor={id}>Feedback for the patient (optional)</label>
      <textarea id={id} value={text} maxLength={NOTE_MAX} rows={3} onChange={(e) => setText(e.target.value)} />
      <small className="muted">
        {text.length} of {NOTE_MAX} characters. Leave empty to remove the note. {FEEDBACK_NOTE}
      </small>
      <div className="form-actions">
        <button className="button-primary" type="submit" disabled={busy}>
          {busy ? "Saving…" : "Save note"}
        </button>
        <button className="button-quiet" type="button" onClick={() => setOpen(false)}>
          Cancel
        </button>
      </div>
    </form>
  );
}
