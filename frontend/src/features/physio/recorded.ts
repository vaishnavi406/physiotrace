// Analysis of a recorded exercise video, done in the browser like the live session:
// 1. reps are cut with the live rule (RepSegmenter, fed at 10 FPS as live),
// 2. each joint's 3D angle is corrected over the whole video (correction.ts),
// 3. every frame of a rep is scored by the 3D checker at 30 FPS (checker3d.ts).
// Each rep's range of motion is the corrected 3D range; the raw range is kept too.
import { CHECKER, badFrameScore, checkerFeatures, type Frame3d } from "./checker3d.ts";
import { angle3, correctPoints, type Vec3 } from "./correction.ts";
import { measureSpec, RepSegmenter, SPECS, TRACKING_GRACE_MS, type BuiltinExercise, type Point, type PoseFrame } from "./engine.ts";
import { countingRom, countsAsRep, SIDES } from "./rep-rules.ts";
import { TRUSTED_SHARE } from "./trust-config.ts";
import { headlineSide, JOINTS, JOINT_NAMES, percentile, sampleFrames, type JointName, type JointTrust } from "./trust.ts";

export const RECORDED_FPS = 30; // the 3D checker was trained at 30 FPS
const SEGMENT_FPS = 10; // the live rep rule runs at 10 FPS
const MAX_FRAMES = 180; // the API keeps at most this many frames per rep

export type RecordedPoint = Point & { presence: number };
export type RecordedFrame = {
  t: number; // milliseconds from the start of the video
  points: RecordedPoint[] | null; // normalised image landmarks, null when no pose
  world: Vec3[] | null; // world landmarks in metres
};
export type RecordedTrust = {
  rom: number;
  rom_raw: number;
  trusted: boolean;
  trusted_share: number;
  joint_trust: Record<JointName, JointTrust>;
  source: "video";
};
export type RecordedRep = {
  start: number; // seconds in the video
  end: number;
  counted: boolean; // reached the prescribed minimum range
  countingRom: number;
  joint: JointName; // the side reported
  frames: PoseFrame[]; // 10 FPS, relative times, for the skeleton replay
  trust: RecordedTrust;
};

const rangeOf = (values: number[]) => {
  const finite = values.filter(Number.isFinite);
  return finite.length ? Math.max(...finite) - Math.min(...finite) : 0;
};
const round = (value: number, digits = 2) => Math.round(value * 10 ** digits) / 10 ** digits;

// Raw and corrected 3D angle of one joint over the whole video. Knees and shoulders
// get the research pipeline's correction; elbows and hips stay raw.
export function jointAngles(frames: RecordedFrame[], joint: JointName, fps = RECORDED_FPS) {
  const ids = JOINTS[joint];
  const missing: Vec3 = [NaN, NaN, NaN];
  const points = frames.map((f) => ids.map((id) => f.world?.[id] ?? missing) as [Vec3, Vec3, Vec3]);
  const raw = points.map((p) => angle3(...p));
  const target = joint.endsWith("knee") ? "knee" : joint.endsWith("shoulder") ? "shoulder" : null;
  if (!target) return { raw, corrected: raw };
  const fixed = correctPoints(points, fps, CHECKER.correction[target]);
  return { raw, corrected: fixed.map((p) => angle3(...p)) };
}

// The side whose rep-rule angle moves most over the whole video (5th to 95th
// percentile), like research/pipeline.py pick_side. The live rule follows the
// side MediaPipe is surer of in each frame, which in a side view can be the far,
// hidden knee that hardly moves; a recorded video lets us look at all of it first.
// It uses the same 2D angle the rule cuts reps on: the hidden knee's 3D angle can
// wobble more than the visible one's while its 2D angle stays flat.
export function movingSide(frames: RecordedFrame[], exercise: BuiltinExercise, aspect: number): 0 | 1 {
  const spec = SPECS[exercise];
  const spread = (["left", "right"] as const).map((combine) => {
    const angles = frames
      .filter((f) => f.points)
      .map((f) => measureSpec({ ...spec, combine }, f.points!, aspect).angle)
      .filter(Number.isFinite);
    return angles.length ? percentile(angles, 95) - percentile(angles, 5) : 0;
  });
  return spread[1] > spread[0] ? 1 : 0;
}

