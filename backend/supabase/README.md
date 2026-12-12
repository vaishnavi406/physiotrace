# supabase

The database schema as SQL migrations. They run in filename order; never edit
one that has already been applied, add a new file instead.

Apply them to your project from `backend/`:

```bash
npx supabase db push --db-url "$SUPABASE_DB_URL"
```

`SUPABASE_DB_URL` is the Session pooler connection string from the dashboard's
Connect button (see the root `.env`). `config.toml` is only for the optional
local stack.

After `20261213010000_trustpose_cleanup.sql` the tables are:

| Table | Holds |
|---|---|
| `care_profiles` | Name, email, role (`patient` or `clinician`), consent time |
| `care_assignments` | Which clinician sees which patient |
| `exercise_prescriptions` | Exercises a clinician assigned, with an optional minimum range to count a rep |
| `exercise_sessions` | One row per session |
| `exercise_reps` | Keypoints, ROM and trust flags per rep |

`20261213020000_storage_policies.sql` drops the old video-upload policies.
Supabase does not allow SQL to delete storage buckets, so on a database that had
the PhysioTrace buckets (`uploads`, `review-clips`, `exercise-demos`), delete
them once in the dashboard (Storage) or with the Storage API and the secret key:

```bash
curl -X DELETE "$NEXT_PUBLIC_SUPABASE_URL/storage/v1/bucket/uploads" \
  -H "apikey: $SUPABASE_SECRET_KEY" -H "Authorization: Bearer $SUPABASE_SECRET_KEY"
```

## Access rules

Row level security is on for every table and the `anon` role has no access.
Signed-in users can only read: their own profile, the people they are linked to,
and the plans, sessions and reps of linked patients (clinicians) or their own
(patients). Clinicians insert and edit plans for linked patients only (daily
target, instructions and dates). Patients insert their own sessions. Reps are
written by the API with the secret key through `record_care_rep`. Links are made
and removed only through `add_patient_by_email` and `remove_my_clinician`.
Nothing can be deleted directly.

## Deleting an account

`20261213030000_account_deletion.sql` (delete the user in Authentication > Users):

- **Patient:** their profile, links, prescriptions, sessions and reps are deleted.
- **Clinician:** only their links and the prescriptions they created are deleted.
  The patient keeps every session and rep; those rows just lose the pointer to
  the deleted prescription. Sessions store their own exercise for this reason.

`backend/tests/test_account_deletion.py` checks both cases against the database
in a transaction that is rolled back (skipped when `SUPABASE_DB_URL` is unset).
