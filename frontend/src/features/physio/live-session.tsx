"use client";

import { useEffect, useRef, useState } from "react";
import type { PoseLandmarker } from "@mediapipe/tasks-vision";
import { Icon } from "@/features/ui/icons";
import {
  alignLeadIn,
  autoStart,
  demoFrame,
  distanceCheck,
  trackingLoss,
  measureSpec,
  drawSkeleton,
  RepSegmenter,
  RULES,
  type BuiltinExercise,
  type Evaluation,
  type PoseFrame,
} from "./engine";
import { ExerciseSteps } from "./exercise-steps";
import { setupPrompt } from "./setup-prompt";
import { MovementGauge } from "./movement-gauge";
import type { ExerciseInfo, Movement } from "./movement";
import { createPoseLandmarker } from "./pose-model";
import { repTrust, type RepTrust } from "./trust";
import { TrimmedVideo } from "./trimmed-video";
import type { Prescription } from "./types";
import { FinishOverlay, SetupOverlay, cameraErrorMessage } from "./session-overlays";

const READY_HOLD_MS = 2000;
const LEAD_IN_MAX_MS = RULES.leadInMs;
const POST_ROLL_MS = 500;

type Take = {
  rec: MediaRecorder;
  started: number;
  chunks: Blob[];
  done?: (blob?: Blob) => void;
};
const ERROR_PAUSE_MS = 3000;
// Demo only: a poorly tracked rep has low visibility and limbs that jump about.
const LIMBS = [13, 14, 15, 16, 25, 26, 27, 28];
function shaky(frame: PoseFrame, i: number, ids: number[]): PoseFrame {
  const d = [0.07, -0.05, 0.04, -0.08, 0.06][i % 5];
  return {
    ...frame,
    points: frame.points.map((p, k) =>
      ids.includes(k)
        ? { ...p, x: p.x + d, y: p.y - d * 0.6, visibility: Math.min(p.visibility, 0.3) }
        : p,
    ),
  };
}
export const UNCLEAR_HINT = "Move so your whole body is visible.";

type Props = {
  plan: Prescription;
  movement: Movement;
  info: ExerciseInfo;
  // Therapist's demo video for custom exercises.
  demoVideoUrl?: string;
  demo: boolean;
  uploadConsent: boolean;
  todayCount: number;
  onRep: (
    frames: PoseFrame[],
    evaluation: Evaluation,
    trust: RepTrust,
    clip?: Blob,
  ) => Promise<unknown>;
  onClose: () => Promise<void>;
};

