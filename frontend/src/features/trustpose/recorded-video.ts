// Reads a recorded exercise video in the browser: MediaPipe runs on every frame at
// 30 FPS, the rate the 3D checker was trained at. The file is opened from the
// device and never uploaded; only the landmarks are kept, in memory.
import { createPoseLandmarker } from "@/features/physio/pose-model";
import { RECORDED_FPS, type RecordedFrame } from "@/features/physio/recorded";

export const MAX_VIDEO_SECONDS = 300;

function seek(video: HTMLVideoElement, seconds: number): Promise<void> {
  return new Promise((resolve, reject) => {
    video.onseeked = () => resolve();
    video.onerror = () => reject(new Error("The video stopped playing in the browser."));
    video.currentTime = seconds;
  });
}

function open(url: string): Promise<HTMLVideoElement> {
  const video = document.createElement("video");
  video.muted = true;
  video.playsInline = true;
  video.preload = "auto";
  return new Promise((resolve, reject) => {
    video.onloadeddata = () => resolve(video);
    video.onerror = () =>
      reject(new Error("This video could not be opened in your browser. Try an MP4 file (H.264), for example from a phone camera."));
    video.src = url;
  });
}

export async function readVideoFrames(
  file: File,
  onProgress: (done: number) => void,
  signal?: AbortSignal,
): Promise<{ frames: RecordedFrame[]; width: number; height: number }> {
  const url = URL.createObjectURL(file);
  try {
    const video = await open(url);
    if (!Number.isFinite(video.duration) || video.duration <= 0) throw new Error("This video has no length.");
    if (video.duration > MAX_VIDEO_SECONDS) throw new Error("Please use a video shorter than 5 minutes.");
    const pose = await createPoseLandmarker();
    try {
      const total = Math.floor(video.duration * RECORDED_FPS);
      const frames: RecordedFrame[] = [];
      for (let i = 0; i < total; i++) {
        if (signal?.aborted) throw new DOMException("Stopped", "AbortError");
        // The middle of each frame, so a seek never lands on a frame boundary.
        await seek(video, (i + 0.5) / RECORDED_FPS);
        const t = (i * 1000) / RECORDED_FPS;
        const result = pose.detectForVideo(video, Math.round(t));
        const image = result.landmarks[0];
        const world = result.worldLandmarks[0];
        frames.push({
          t,
          points: image
            ? image.map((p) => ({ x: p.x, y: p.y, z: p.z, visibility: p.visibility ?? 0, presence: p.presence ?? NaN }))
            : null,
          world: world ? world.map((p) => [p.x, p.y, p.z] as [number, number, number]) : null,
        });
        if (i % 15 === 0) onProgress(i / total);
      }
      onProgress(1);
      return { frames, width: video.videoWidth, height: video.videoHeight };
    } finally {
      pose.close();
    }
  } finally {
    URL.revokeObjectURL(url);
  }
}
