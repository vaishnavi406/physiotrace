-- TrustPose cleanup: keep only patients, clinicians, assigned exercises, sessions
-- and reps with range of motion and trust flags. Everything else from PhysioTrace
-- (admin, review queue, verdicts, clips, custom exercises, datasets, AI usage,
-- template tables) is removed. Earlier migrations are left as they were, so an
-- existing database upgrades with this one file.

-- 1. Drop policies and triggers that point at things removed below.
drop policy if exists care_profile_read on public.care_profiles;
drop policy if exists care_assignment_read on public.care_assignments;
drop policy if exists prescription_read on public.exercise_prescriptions;
drop policy if exists prescription_create on public.exercise_prescriptions;
drop policy if exists session_read on public.exercise_sessions;
drop policy if exists session_create on public.exercise_sessions;
drop policy if exists rep_read on public.exercise_reps;
drop policy if exists review_read on public.rep_reviews;
drop trigger if exists check_custom_prescription on public.exercise_prescriptions;
drop trigger if exists on_auth_user_created on auth.users;
drop trigger if exists sync_care_profile_name on auth.users;

-- 2. Removed functions (before the tables: some return their row types).
drop function if exists public.admin_list_accounts(), public.admin_list_assignments(),
  public.admin_set_role(uuid, text), public.admin_set_admin(uuid, boolean),
  public.admin_assign(uuid, uuid), public.admin_unassign(uuid, uuid), public.bootstrap_admin(uuid),
  public.is_admin(), public.attach_care_clip(uuid, text), public.attach_exercise_video(uuid, text),
  public.claim_custom_exercise(), public.finish_custom_exercise(uuid, jsonb, text, text),
  public.check_custom_prescription(), public.create_care_dataset(text),
  public.review_care_rep(uuid, text, text, text), public.set_care_consent(boolean, boolean),
  public.increment_ai_usage(uuid), public.handle_new_user(), public.metadata_display_name(jsonb),
  public.sync_care_profile_name(),
  public.record_care_rep(uuid, uuid, uuid, text, jsonb, jsonb),
  public.record_care_rep(uuid, uuid, uuid, text, jsonb, jsonb, jsonb),
  public.can_view_care(uuid), public.is_assigned_therapist(uuid);

-- 3. Removed tables. Custom-exercise plans and their reps go with them.
drop table if exists public.dataset_examples, public.dataset_versions, public.rep_reviews,
  public.notes, public.ai_usage, public.profiles;
delete from public.exercise_reps where exercise not in ('squat', 'shoulder_abduction');
delete from public.exercise_sessions s using public.exercise_prescriptions p
  where p.id = s.prescription_id and p.exercise not in ('squat', 'shoulder_abduction');
delete from public.exercise_prescriptions where exercise not in ('squat', 'shoulder_abduction');
-- cascade drops only the foreign key from exercise_prescriptions and the table's own policies.
drop table if exists public.custom_exercises cascade;
alter table public.exercise_prescriptions drop column if exists custom_exercise_id;

-- 4. Profiles: role chosen at sign-up (patient or clinician), email for "add patient
--    by email", and the time the person agreed to share measurements.
alter table public.care_profiles drop constraint if exists care_profiles_role_check;
update public.care_profiles set role = 'clinician' where role = 'therapist';
alter table public.care_profiles
  add constraint care_profiles_role_check check (role in ('patient', 'clinician')),
  add column email text,
  add column consent_at timestamptz,
  drop column if exists is_admin,
  drop column if exists review_consent,
  drop column if exists training_consent,
  drop column if exists consent_updated_at;
update public.care_profiles p set email = lower(u.email) from auth.users u where u.id = p.id;
create unique index care_profiles_email on public.care_profiles(email);

