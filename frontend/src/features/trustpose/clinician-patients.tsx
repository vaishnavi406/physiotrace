"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { useApi } from "./api";
import type { Profile } from "./types";

// Clinician: their patients, and adding a patient by the email they signed up with.
export function ClinicianPatients() {
  const api = useApi();
  const [patients, setPatients] = useState<Profile[] | null>(null);
  const [email, setEmail] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ kind: "alert" | "notice"; text: string } | null>(null);

  const load = useCallback(async () => {
    try {
      setPatients((await api<{ patients: Profile[] }>("/patients")).patients);
    } catch (e) {
      setMessage({ kind: "alert", text: e instanceof Error ? e.message : "Your patients could not be loaded." });
    }
  }, [api]);
  useEffect(() => void load(), [load]);

  async function add(event: React.FormEvent) {
    event.preventDefault();
    setBusy(true);
    setMessage(null);
    try {
      const patient = await api<Profile>("/patients", "POST", { email });
      setEmail("");
      setMessage({ kind: "notice", text: `${patient.display_name} was added. They can see this link on their Home.` });
      await load();
    } catch (e) {
      setMessage({ kind: "alert", text: e instanceof Error ? e.message : "The patient could not be added." });
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <h1>Patients</h1>
      <form className="inline-form" onSubmit={add}>
        <div className="field">
          <label htmlFor="patient-email">Add a patient by email</label>
          <input
            id="patient-email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="patient@example.com"
            aria-describedby="patient-email-hint"
            required
          />
          <small id="patient-email-hint">The email they used to create their TrustPose patient account.</small>
        </div>
        <button className="button-primary" type="submit" disabled={busy}>
          {busy ? "Adding…" : "Add patient"}
        </button>
      </form>
      {message && (
        <p className={message.kind} role={message.kind === "alert" ? "alert" : "status"}>
          {message.text}
        </p>
      )}
      {!patients ? (
        <p className="muted" role="status">Loading your patients…</p>
      ) : patients.length === 0 ? (
        <p className="empty">No patients yet. Add one by email above.</p>
      ) : (
        <ul className="list">
          {patients.map((p) => (
            <li key={p.id}>
              <Link className="list-row list-link" href={"/clinician/patients/" + p.id}>
                <span>
                  <strong>{p.display_name}</strong>
                  <span className="muted">{p.email}</span>
                </span>
                <span aria-hidden="true">›</span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
