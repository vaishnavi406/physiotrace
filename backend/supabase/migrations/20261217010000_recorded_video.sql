-- Recorded videos (2026-12-17): a patient can analyse a recorded exercise video in
-- the browser instead of the live camera. Those reps are measured with the corrected
-- 3D angle and the 3D checker. rom_raw keeps MediaPipe's uncorrected range for the
-- same rep; source tells the two kinds of rep apart. The video itself never reaches
-- the server. The API fills both columns right after record_care_rep, which is unchanged.
alter table public.exercise_reps
  add column rom_raw double precision check (rom_raw between 0 and 180),
  add column source text not null default 'live' check (source in ('live', 'video'));