alter table public.care_assignments rename column therapist_id to clinician_id;
alter table public.care_assignments rename constraint care_assignments_therapist_id_fkey to care_assignments_clinician_id_fkey;
alter table public.exercise_prescriptions rename column therapist_id to clinician_id;
alter table public.exercise_prescriptions rename constraint exercise_prescriptions_therapist_id_fkey to exercise_prescriptions_clinician_id_fkey;
alter table public.exercise_prescriptions drop constraint if exists exercise_prescriptions_custom_check;
alter table public.exercise_prescriptions drop constraint if exists exercise_prescriptions_exercise_check;
alter table public.exercise_prescriptions
  add constraint exercise_prescriptions_exercise_check check (exercise in ('squat', 'shoulder_abduction')),
  drop column if exists confidence_threshold;

alter table public.exercise_sessions
  drop column if exists review_consent,
  drop column if exists training_consent;

-- Reps keep keypoints, range of motion and trust flags. No verdict, no clip.
drop index if exists public.exercise_reps_review_queue;
alter table public.exercise_reps drop constraint if exists exercise_reps_exercise_check;
alter table public.exercise_reps
  add constraint exercise_reps_exercise_check check (exercise in ('squat', 'shoulder_abduction')),
  drop column if exists label,
  drop column if exists original_label,
  drop column if exists error_type,
  drop column if exists confidence,
  drop column if exists feedback,
  drop column if exists model_version,
  drop column if exists clip_path,
  drop column if exists training_consent;

-- 5. Access rules.
create function public.is_my_patient(p_patient uuid) returns boolean
language sql stable security definer set search_path = ''
as $$
  select exists (
    select 1 from public.care_assignments a join public.care_profiles p on p.id = a.clinician_id
    where a.patient_id = p_patient and a.clinician_id = auth.uid() and p.role = 'clinician'
  );
$$;

create function public.can_view_care(p_patient uuid) returns boolean
language sql stable security definer set search_path = ''
as $$
  select auth.uid() = p_patient or public.is_my_patient(p_patient);
$$;

-- A patient also sees the name of each clinician linked to them.
create policy care_profile_read on public.care_profiles for select to authenticated
  using (public.can_view_care(id) or exists (
    select 1 from public.care_assignments a where a.clinician_id = care_profiles.id and a.patient_id = auth.uid()));
create policy care_assignment_read on public.care_assignments for select to authenticated
  using (patient_id = auth.uid() or clinician_id = auth.uid());
create policy prescription_read on public.exercise_prescriptions for select to authenticated
  using (public.can_view_care(patient_id));
create policy prescription_create on public.exercise_prescriptions for insert to authenticated
  with check (clinician_id = auth.uid() and public.is_my_patient(patient_id));
create policy prescription_update on public.exercise_prescriptions for update to authenticated
  using (clinician_id = auth.uid() and public.is_my_patient(patient_id))
  with check (clinician_id = auth.uid() and public.is_my_patient(patient_id));
create policy session_read on public.exercise_sessions for select to authenticated
  using (public.can_view_care(patient_id));
create policy session_create on public.exercise_sessions for insert to authenticated
  with check (
    patient_id = auth.uid() and started_at between now() - interval '1 minute' and now() + interval '1 minute'
    and ended_at is null
    and exists (select 1 from public.care_profiles p where p.id = auth.uid() and p.role = 'patient')
    and exists (select 1 from public.exercise_prescriptions p where p.id = prescription_id
      and p.patient_id = auth.uid() and (now() at time zone exercise_sessions.timezone)::date between p.starts_on and p.ends_on)
  );
create policy rep_read on public.exercise_reps for select to authenticated
  using (public.can_view_care(patient_id));
grant update (daily_target, instructions, starts_on, ends_on) on public.exercise_prescriptions to authenticated;

