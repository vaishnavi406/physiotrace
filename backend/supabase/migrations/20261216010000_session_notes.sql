-- Clinician feedback: one optional note per session (at most 500 characters).
-- Read: the patient and their assigned clinicians (the existing session_read policy).
-- Write: only an assigned clinician, and only the note itself. The time is set
-- here by a trigger, so nobody can backdate it.

alter table public.exercise_sessions
  add column clinician_note text check (char_length(clinician_note) <= 500),
  add column clinician_note_at timestamptz;

create function public.stamp_clinician_note() returns trigger
language plpgsql set search_path = ''
as $$
begin
  if new.clinician_note is distinct from old.clinician_note then
    new.clinician_note := nullif(btrim(new.clinician_note), '');
    new.clinician_note_at := case when new.clinician_note is null then null else now() end;
  end if;
  return new;
end;
$$;

create trigger stamp_clinician_note before update of clinician_note on public.exercise_sessions
  for each row execute function public.stamp_clinician_note();

-- is_my_patient: the caller is a clinician assigned to this patient.
create policy session_note_update on public.exercise_sessions for update to authenticated
  using (public.is_my_patient(patient_id))
  with check (public.is_my_patient(patient_id));

-- Only the note column; ended_at and the rest stay behind finish_care_session.
grant update (clinician_note) on public.exercise_sessions to authenticated;
