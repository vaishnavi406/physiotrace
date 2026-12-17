"use client";

// Session: camera with skeleton, rep count, the last rep's range of motion, and
// one hint when a rep is Unclear. Video stays in the browser; each rep's
// keypoints, ROM and trust flags go to the API.
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import type { PoseLandmarker } from "@mediapipe/tasks-vision";
import {
  autoStart,
  distanceCheck,
  drawSkeleton,
  EXERCISES,
  RepSegmenter,
  RULES,
  SPECS,
  trackingLoss,
  type Exercise,
  type PoseFrame,
} from "@/features/physio/engine";
import { createPoseLandmarker } from "@/features/physio/pose-model";
import { setupPrompt } from "@/features/physio/setup-prompt";
import { countingRom, countsAsRep, minRomFor } from "@/features/physio/rep-rules";
import { repTrust, type RepTrust } from "@/features/physio/trust";
import { Icon } from "@/features/ui/icons";
import { useApi } from "./api";
import { InstructionText } from "./instruction-text";
import { RecordedSession } from "./recorded-session";
import { UNCLEAR_REASON } from "./summary";
import { TrustBadge } from "./trust-badge";

const READY_HOLD_MS = 2000;
const ERROR_PAUSE_MS = 3000;
export const UNCLEAR_HINT = UNCLEAR_REASON;

type SessionInfo = {
  session: { id: string; ended_at: string | null; exercise: Exercise; prescription: { min_rom: number | null; instructions: string } | null };
};

export function cameraErrorMessage(error: unknown): string {
  const name = error instanceof Error ? error.name : "";
  if (name === "NotAllowedError" || name === "SecurityError")
    return "Camera access was blocked. Allow the camera for this site in your browser settings, then try again.";
  if (name === "NotFoundError" || name === "OverconstrainedError")
    return "No camera was found. Connect a camera or try another device.";
  if (name === "NotReadableError" || name === "AbortError")
    return "Your camera is busy. Close other apps or tabs that use it, then try again.";
  if (name === "PoseModelError")
    return "The pose tracker could not load. Run `npm run pose:setup` in frontend, then reload this page.";
  return error instanceof Error && error.message ? error.message : "The camera could not start. Please try again.";
}

export function SessionScreen({ sessionId }: { sessionId: string }) {
  const api = useApi();
  const router = useRouter();
  const [exercise, setExercise] = useState<Exercise | null>(null);
  const [minRom, setMinRom] = useState<number | null>(null);
  const [instructions, setInstructions] = useState("");
  const [error, setError] = useState("");
  const [recorded, setRecorded] = useState(false);
  useEffect(() => {
    api<SessionInfo>("/sessions/" + sessionId).then(
      ({ session }) => {
        if (session.ended_at) return router.replace("/patient/summary/" + sessionId);
        setMinRom(minRomFor(session.exercise, session.prescription?.min_rom));
        setInstructions(session.prescription?.instructions ?? "");
        setExercise(session.exercise);
      },
      (e) => setError(e instanceof Error ? e.message : "This session could not be loaded."),
    );
  }, [api, router, sessionId]);
  if (error) return <p className="alert" role="alert">{error}</p>;
  if (!exercise) return <p className="muted" role="status">Loading your session…</p>;
  const props = { sessionId, exercise, minRom: minRom ?? minRomFor(exercise), instructions };
  if (recorded) return <RecordedSession {...props} onBack={() => setRecorded(false)} />;
  return (
    <>
      <Tracker {...props} />
      <p>
        <button className="button-quiet" onClick={() => setRecorded(true)}>
          Use a recorded video instead
        </button>
      </p>
    </>
  );
}