-- 6. New accounts: the role and the measurement consent come from the sign-up form.
create or replace function public.create_care_profile() returns trigger
language plpgsql security definer set search_path = ''
as $$
begin
  if coalesce(new.raw_user_meta_data->>'consent', '') <> 'true' then
    raise exception 'Agree to storing and sharing your exercise measurements to create an account.';
  end if;
  insert into public.care_profiles(id, display_name, role, email, consent_at)
    values(new.id,
      left(coalesce(nullif(trim(new.raw_user_meta_data->>'display_name'), ''), 'TrustPose user'), 100),
      case when new.raw_user_meta_data->>'role' = 'clinician' then 'clinician' else 'patient' end,
      lower(new.email), now());
  return new;
end;
$$;

-- 7. A clinician links a patient by the email they signed up with. Only patient
--    accounts are found; the patient sees the link on Home and can remove it.
create function public.add_patient_by_email(p_email text) returns public.care_profiles
language plpgsql security definer set search_path = ''
as $$
declare patient public.care_profiles;
begin
  if not exists (select 1 from public.care_profiles where id = auth.uid() and role = 'clinician') then
    raise exception 'Clinician account required' using errcode = '42501';
  end if;
  select * into patient from public.care_profiles where email = lower(trim(p_email)) and role = 'patient';
  if not found then raise exception 'No patient account uses that email.'; end if;
  insert into public.care_assignments(clinician_id, patient_id) values(auth.uid(), patient.id)
    on conflict do nothing;
  return patient;
end;
$$;

create function public.remove_my_clinician(p_clinician uuid) returns void
language plpgsql security definer set search_path = ''
as $$
begin
  delete from public.care_assignments where clinician_id = p_clinician and patient_id = auth.uid();
  if not found then raise exception 'That clinician is not linked to you.'; end if;
end;
$$;

-- 8. Saving a rep: keypoints plus the browser's range of motion and trust flags.
create function public.record_care_rep(
  p_patient uuid, p_session uuid, p_client_id uuid, p_exercise text, p_frames jsonb, p_trust jsonb
) returns public.exercise_reps
language plpgsql security definer set search_path = ''
as $$
declare s public.exercise_sessions; rep public.exercise_reps; plan public.exercise_prescriptions;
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
  select * into plan from public.exercise_prescriptions where id = s.prescription_id;
  if plan.exercise <> p_exercise then raise exception 'Exercise mismatch' using errcode = '42501'; end if;
  insert into public.exercise_reps(client_rep_id, session_id, patient_id, prescription_id, exercise,
    exercise_day, frames, rom, trusted, trusted_share, joint_trust)
  values(p_client_id, p_session, p_patient, s.prescription_id, p_exercise, (now() at time zone s.timezone)::date,
    p_frames, (p_trust->>'rom')::double precision, (p_trust->>'trusted')::boolean,
    (p_trust->>'trusted_share')::double precision, p_trust->'joint_trust')
  returning * into rep;
  return rep;
end;
$$;

revoke all on function public.is_my_patient(uuid), public.can_view_care(uuid),
  public.add_patient_by_email(text), public.remove_my_clinician(uuid) from public, anon;
grant execute on function public.is_my_patient(uuid), public.can_view_care(uuid),
  public.add_patient_by_email(text), public.remove_my_clinician(uuid) to authenticated;
revoke all on function public.record_care_rep(uuid, uuid, uuid, text, jsonb, jsonb) from public, anon, authenticated;
grant execute on function public.record_care_rep(uuid, uuid, uuid, text, jsonb, jsonb) to service_role;

-- 9. Storage: no video is stored any more. Supabase may refuse direct deletes from
--    its storage tables; then remove the buckets in the dashboard (Storage).
do $$
begin
  drop policy if exists "read own uploads" on storage.objects;
  drop policy if exists "insert own uploads" on storage.objects;
  drop policy if exists "update own uploads" on storage.objects;
  drop policy if exists "delete own uploads" on storage.objects;
  delete from storage.buckets where id in ('uploads', 'review-clips', 'exercise-demos')
    and not exists (select 1 from storage.objects o where o.bucket_id = storage.buckets.id);
exception when others then
  raise notice 'Storage cleanup skipped: %', sqlerrm;
end;
$$;
