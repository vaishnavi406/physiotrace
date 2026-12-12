-- Deleting an account.
-- A patient: their profile, sessions, reps, prescriptions and links go with it.
-- A clinician: only their links and the prescriptions they created go. The
-- patient keeps every session and rep, so a session now stores its own exercise
-- and loses only the pointer to the deleted prescription.

-- 1. Sessions carry their exercise, copied from the prescription on insert.
alter table public.exercise_sessions add column exercise text;
update public.exercise_sessions s set exercise = p.exercise
  from public.exercise_prescriptions p where p.id = s.prescription_id;
alter table public.exercise_sessions
  alter column exercise set not null,
  add constraint exercise_sessions_exercise_check check (exercise in ('squat', 'shoulder_abduction'));

-- The client never chooses the exercise: it always comes from the prescription.
create function public.set_session_exercise() returns trigger
language plpgsql security definer set search_path = ''
as $$
begin
  select p.exercise into new.exercise from public.exercise_prescriptions p where p.id = new.prescription_id;
  return new;
end;
$$;
revoke all on function public.set_session_exercise() from public, anon, authenticated;
create trigger set_session_exercise before insert on public.exercise_sessions
  for each row execute function public.set_session_exercise();

-- 2. Foreign keys. care_profiles already cascades from auth.users.
alter table public.care_assignments
  drop constraint care_assignments_patient_id_fkey,
  add constraint care_assignments_patient_id_fkey
    foreign key (patient_id) references public.care_profiles(id) on delete cascade,
  drop constraint care_assignments_clinician_id_fkey,
  add constraint care_assignments_clinician_id_fkey
    foreign key (clinician_id) references public.care_profiles(id) on delete cascade;

alter table public.exercise_prescriptions
  drop constraint exercise_prescriptions_patient_id_fkey,
  add constraint exercise_prescriptions_patient_id_fkey
    foreign key (patient_id) references public.care_profiles(id) on delete cascade,
  drop constraint exercise_prescriptions_clinician_id_fkey,
  add constraint exercise_prescriptions_clinician_id_fkey
    foreign key (clinician_id) references public.care_profiles(id) on delete cascade;

alter table public.exercise_sessions
  alter column prescription_id drop not null,
  drop constraint exercise_sessions_patient_id_fkey,
  add constraint exercise_sessions_patient_id_fkey
    foreign key (patient_id) references public.care_profiles(id) on delete cascade,
  drop constraint exercise_sessions_prescription_id_fkey,
  add constraint exercise_sessions_prescription_id_fkey
    foreign key (prescription_id) references public.exercise_prescriptions(id) on delete set null;

alter table public.exercise_reps
  alter column prescription_id drop not null,
  drop constraint exercise_reps_patient_id_fkey,
  add constraint exercise_reps_patient_id_fkey
    foreign key (patient_id) references public.care_profiles(id) on delete cascade,
  drop constraint exercise_reps_session_id_fkey,
  add constraint exercise_reps_session_id_fkey
    foreign key (session_id) references public.exercise_sessions(id) on delete cascade,
  drop constraint exercise_reps_prescription_id_fkey,
  add constraint exercise_reps_prescription_id_fkey
    foreign key (prescription_id) references public.exercise_prescriptions(id) on delete set null;

-- 3. Saving a rep checks the exercise against the session, which outlives its prescription.
create or replace function public.record_care_rep(
  p_patient uuid, p_session uuid, p_client_id uuid, p_exercise text, p_frames jsonb, p_trust jsonb
) returns public.exercise_reps
language plpgsql security definer set search_path = ''
as $$
declare s public.exercise_sessions; rep public.exercise_reps;
begin
  if not exists (select 1 from public.care_profiles where id = p_patient and role = 'patient') then
    raise exception 'Patient unavailable' using errcode = '42501';
  end if;
  select * into rep from public.exercise_reps where patient_id = p_patient and client_rep_id = p_client_id;
  if found then
    if rep.session_id <> p_session then raise exception 'Rep identifier belongs to another session' using errcode = '42501'; end if;
    return rep;
  end if;
  select * into s from public.exercise_sessions where id = p_session and patient_id = p_patient for update;
  if not found or s.ended_at is not null or s.started_at < now() - interval '2 hours' then
    raise exception 'Session unavailable' using errcode = '42501';
  end if;
  if s.exercise <> p_exercise then raise exception 'Exercise mismatch' using errcode = '42501'; end if;
  insert into public.exercise_reps(client_rep_id, session_id, patient_id, prescription_id, exercise,
    exercise_day, frames, rom, trusted, trusted_share, joint_trust)
  values(p_client_id, p_session, p_patient, s.prescription_id, p_exercise, (now() at time zone s.timezone)::date,
    p_frames, (p_trust->>'rom')::double precision, (p_trust->>'trusted')::boolean,
    (p_trust->>'trusted_share')::double precision, p_trust->'joint_trust')
  returning * into rep;
  return rep;
end;
$$;
revoke all on function public.record_care_rep(uuid, uuid, uuid, text, jsonb, jsonb) from public, anon, authenticated;
grant execute on function public.record_care_rep(uuid, uuid, uuid, text, jsonb, jsonb) to service_role;