function Tracker({
  sessionId,
  exercise,
  minRom,
  instructions,
}: {
  sessionId: string;
  exercise: Exercise;
  minRom: number;
  instructions: string;
}) {
  const api = useApi();
  const router = useRouter();
  const spec = SPECS[exercise];
  const info = EXERCISES[exercise];
  const video = useRef<HTMLVideoElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const stream = useRef<MediaStream | null>(null);
  const detector = useRef<PoseLandmarker | null>(null);
  const segmenter = useRef(new RepSegmenter(spec));
  const animation = useRef(0);
  const generation = useRef(0);
  const mounted = useRef(true);
  const running = useRef(false);
  const saving = useRef(false);
  const readySince = useRef(0);
  const lostSince = useRef(0);
  const resumeAt = useRef(0);
  const holdShown = useRef<number | null>(null);
  const distanceHint = useRef("Step into view");
  const light = useRef<HTMLCanvasElement | null>(null);

  const [camera, setCamera] = useState(false);
  const [loading, setLoading] = useState(false);
  const [active, setActive] = useState(false);
  const [finishing, setFinishing] = useState(false);
  const [checks, setChecks] = useState({ body: false, light: false, distance: false });
  const [distanceTip, setDistanceTip] = useState("Step into view");
  const [holdLeft, setHoldLeft] = useState<number | null>(null);
  const [count, setCount] = useState(0);
  const [last, setLast] = useState<RepTrust | null>(null);
  // A movement below the prescribed minimum range: not counted, not saved.
  const [tooSmall, setTooSmall] = useState<number | null>(null);
  const [error, setError] = useState("");

  const stopCamera = () => {
    generation.current += 1;
    cancelAnimationFrame(animation.current);
    running.current = false;
    stream.current?.getTracks().forEach((t) => t.stop());
    stream.current = null;
    detector.current?.close();
    detector.current = null;
    segmenter.current.reset();
    readySince.current = 0;
  };

  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
      stopCamera();
    };
  }, []);

  // One finished rep: score it in the browser, check the minimum range, then save
  // keypoints and trust.
  const saveRep = async (frames: PoseFrame[]) => {
    if (saving.current) return;
    saving.current = true;
    try {
      const trust = repTrust(frames, spec);
      if (!countsAsRep(exercise, trust.joints, minRom)) {
        if (mounted.current) setTooSmall(Math.round(countingRom(exercise, trust.joints)));
        return;
      }
      await api("/sessions/" + sessionId + "/reps", "POST", {
        client_rep_id: crypto.randomUUID(),
        frames,
        trust: { rom: trust.rom, trusted: trust.trusted, trusted_share: trust.trusted_share, joint_trust: trust.joints },
      });
      if (!mounted.current) return;
      setLast(trust);
      setTooSmall(null);
      setCount((n) => n + 1);
      setError("");
    } catch (e) {
      resumeAt.current = performance.now() + ERROR_PAUSE_MS;
      setError(e instanceof Error ? e.message : "This rep could not be saved.");
    } finally {
      saving.current = false;
    }
  };

  async function startCamera() {
    setLoading(true);
    setError("");
    const current = ++generation.current;
    if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia) {
      setError("The camera only works on a secure page. Open TrustPose over HTTPS or at http://localhost.");
      setLoading(false);
      return;
    }
    try {
      const media = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: "user", width: 640, height: 480 },
        audio: false,
      });
      if (!mounted.current || generation.current !== current) {
        media.getTracks().forEach((t) => t.stop());
        return;
      }
      stream.current = media;
      const pose = await createPoseLandmarker();
      if (!mounted.current || generation.current !== current) {
        pose.close();
        media.getTracks().forEach((t) => t.stop());
        return;
      }
      detector.current = pose;
      video.current!.srcObject = media;
      await video.current!.play();
      setCamera(true);
      light.current = document.createElement("canvas");
      light.current.width = 32;
      light.current.height = 24;
      let lastSample = 0;
      let lastVideo = -1;
      // 10 frames a second, the rate the detector was trained on.
      const loop = (now: number) => {
        const v = video.current;
        if (generation.current !== current || !v || !detector.current) return;
        if (v.readyState >= 2 && now - lastSample >= 100 && v.currentTime !== lastVideo) {
          lastSample = now;
          lastVideo = v.currentTime;
          try {
            tick(v, now);
          } catch {
            setError("Pose tracking stopped. Reload this page to start the camera again.");
            stopCamera();
            setCamera(false);
            return;
          }
        }
        animation.current = requestAnimationFrame(loop);
      };
      animation.current = requestAnimationFrame(loop);
    } catch (e) {
      stopCamera();
      setError(cameraErrorMessage(e));
    } finally {
      if (mounted.current) setLoading(false);
    }
  }

  function tick(v: HTMLVideoElement, now: number) {
    const result = detector.current!.detectForVideo(v, now);
    const points = result.landmarks[0]?.map((p) => ({ x: p.x, y: p.y, z: p.z, visibility: p.visibility ?? 0 }));
    const ctx = canvas.current?.getContext("2d");
    const loss = trackingLoss(lostSince.current, !!points, now);
    lostSince.current = loss.lostSince;
    if (!points) {
      if (!loss.reset) return; // a brief miss keeps the rep in progress
      ctx?.clearRect(0, 0, 640, 480);
      readySince.current = 0;
      setChecks({ body: false, distance: false, light: false });
      if (distanceHint.current !== "Step into view") {
        distanceHint.current = "Step into view";
        setDistanceTip("Step into view");
      }
      segmenter.current.reset();
      return;
    }
    if (ctx) drawSkeleton(ctx, points, 640, 480);
    const aspect = v.videoWidth / v.videoHeight;
    // The joints this exercise needs must be visible and inside the picture.
    const sides = [
      [0, 11, 23, 27, 31],
      [0, 12, 24, 28, 32],
    ];
    const needed =
      exercise === "squat"
        ? sides.reduce((best, side) =>
            Math.min(...side.map((i) => points[i].visibility)) > Math.min(...best.map((i) => points[i].visibility))
              ? side
              : best,
          )
        : [0, 11, 12, 15, 16, 23, 24, 27, 28];
    const body = needed.every(
      (i) => points[i].visibility >= RULES.visible && points[i].x >= 0 && points[i].x <= 1 && points[i].y >= 0 && points[i].y <= 1,
    );
    const distance = distanceCheck(points, aspect);
    if (distance.hint !== distanceHint.current) {
      distanceHint.current = distance.hint;
      setDistanceTip(distance.hint);
    }
    let brightness = 0;
    const sample = light.current?.getContext("2d", { willReadFrequently: true });
    if (sample) {
      sample.drawImage(v, 0, 0, 32, 24);
      const pixels = sample.getImageData(0, 0, 32, 24).data;
      for (let i = 0; i < pixels.length; i += 4) brightness += (pixels[i] + pixels[i + 1] + pixels[i + 2]) / 3;
      brightness /= pixels.length / 4;
    }
    const setup = { body, distance: distance.ok, light: brightness > 35 && brightness < 245 };
    setChecks(setup);
    // Tracking starts on its own once every setup check has held for 2 s.
    if (!running.current && !saving.current) {
      const next = autoStart(readySince.current, setup.body && setup.light && setup.distance, now, resumeAt.current, READY_HOLD_MS);
      readySince.current = next.readySince;
      const left = next.readySince
        ? Math.max(1, Math.ceil(Math.max(READY_HOLD_MS - (now - next.readySince), resumeAt.current - now) / 1000))
        : null;
      if (left !== holdShown.current) {
        holdShown.current = left;
        setHoldLeft(left);
      }
      if (next.start) {
        holdShown.current = null;
        setHoldLeft(null);
        segmenter.current.reset();
        running.current = true;
        setActive(true);
      }
    }
    if (running.current) {
      const frames = segmenter.current.push({ t: now, points, aspect_ratio: aspect });
      if (frames) void saveRep(frames);
    }
  }

  async function finish() {
    setFinishing(true);
    stopCamera();
    try {
      await api("/sessions/" + sessionId + "/finish", "POST");
      router.push("/patient/summary/" + sessionId);
    } catch (e) {
      setError(e instanceof Error ? e.message : "The session could not be finished.");
      setFinishing(false);
    }
  }

  const prompt = setupPrompt(checks, distanceTip, holdLeft);
  return (
    <>
      <div className="page-head">
        <h1>{info.name}</h1>
        <button className="button-primary" onClick={() => void finish()} disabled={finishing}>
          {finishing ? "Finishing…" : "Finish"}
        </button>
      </div>
      <p className="muted">{info.instruction}</p>
      {instructions && (
        <p className="clinician-instruction">
          <strong>From your clinician:</strong> <InstructionText text={instructions} />
        </p>
      )}
      <div className="session">
        <div className="stage">
          <video ref={video} playsInline muted aria-label="Your camera" />
          <canvas ref={canvas} width={640} height={480} aria-hidden="true" />
          {!camera && (
            <div className="stage-overlay">
              <Icon name="camera" size={32} />
              <p>Your camera stays on this device. Only measurements are saved.</p>
              <button className="button-primary" onClick={() => void startCamera()} disabled={loading}>
                {loading ? "Starting camera…" : "Turn on camera"}
              </button>
            </div>
          )}
          {camera && !active && (
            <div className="stage-prompt" role="status">
              <strong>{prompt.title}</strong>
              <span>{prompt.detail}</span>
            </div>
          )}
        </div>
        <aside className="readout" aria-live="polite">
          <div className="metric">
            <span className="metric-label">Reps</span>
            <span className="metric-value">{count}</span>
          </div>
          <div className="metric">
            <span className="metric-label">Last rep range of motion</span>
            <span className="metric-value">{last ? Math.round(last.rom) + "°" : "–"}</span>
            {last && <TrustBadge trusted={last.trusted} />}
          </div>
          {last && !last.trusted && (
            <p className="hint" role="status">
              <Icon name="alert" size={18} /> {UNCLEAR_HINT}
            </p>
          )}
          {tooSmall !== null && (
            <p className="not-counted" role="status">
              Last movement reached {tooSmall}°, below the {minRom}° needed to count as a rep.
            </p>
          )}
          {error && <p className="alert" role="alert">{error}</p>}
        </aside>
      </div>
      <p className="safety">Stop if you feel pain. TrustPose supports your clinician’s care and does not replace it.</p>
    </>
  );
}
