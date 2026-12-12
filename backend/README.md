# TrustPose API

FastAPI on Python 3.12 (managed by uv) with Supabase. Settings come from the root `.env`.

```bash
uv sync
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
uv run pytest
```

Every route except `GET /health` needs a Supabase access token. Row-level
security in the database decides what each account can read.

| Who | Route | Purpose |
|---|---|---|
| Patient | `GET /physio/today` | Today's exercises, today's reps, linked clinicians |
| Patient | `DELETE /physio/clinicians/{id}` | Stop sharing with a clinician |
| Patient | `POST /physio/sessions` | Start a session for one exercise |
| Patient | `POST /physio/sessions/{id}/reps` | Save a rep: keypoints, ROM and trust flags |
| Patient | `POST /physio/sessions/{id}/finish` | End the session |
| Both | `GET /physio/sessions/{id}` | Session summary (reps without keypoints) |
| Clinician | `GET /physio/patients` | Their patients |
| Clinician | `POST /physio/patients` | Add a patient by email (patient accounts only) |
| Clinician | `GET /physio/patients/{id}` | One patient's exercises and last 90 days of reps |
| Clinician | `POST /physio/prescriptions` | Assign an exercise |
| Clinician | `PATCH /physio/prescriptions/{id}` | Edit reps a day, dates or instructions |

The migrations are in `supabase/migrations` and run in filename order.
`20261213010000_trustpose_cleanup.sql` removes everything TrustPose does not use.