export function LiveSession({
  plan,
  movement,
  info,
  demoVideoUrl,
  demo,
  uploadConsent,
  todayCount,
  onRep,
  onClose,
}: Props) {
  const video = useRef<HTMLVideoElement>(null),
    canvas = useRef<HTMLCanvasElement>(null);
  const stream = useRef<MediaStream | null>(null),
    detector = useRef<PoseLandmarker | null>(null);
  const takes = useRef<Take[]>([]),
    recordingUnsupported = useRef(false);
  const animation = useRef(0),
    generation = useRef(0),
    mounted = useRef(true),
    running = useRef(false),
    evaluating = useRef(false),
    paused = useRef(false),
    readySince = useRef(0),
    lostSince = useRef(0),
    resumeAt = useRef(0);
  const spec = movement.spec;
  const segmenter = useRef(new RepSegmenter(spec));
  const [userPaused, setUserPaused] = useState(false);
  // Live joint angle for the gauge, and the furthest angle of the current rep.
  const [liveAngle, setLiveAngle] = useState<number | null>(null);
  const [peakAngle, setPeakAngle] = useState<number | null>(null);
  const peak = useRef<number | null>(null);
  const further = (a: number, b: number | null) =>
    b === null ? a : spec.direction < 0 ? Math.min(a, b) : Math.max(a, b);
  // Whole seconds left before tracking starts; null while checks are not all ready.
  const [holdLeft, setHoldLeft] = useState<number | null>(null);
  const holdShown = useRef<number | null>(null);
  const [camera, setCamera] = useState(false),
    [loading, setLoading] = useState(false),
    [active, setActive] = useState(false);
  // "Move a little closer" or "Step back a little" beside the distance check.
  // Starts as "Step into view" so the overlay asks for that until someone is detected.
  const [distanceTip, setDistanceTip] = useState("Step into view");
  const distanceHint = useRef("Step into view");
  const [checks, setChecks] = useState({
    body: false,
    light: false,
    distance: false,
  });
  const [feedback, setFeedback] = useState(
    "Set up your space, then turn on your camera.",
  );
  // Shown once, when this session takes today's count up to the daily target.
  // Tracking pauses until the patient chooses to finish or keep going.
  const [finishPrompt, setFinishPrompt] = useState(false);
  const targetPrompted = useRef(todayCount >= plan.daily_target);
  const [error, setError] = useState(""),
    [done, setDone] = useState(0),
    [unclear, setUnclear] = useState(0);
  // The last rep's range of motion and trust flag.
  const [last, setLast] = useState<RepTrust | null>(null);
  const smallCanvas = useRef<HTMLCanvasElement | null>(null);
  const tone = last ? (last.trusted ? "correct" : "inconclusive") : "";

  const discardTake = (take: Take) => {
    take.rec.ondataavailable = null;
    take.rec.onstop = null;
    if (take.rec.state !== "inactive") take.rec.stop();
  };
  const discardTakes = () => {
    takes.current.forEach(discardTake);
    takes.current = [];
  };

  const newTake = (): Take | null => {
    if (!stream.current || !window.MediaRecorder) return null;
    const mime = ["video/webm;codecs=vp8", "video/webm", "video/mp4"].find(
      (m) => MediaRecorder.isTypeSupported(m),
    );
    if (!mime) return null;
    try {
      const rec = new MediaRecorder(stream.current, {
        mimeType: mime,
        videoBitsPerSecond: 700000,
      });
      const take: Take = { rec, started: performance.now(), chunks: [] };
      let size = 0;
      rec.ondataavailable = (event) => {
        size += event.data.size;
        if (size <= 10 * 1024 * 1024) take.chunks.push(event.data);
        else take.chunks = [];
      };
      rec.onstop = () =>
        take.done?.(
          take.chunks.length
            ? new Blob(take.chunks, { type: mime })
            : undefined,
        );
      rec.start(250);
      return take;
    } catch {
      return null;
    }
  };

  // While the patient waits at rest, keep two staggered recordings. The older
  // one is kept when movement starts, so every clip has 1.5-3 s of lead-in.
  const rollTakes = (now: number) => {
    if (recordingUnsupported.current) return;
    const list = takes.current;
    if (list.length && now - list[0].started >= LEAD_IN_MAX_MS)
      discardTake(list.shift()!);
    const newest = list.at(-1);
    if (
      !newest ||
      (list.length < 2 && now - newest.started >= LEAD_IN_MAX_MS / 2)
    ) {
      const take = newTake();
      if (take) list.push(take);
      else recordingUnsupported.current = true;
    }
  };

  const keepOldestTake = () => {
    takes.current.slice(1).forEach(discardTake);
    takes.current = takes.current.slice(0, 1);
  };

  // Keep recording briefly after the return to rest, then hand back the clip.
  const finishTake = async (): Promise<
    { blob?: Blob; started: number } | undefined
  > => {
    keepOldestTake();
    const take = takes.current.pop();
    if (!take) return undefined;
    await new Promise((resolve) => setTimeout(resolve, POST_ROLL_MS));
    return new Promise((resolve) => {
      take.done = (blob) => resolve({ blob, started: take.started });
      if (take.rec.state === "inactive") resolve({ started: take.started });
      else take.rec.stop();
    });
  };

  useEffect(() => {
    if (targetPrompted.current || todayCount < plan.daily_target) return;
    targetPrompted.current = true;
    paused.current = true;
    running.current = false;
    setActive(false);
    segmenter.current.reset();
    discardTakes();
    setFinishPrompt(true);
  }, [todayCount, plan.daily_target]);

  const evaluate = async (segment: PoseFrame[]) => {
    if (evaluating.current) return;
    evaluating.current = true;
    running.current = false;
    setActive(false);
    const segmentStart = segmenter.current.lastStart;
    try {
      const take = await finishTake();
      const clip = take?.blob;
      // Start the saved pose where the video starts, so the overlay lines up.
      const frames = clip
        ? alignLeadIn(spec, segment, take.started - segmentStart)
        : segment;
      // The rule verdict is still stored, but not shown: the research found it unreliable.
      const local = movement.classify(frames, plan.confidence_threshold);
      const trust = repTrust(frames, spec);
      await onRep(frames, local, trust, clip);
      if (!mounted.current) return;
      setLast(trust);
      setDone((n) => n + 1);
      if (!trust.trusted) setUnclear((n) => n + 1);
      setFeedback(
        trust.trusted
          ? "Range of motion " + Math.round(trust.rom) + "°."
          : UNCLEAR_HINT,
      );
      running.current = true;
      setActive(true);
    } catch (e) {
      resumeAt.current = performance.now() + ERROR_PAUSE_MS;
      setError(
        e instanceof Error ? e.message : "The repetition could not be saved.",
      );
      setFeedback(
        "We could not confirm this rep was saved. Check your history before trying it again.",
      );
    } finally {
      evaluating.current = false;
    }
  };

  const stopCamera = () => {
    generation.current += 1;
    cancelAnimationFrame(animation.current);
    running.current = false;
    stream.current?.getTracks().forEach((track) => track.stop());
    stream.current = null;
    detector.current?.close();
    detector.current = null;
    discardTakes();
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

  async function startCamera() {
    setLoading(true);
    setError("");
    const current = ++generation.current;
    if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia) {
      // Browsers only expose the camera on HTTPS or localhost, not on a LAN IP over plain HTTP.
      setError(
        "The camera only works on a secure page. Open PhysioTrace over HTTPS or at http://localhost on this device.",
      );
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
      setFeedback(
        "Find your starting position. Tracking starts on its own once every setup check is ready.",
      );
      let lastSample = 0,
        lastVideo = -1;
      smallCanvas.current = document.createElement("canvas");
      smallCanvas.current.width = 32;
      smallCanvas.current.height = 24;
      const loop = (now: number) => {
        if (
          generation.current !== current ||
          !video.current ||
          !detector.current
        )
          return;
        if (
          video.current.readyState >= 2 &&
          now - lastSample >= 100 &&
          video.current.currentTime !== lastVideo
        ) {
          lastSample = now;
          lastVideo = video.current.currentTime;
          try {
            const result = detector.current.detectForVideo(video.current, now);
            const points = result.landmarks[0]?.map((p) => ({
              x: p.x,
              y: p.y,
              z: p.z,
              visibility: p.visibility ?? 0,
            }));
            const ctx = canvas.current?.getContext("2d");
            const loss = trackingLoss(lostSince.current, !!points, now);
            lostSince.current = loss.lostSince;
            if (!points && !loss.reset) {
              // A brief miss: keep the last skeleton, reading, and rep in progress.
            } else if (points && ctx) {
              drawSkeleton(ctx, points, 640, 480);
              const sides = [
                [0, 11, 23, 27, 31],
                [0, 12, 24, 28, 32],
              ];
              // Custom exercises need the joints their model measures.
              const customJoints = [
                ...new Set(
                  spec.combine === "visible"
                    ? spec.joints[
                        Math.min(...spec.joints[0].map((i) => points[i].visibility)) >=
                        Math.min(...spec.joints[1].map((i) => points[i].visibility))
                          ? 0
                          : 1
                      ]
                    : spec.combine === "left"
                      ? spec.joints[0]
                      : spec.combine === "right"
                        ? spec.joints[1]
                        : spec.joints.flat(),
                ),
              ];
              const indices =
                plan.exercise === "custom"
                  ? customJoints
                  : plan.exercise === "squat"
                  ? sides.reduce((best, side) =>
                      Math.min(...side.map((i) => points[i].visibility)) >
                      Math.min(...best.map((i) => points[i].visibility))
                        ? side
                        : best,
                    )
                  : [0, 11, 12, 15, 16, 23, 24, 27, 28];
              // Joints only need to be inside the frame: hands on the floor at
              // the bottom of a push-up sit right at the lower edge.
              const body = indices.every(
                (i) =>
                  points[i].visibility >= RULES.visible &&
                  points[i].x >= 0 &&
                  points[i].x <= 1 &&
                  points[i].y >= 0 &&
                  points[i].y <= 1,
              );
              const distance = distanceCheck(
                points,
                video.current.videoWidth / video.current.videoHeight,
              );
              if (distance.hint !== distanceHint.current) {
                distanceHint.current = distance.hint;
                setDistanceTip(distance.hint);
              }
              const sample = smallCanvas.current!.getContext("2d", {
                willReadFrequently: true,
              });
              let brightness = 0;
              if (sample) {
                sample.drawImage(video.current, 0, 0, 32, 24);
                const pixels = sample.getImageData(0, 0, 32, 24).data;
                for (let i = 0; i < pixels.length; i += 4)
                  brightness += (pixels[i] + pixels[i + 1] + pixels[i + 2]) / 3;
                brightness /= pixels.length / 4;
              }
              const setup = {
                body,
                distance: distance.ok,
                light: brightness > 35 && brightness < 245,
              };
              setChecks(setup);
              const reading = measureSpec(
                spec,
                points,
                video.current.videoWidth / video.current.videoHeight,
              );
              const angleNow =
                reading.quality >= RULES.visible
                  ? Math.round(reading.angle)
                  : null;
              setLiveAngle(angleNow);
              // Start tracking on its own once every check has held steadily.
              if (!running.current && !evaluating.current && !paused.current) {
                const next = autoStart(
                  readySince.current,
                  setup.body && setup.light && setup.distance,
                  now,
                  resumeAt.current,
                  READY_HOLD_MS,
                );
                readySince.current = next.readySince;
                const left = next.readySince
                  ? Math.max(
                      1,
                      Math.ceil(
                        (Math.max(
                          READY_HOLD_MS - (now - next.readySince),
                          resumeAt.current - now,
                        )) /
                          1000,
                      ),
                    )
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
                  setError("");
                  setFeedback(
                    "Tracking started. Return to your starting position between repetitions.",
                  );
                }
              }
              if (running.current) {
                if (!segmenter.current.active) rollTakes(now);
                // Poor tracking during an active rep must reach the classifier as uncertainty.
                const wasActive = segmenter.current.active;
                const frames = segmenter.current.push({
                  t: now,
                  points,
                  aspect_ratio:
                    video.current.videoWidth / video.current.videoHeight,
                });
                if (!wasActive && segmenter.current.active) {
                  keepOldestTake();
                  peak.current = null;
                }
                if (segmenter.current.active && angleNow !== null) {
                  const next = further(angleNow, peak.current);
                  if (next !== peak.current) {
                    peak.current = next;
                    setPeakAngle(next);
                  }
                }
                if (wasActive && !segmenter.current.active && !frames)
                  discardTakes();
                if (frames) void evaluate(frames);
              }
            } else if (!points) {
              ctx?.clearRect(0, 0, 640, 480);
              readySince.current = 0;
              setLiveAngle(null);
              setChecks({ body: false, distance: false, light: false });
              // Nobody detected: say so, rather than blaming the lighting.
              if (distanceHint.current !== "Step into view") {
                distanceHint.current = "Step into view";
                setDistanceTip("Step into view");
              }
              if (segmenter.current.active)
                setFeedback(
                  "We lost sight of you mid-rep. Keep your whole body in view, then start the next rep from rest.",
                );
              // Do not join movements on either side of a longer tracking loss.
              segmenter.current.reset();
              discardTakes();
            }
          } catch {
            setError(
              "Pose tracking stopped. Close this session and reopen the camera.",
            );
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

  async function simulate(kind: "trusted" | "unclear") {
    const sample = info.custom?.sample_rep;
    let frames: PoseFrame[];
    if (plan.exercise === "custom") {
      if (!sample?.length) return;
      // Replay a demo rep as recorded, or poorly tracked.
      const changed = sample.map((f, i) =>
        kind === "unclear" ? shaky(f, i, LIMBS) : f,
      );
      // Cut the rep out with the segmenter, exactly as live tracking would.
      const last = changed.at(-1)!;
      const cutter = new RepSegmenter(spec);
      frames =
        [...changed, ...[1, 2, 3].map((k) => ({ ...last, t: last.t + k * 100 }))]
          .map((f) => cutter.push(f))
          .find((r): r is PoseFrame[] => r !== null) ?? changed;
    } else {
      const squat = plan.exercise === "squat";
      const keys = squat
        ? [175, 165, 130, 95, 120, 165, 175]
        : [5, 20, 55, 90, 55, 20, 5];
      // Ten frames a second, like the camera after sampling.
      const angles = keys.flatMap((a, i) =>
        i === keys.length - 1
          ? [a]
          : [0, 1, 2].map((s) => a + ((keys[i + 1] - a) * s) / 3),
      );
      frames = angles.map((a, i) => {
        const frame = demoFrame(
          plan.exercise as BuiltinExercise,
          a,
          i * 100,
          kind === "unclear" ? 0.3 : 0.97,
        );
        return kind === "unclear"
          ? shaky(frame, i, squat ? [25, 26, 27, 28] : [13, 14, 15, 16])
          : frame;
      });
    }
    // Play the simulated movement on the gauge before judging it.
    peak.current = null;
    const step = plan.exercise === "custom" ? 70 : 60;
    for (const f of frames) {
      const a = Math.round(measureSpec(spec, f.points, f.aspect_ratio).angle);
      setLiveAngle(a);
      peak.current = further(a, peak.current);
      setPeakAngle(peak.current);
      await new Promise((resolve) => setTimeout(resolve, step));
    }
    await evaluate(frames);
  }

  async function endSession() {
    stopCamera();
    setCamera(false);
    await onClose();
  }

  function keepGoing() {
    setFinishPrompt(false);
    paused.current = false;
    readySince.current = 0;
  }

  return (
    <section className="session-layout">
      <div>
        <div className="section-heading">
          <div>
            <span className="eyebrow">Your guided session</span>
            <h1>{info.name}</h1>
          </div>
          <button
            className="secondary"
            disabled={evaluating.current}
            onClick={() => void endSession()}
          >
            End session
          </button>
        </div>
        <div className="camera-row">
        <div className="camera-stage">
          <video
            ref={video}
            muted
            playsInline
            className={camera ? "" : "hidden"}
            aria-label="Live camera preview"
          />
          <canvas
            ref={canvas}
            width={640}
            height={480}
            className={camera ? "skeleton-overlay" : "hidden"}
            aria-label="Live pose overlay"
          />
          {!camera && (
            <div className="camera-placeholder">
              <div className="camera-symbol">
                <Icon name="camera" size={40} />
              </div>
              <h2>A little space. A little progress.</h2>
              <p>Your camera stays on this device.</p>
              <button
                className="primary"
                disabled={loading}
                onClick={() => void startCamera()}
              >
                {loading ? "Preparing camera…" : "Turn on camera"}
              </button>
            </div>
          )}
          {finishPrompt && (
            <FinishOverlay
              count={todayCount}
              target={plan.daily_target}
              onFinish={() => void endSession()}
              onContinue={keepGoing}
            />
          )}
          {camera && !active && !userPaused && !finishPrompt && (
            <SetupOverlay
              prompt={setupPrompt(checks, distanceTip, holdLeft)}
              checks={checks}
            />
          )}
          <span className="camera-chip">
            <span className="status-dot" />{" "}
            {camera ? "On-device pose tracking" : "Camera is off"}
          </span>
          <span className="camera-bottom">
            No audio ·{" "}
            {uploadConsent
              ? "Uncertain clips are shared with your therapist"
              : "Video stays on this device"}
          </span>
        </div>
        <MovementGauge
          movement={movement.key}
          angle={camera || demo ? liveAngle : null}
          peak={peakAngle}
        />
        </div>
        <div
          className={"feedback-banner" + (tone ? " tone-" + tone : "")}
          aria-live="polite"
        >
          <span className="feedback-icon" aria-hidden="true">
            <Icon
              name={!last ? "pulse" : last.trusted ? "check" : "camera"}
            />
          </span>
          <div>
            <strong>
              {finishPrompt
                ? "Today’s target reached. Nice work."
                : last?.trusted
                  ? "Rep counted. Keep your pace."
                  : last
                    ? "Rep counted, but tracking was unclear."
                    : active
                        ? "You’re ready. Move at your pace."
                        : "One repetition at a time."}
            </strong>
            <p>{feedback}</p>
          </div>
          {camera && !active && userPaused && (
            <button
              className="primary"
              onClick={() => {
                paused.current = false;
                readySince.current = 0;
                setUserPaused(false);
              }}
            >
              Resume
            </button>
          )}
          {camera && !active && !userPaused && !finishPrompt && (
            <span className="auto-start-hint">
              {holdLeft !== null
                ? "Hold still… starting in " + holdLeft
                : "Starts after all checks stay ready for 2 seconds"}
            </span>
          )}
          {active && (
            <button
              className="secondary"
              onClick={() => {
                paused.current = true;
                setUserPaused(true);
                running.current = false;
                setActive(false);
                segmenter.current.reset();
                discardTakes();
              }}
            >
              Pause
            </button>
          )}
        </div>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        <div className="panel steps-panel">
          <ExerciseSteps steps={info.steps} />
        </div>
        {demo && (
          <div className="demo-controls">
            <strong>Explore the feedback</strong>
            <span>Simulated keypoints, no camera required.</span>
            <button
              className="secondary"
              onClick={() => void simulate("trusted")}
            >
              Good rep
            </button>
            <button
              className="secondary"
              onClick={() => void simulate("unclear")}
            >
              Poorly tracked rep
            </button>
          </div>
        )}
      </div>
      <aside className="session-aside">
        <div className="panel">
          <span className="eyebrow">Today</span>
          <div className="session-count">
            {todayCount}
            <small> / {plan.daily_target}</small>
            <span>reps today</span>
          </div>
          <div
            className="progress-track"
            role="progressbar"
            aria-label="Daily target"
            aria-valuemin={0}
            aria-valuemax={plan.daily_target}
            aria-valuenow={Math.min(todayCount, plan.daily_target)}
          >
            <span
              style={{
                width:
                  Math.min(100, (todayCount / plan.daily_target) * 100) + "%",
              }}
            />
          </div>
          <p>
            This session: {done} reps · {unclear} unclear
            {last && (
              <>
                <br />
                Last rep: {Math.round(last.rom)}° range of motion
                {last.trusted ? "" : " (unclear)"}
              </>
            )}
          </p>
          <div className="divider" />
          <h3>Make room to move</h3>
          {[
            ["body", "Body in frame"],
            ["light", "Even lighting"],
            ["distance", "Comfortable distance"],
          ].map(([key, label]) => (
            <div className="setup-check" key={key}>
              <span
                className={
                  checks[key as keyof typeof checks] ? "check-ready" : ""
                }
              >
                <Icon
                  name={checks[key as keyof typeof checks] ? "check" : "circle"}
                  size={18}
                />
              </span>
              {label}
              {key === "distance" && camera && !checks.distance && distanceTip && (
                <small className="check-hint">{distanceTip}</small>
              )}
            </div>
          ))}
        </div>
        {demoVideoUrl && (
          <div className="panel demo-video-panel">
            <span className="eyebrow">Your therapist&apos;s demo</span>
            <TrimmedVideo
              src={demoVideoUrl}
              start={(info.custom?.demo_start_ms ?? 0) / 1000}
              end={
                info.custom?.demo_end_ms ? info.custom.demo_end_ms / 1000 : null
              }
              controls
              muted
              loop
              playsInline
              aria-label={"Demo of " + info.name}
            />
          </div>
        )}
        <div className="panel soft-panel">
          <span className="eyebrow">Your movement cue</span>
          <h3>Slow, steady, comfortable.</h3>
          <p>{plan.instructions || info.instruction}</p>
          <p className="muted">
            Current baseline: joint angles and tracking confidence. Follow your
            therapist’s prescribed range.
          </p>
        </div>
        <div className="safety-note">
          <strong>Listen to your body.</strong>
          <p>
            Stop if you feel pain. PhysioTrace supports your therapist’s care
            and does not replace it.
          </p>
        </div>
      </aside>
    </section>
  );
}
