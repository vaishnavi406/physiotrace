import type { Exercise } from "@/features/physio/engine";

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
};
