-- Optional minimum range of motion (degrees) for a movement to count as a rep,
-- set by the clinician per prescription. Null means the exercise default, which
-- lives in the app (frontend/src/features/physio/rep-rules.ts: squat 25, shoulder
-- abduction 40). Healthy REHAB24-6 subjects set the defaults; patients early in
-- recovery may need a lower value.
alter table public.exercise_prescriptions
  add column min_rom smallint check (min_rom between 0 and 180);
grant update (min_rom) on public.exercise_prescriptions to authenticated;
