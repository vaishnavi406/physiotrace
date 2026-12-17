import type { Exercise } from "@/features/physio/engine";
import type { JointName, JointTrust } from "@/features/physio/trust";

export type Role = "patient" | "clinician";
export type Profile = { id: string; display_name: string; email: string | null; role: Role };
export type Prescription = {
  id: string;
  patient_id: string;
  clinician_id: string;
  exercise: Exercise;
  daily_target: number;
  instructions: string;
  starts_on: string;
  ends_on: string;
  min_rom: number | null; // degrees a movement must reach to count; null = exercise default
};
// One rep as the API returns it: no keypoints, only the measurement and trust flag.
export type Rep = {
  id: string;
  session_id: string;
  prescription_id: string | null; // null once the clinician who prescribed it is deleted
  patient_id: string;
  exercise: Exercise;
  exercise_day: string;
  created_at: string;
  rom: number | null;
  trusted: boolean | null;
  trusted_share: number | null;
  joint_trust: Partial<Record<JointName, JointTrust>> | null; // every joint's ROM and trust flag
  // Recorded-video reps: rom is the corrected 3D range and rom_raw MediaPipe's own.
  // Optional so data from before migration 20261217010000 still reads.
  rom_raw?: number | null;
  source?: "live" | "video";
};
// A session with the assigned clinician's optional feedback note.
export type SessionNote = {
  id: string;
  exercise: Exercise;
  started_at: string;
  clinician_note: string | null;
  clinician_note_at: string | null;
};
