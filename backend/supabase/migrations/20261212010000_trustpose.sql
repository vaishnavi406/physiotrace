-- TrustPose (Phase 7): each rep stores its range of motion and the browser
-- detector's trust flag. Only keypoints and these numbers reach the server.
alter table public.exercise_reps
  add column rom double precision check (rom between 0 and 180),
  add column trusted boolean,
  add column trusted_share double precision check (trusted_share between 0 and 1),
  add column joint_trust jsonb check (joint_trust is null or jsonb_typeof(joint_trust) = 'object');

-- Same as the admin_accounts version, plus p_trust. The old signature is dropped
-- so the API cannot call it by mistake.
drop function public.record_care_rep(uuid, uuid, uuid, text, jsonb, jsonb);

create function public.record_care_rep(
  p_patient uuid, p_session uuid, p_client_id uuid, p_exercise text, p_evaluation jsonb, p_frames jsonb,
  p_trust jsonb default null
) returns public.exercise_reps
language plpgsql security definer set search_path = ''
as $$
declare s public.exercise_sessions; profile public.care_profiles; rep public.exercise_reps; plan public.exercise_prescriptions;
begin
  select * into profile from public.care_profiles where id = p_patient and (role = 'patient' or is_admin) for update;
  if not found then raise exception 'Patient unavailable' using errcode = '42501'; end if;
  select * into rep from public.exercise_reps where patient_id = p_patient and client_rep_id = p_client_id;
  if found then
    if rep.session_id <> p_session then raise exception 'Rep identifier belongs to another session' using errcode = '42501'; end if;
    return rep;
  end if;
  select * into s from public.exercise_sessions where id = p_session and patient_id = p_patient for update;
  if not found or s.ended_at is not null or s.started_at < now() - interval '2 hours' then
    raise exception 'Session unavailable' using errcode = '42501';
  end if;
  select * into plan from public.exercise_prescriptions where id = s.prescription_id;
  if plan.exercise <> p_exercise then raise exception 'Exercise mismatch' using errcode = '42501'; end if;
  insert into public.exercise_reps(client_rep_id, session_id, patient_id, prescription_id, exercise,
    exercise_day, label, original_label, error_type, confidence, feedback, model_version, frames, training_consent,
    rom, trusted, trusted_share, joint_trust)
  values(p_client_id, p_session, p_patient, s.prescription_id, p_exercise, (now() at time zone s.timezone)::date,
    p_evaluation->>'label', p_evaluation->>'label', p_evaluation->>'error_type',
    (p_evaluation->>'confidence')::double precision, p_evaluation->>'feedback',
    p_evaluation->>'model_version', p_frames, s.training_consent and profile.training_consent,
    (p_trust->>'rom')::double precision, (p_trust->>'trusted')::boolean,
    (p_trust->>'trusted_share')::double precision, p_trust->'joint_trust')
  returning * into rep;
  return rep;
end;
$$;

revoke all on function public.record_care_rep(uuid, uuid, uuid, text, jsonb, jsonb, jsonb) from public, anon, authenticated;
grant execute on function public.record_care_rep(uuid, uuid, uuid, text, jsonb, jsonb, jsonb) to service_role;
