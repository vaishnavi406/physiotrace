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
| `exercise_prescriptions` | Exercises a clinician assigned |
| `exercise_sessions` | One row per session |
| `exercise_reps` | Keypoints, ROM and trust flags per rep |