// Frame index ranges [start, end] of the reps, cut with the live rule. For a squat,
// side says which knee to follow; shoulder abduction keeps the mean of both arms.
export function cutReps(frames: RecordedFrame[], exercise: BuiltinExercise, aspect: number, fps = RECORDED_FPS, side?: 0 | 1) {
  const spec = SPECS[exercise];
  const segmenter = new RepSegmenter(
    side !== undefined && spec.combine === "visible" ? { ...spec, combine: side === 0 ? "left" : "right" } : spec,
  );
  const step = Math.max(1, Math.round(fps / SEGMENT_FPS));
  const cuts: [number, number][] = [];
  let lastPose = -Infinity;
  frames.forEach((frame, i) => {
    if (i % step) return;
    if (!frame.points) {
      // Like the live session: a short miss keeps the rep, a long one resets it.
      if (frame.t - lastPose > TRACKING_GRACE_MS) segmenter.reset();
      return;
    }
    lastPose = frame.t;
    const points = frame.points.map(({ x, y, z, visibility }) => ({ x, y, z, visibility }));
    if (segmenter.push({ t: frame.t, points, aspect_ratio: aspect })) {
      cuts.push([frames.findIndex((f) => f.t === segmenter.lastStart), i]);
    }
  });
  return cuts;
}

export function analyseRecording(
  frames: RecordedFrame[],
  exercise: BuiltinExercise,
  width: number,
  height: number,
  minRom?: number | null,
  fps = RECORDED_FPS,
): RecordedRep[] {
  const angles = Object.fromEntries(JOINT_NAMES.map((joint) => [joint, jointAngles(frames, joint, fps)])) as Record<
    JointName,
    { raw: number[]; corrected: number[] }
  >;
  return cutReps(frames, exercise, width / height, fps, movingSide(frames, exercise, width / height)).map(([start, end]) => {
    const indices = Array.from({ length: end - start + 1 }, (_, k) => start + k).filter((i) => frames[i].points && frames[i].world);
    const segment: Frame3d[] = indices.map((i) => ({
      image: frames[i].points!.map((p) => [p.x * width, p.y * height, p.z * width, p.visibility, p.presence] as Frame3d["image"][number]),
      world: frames[i].world!,
    }));
    const features = checkerFeatures(segment, width, height, fps);
    const joints = {} as Record<JointName, JointTrust>;
    const rawRanges = {} as Record<JointName, number>;
    for (const joint of JOINT_NAMES) {
      const scores = features[joint].map((row) => badFrameScore(CHECKER, row));
      const share = scores.filter((s) => s < CHECKER.threshold).length / Math.max(scores.length, 1);
      const rep = (values: number[]) => indices.map((i) => values[i]);
      joints[joint] = {
        rom: round(Math.min(rangeOf(rep(angles[joint].corrected)), 180)),
        trusted_share: round(share, 4),
        trusted: share >= TRUSTED_SHARE,
      };
      rawRanges[joint] = round(Math.min(rangeOf(rep(angles[joint].raw)), 180));
    }
    const picked = headlineSide(joints, SIDES[exercise]);
    const t0 = frames[start].t;
    const replay = sampleFrames(
      indices.map((i) => ({
        t: frames[i].t - t0,
        aspect_ratio: width / height,
        points: frames[i].points!.map(({ x, y, z, visibility }) => ({ x, y, z, visibility })),
      })),
      SEGMENT_FPS,
    ).slice(0, MAX_FRAMES);
    return {
      start: t0 / 1000,
      end: frames[end].t / 1000,
      counted: countsAsRep(exercise, joints, minRom),
      countingRom: countingRom(exercise, joints),
      joint: picked,
      frames: replay,
      trust: { ...joints[picked], rom_raw: rawRanges[picked], joint_trust: joints, source: "video" },
    };
  });
}
