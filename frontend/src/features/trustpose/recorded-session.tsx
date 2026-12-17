"use client";

// A session from a recorded video instead of the live camera. The video is
// analysed in this browser and never uploaded; the patient sees every rep, then
// saves the reps that count. Only keypoints, ranges and trust flags reach the API.
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { EXERCISES, type Exercise } from "@/features/physio/engine";
import type { RecordedRep } from "@/features/physio/recorded";
import { useApi } from "./api";
import { InstructionText } from "./instruction-text";
import { TrustBadge } from "./trust-badge";

const clock = (seconds: number) => `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, "0")}`;

export function RecordedSession({
  sessionId,
  exercise,
  minRom,
  instructions,
  onBack,
}: {
  sessionId: string;
  exercise: Exercise;
  minRom: number;
  instructions: string;
  onBack: () => void;
}) {
  const api = useApi();
  const router = useRouter();
  const info = EXERCISES[exercise];
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState("");
  const [progress, setProgress] = useState<number | null>(null);
  const [reps, setReps] = useState<RecordedRep[] | null>(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const stop = useRef<AbortController | null>(null);

  useEffect(() => () => stop.current?.abort(), []);
  useEffect(() => {
    if (!file) return;
    const url = URL.createObjectURL(file);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  async function analyse() {
    if (!file) return;
    setError("");
    setReps(null);
    setProgress(0);
    stop.current = new AbortController();
    try {
      // Loaded only here: the checker's trees are about half a megabyte.
      const [{ readVideoFrames }, { analyseRecording }] = await Promise.all([
        import("./recorded-video"),
        import("@/features/physio/recorded"),
      ]);
      const { frames, width, height } = await readVideoFrames(file, setProgress, stop.current.signal);
      setReps(analyseRecording(frames, exercise, width, height, minRom));
    } catch (e) {
      if (!(e instanceof DOMException && e.name === "AbortError"))
        setError(e instanceof Error ? e.message : "The video could not be analysed.");
    } finally {
      setProgress(null);
    }
  }

  async function save() {
    if (!reps) return;
    setSaving(true);
    setError("");
    try {
      for (const rep of reps.filter((r) => r.counted)) {
        await api("/sessions/" + sessionId + "/reps", "POST", {
          client_rep_id: crypto.randomUUID(),
          frames: rep.frames,
          // The same fields as a live rep; the raw range is shown above but not stored.
          trust: {
            rom: rep.trust.rom,
            trusted: rep.trust.trusted,
            trusted_share: rep.trust.trusted_share,
            joint_trust: rep.trust.joint_trust,
          },
        });
      }
      await api("/sessions/" + sessionId + "/finish", "POST");
      router.push("/patient/summary/" + sessionId);
    } catch (e) {
      setError(e instanceof Error ? e.message : "The reps could not be saved.");
      setSaving(false);
    }
  }

  const counted = reps?.filter((r) => r.counted) ?? [];
  return (
    <>
      <div className="page-head">
        <h1>{info.name}: recorded video</h1>
        <button className="button-quiet" onClick={onBack} disabled={progress !== null || saving}>
          Use the camera instead
        </button>
      </div>
      <p className="muted">{info.instruction}</p>
      {instructions && (
        <p className="clinician-instruction">
          <strong>From your clinician:</strong> <InstructionText text={instructions} />
        </p>
      )}
      <section className="card">
        <p>
          Choose a video of yourself doing this exercise. It is analysed on this device and never uploaded: only the
          measurements are saved.
        </p>
        <div className="field">
          <label htmlFor="recorded-file">Video file</label>
          <input
            id="recorded-file"
            type="file"
            accept="video/*"
            disabled={progress !== null || saving}
            onChange={(e) => {
              setFile(e.target.files?.[0] ?? null);
              setReps(null);
            }}
          />
          <small>Whole body in the picture, phone kept still, under 5 minutes.</small>
        </div>
        {preview && <video className="recorded-preview" src={preview} controls playsInline muted />}
        <p>
          {progress === null ? (
            <button className="button-primary" onClick={() => void analyse()} disabled={!file || saving}>
              Analyse video
            </button>
          ) : (
            <>
              <span role="status">Analysing on this device… {Math.round(progress * 100)}%</span>{" "}
              <button className="button-quiet" onClick={() => stop.current?.abort()}>
                Stop
              </button>
            </>
          )}
        </p>
        {error && <p className="alert" role="alert">{error}</p>}
      </section>

      {reps && (
        <section className="card">
          <h2>
            {reps.length ? `${reps.length} movement${reps.length === 1 ? "" : "s"} found, ${counted.length} counted` : "No reps found"}
          </h2>
          {reps.length ? (
            <table className="table">
              <thead>
                <tr>
                  <th>Rep</th>
                  <th>Time</th>
                  <th>Range of motion</th>
                  <th>MediaPipe raw</th>
                  <th>Trust</th>
                </tr>
              </thead>
              <tbody>
                {reps.map((rep, i) => (
                  <tr key={i}>
                    <td>{i + 1}</td>
                    <td>
                      {clock(rep.start)}–{clock(rep.end)}
                    </td>
                    <td>
                      {Math.round(rep.trust.rom)}°
                      {!rep.counted && <span className="not-counted"> below the {minRom}° needed to count</span>}
                    </td>
                    <td>{Math.round(rep.trust.rom_raw)}°</td>
                    <td>
                      <TrustBadge trusted={rep.trust.trusted} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <p className="muted">Check that your whole body is in the picture and that the video shows full reps.</p>
          )}
          <p className="muted">
            Range of motion is the corrected 3D angle (Kalman filter and bone-length depth correction). Unclear reps are
            saved but left out of your clinician&apos;s progress chart.
          </p>
          <button className="button-primary" onClick={() => void save()} disabled={saving || !counted.length}>
            {saving ? "Saving…" : `Save ${counted.length} rep${counted.length === 1 ? "" : "s"} and finish`}
          </button>
        </section>
      )}
      <p className="safety">Stop if you feel pain. TrustPose supports your clinician’s care and does not replace it.</p>
    </>
  );
}
