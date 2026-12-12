import type { Rep } from "./types";

// Trusted means the detector flagged it Trusted and it has a range of motion.
export const isTrusted = (rep: Pick<Rep, "trusted" | "rom">) =>
  rep.trusted === true && typeof rep.rom === "number";

export type SessionSummary = { reps: number; trusted: number; unclear: number; roms: (number | null)[] };

// What the patient sees after Finish: every rep counts, Unclear ones are flagged.
export function summarize(reps: Pick<Rep, "trusted" | "rom">[]): SessionSummary {
  const trusted = reps.filter(isTrusted).length;
  return {
    reps: reps.length,
    trusted,
    unclear: reps.length - trusted,
    roms: reps.map((r) => (typeof r.rom === "number" ? Math.round(r.rom) : null)),
  };
}

export const UNCLEAR_REASON = "Tracking was unclear. Make sure your whole body is visible and the room is well lit.";
