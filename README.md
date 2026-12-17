# TrustPose

**Rehab measurements you can trust.**

TrustPose measures range of motion (ROM) during home rehab exercises from an
ordinary webcam, and marks every rep **Trusted** or **Unclear**. Clinicians see
progress charts built from Trusted reps only, so a badly tracked rep never
shows up as fake progress.

It is a college mini project (CSE Data Science, BIT). The `research/` folder
holds the study behind it: whether MediaPipe's own visibility score can be
trusted (it is a weak signal), and a small detector that flags bad frames
better. See [PROGRESS.md](PROGRESS.md) for the results.

Built on PhysioTrace (MIT).

## What it does

- **Patients** sign up, see today's exercises, and start a session. The camera
  view shows their skeleton, the rep count and the last rep's ROM. When a rep
  is Unclear they get one hint: "Tracking was unclear. Make sure your whole
  body is visible and the room is well lit." After
  Finish they see a summary of every rep.
- **Clinicians** sign up, add patients by the email the patient signed up with,
  assign and edit exercises (bodyweight squat, standing shoulder abduction)
  with an optional minimum range a movement must reach to count, and see each
  patient's ROM chart and recent sessions with "Data trust: n of m reps" and
  both sides of every rep ("L 9° · R 35°").
- **Recorded videos:** instead of the live camera, a patient can choose a video
  of themselves from their device. It is analysed in the browser at 30 frames a
  second; ROM is the corrected 3D angle (Kalman filter and bone-length depth
  correction) with MediaPipe's raw value shown beside it, and each rep is checked
  by the 3D checker. See `docs/decisions.md` (2026-12-17).
- **Privacy:** video never leaves the patient's device. MediaPipe runs in the
  browser, and the TrustPose detector scores each rep there too. The API
  receives only keypoints, ROM and trust flags. Patients agree to this at sign-up
  and can remove a clinician from their Home page.

## How a rep is judged

1. MediaPipe Pose Landmarker (full model) finds 33 body landmarks at 10 frames a second.
2. The rep is cut out when the main joint angle leaves and returns to rest.
3. The detector (`research/models/detector.json`, a logistic regression on 18
   features such as visibility, bone-length change and jitter) scores every
   frame of every joint. A frame is trusted when its score is below 0.267.
4. A joint is **Trusted** when at least 50% of its frames are trusted. ROM is
   measured from all frames. Both thresholds live in
   `frontend/src/features/physio/trust-config.ts`.

The browser code (`trust.ts`) is a copy of the research code, and a test checks
that both give the same scores.

## Run it locally

You need Node.js 24, [uv](https://docs.astral.sh/uv/) and a free
[Supabase](https://supabase.com) project.

1. Fill in the four Supabase values in `.env` at the repo root (copy
   `.env.example` if `.env` is missing). Each line says where to find the value.
   In the Supabase dashboard, turn off **Authentication > Sign In / Providers >
   Email > Confirm email**.
2. Apply the database migrations once:

   ```bash
   cd backend
   npx supabase db push --db-url "$SUPABASE_DB_URL"
   ```

3. Start the API and the web app in two terminals:

   ```bash
   cd backend && uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
   cd frontend && npm ci && npm run dev
   ```

   On Windows, `.\scripts\backend.ps1` and `.\scripts\frontend.ps1` do the same.

4. Open <http://localhost:3000>, create a clinician and a patient account, and
   add the patient from the clinician's Patients page.

## Tests

```bash
cd frontend && npm test && npm run typecheck
cd backend && uv run pytest
cd research && .venv/Scripts/python -m pytest   # the frozen research code
```

## Layout

| Folder | What is in it |
|---|---|
| `frontend/` | Next.js app: sign-in, patient and clinician screens, pose tracking and the detector |
| `backend/` | FastAPI app and the Supabase migrations |
| `research/` | The study: data pipeline, analyses, the trained detector (frozen) |
| `ml/fixtures/` | The fixture that keeps the browser detector equal to the research one |

## Credit

TrustPose is built on PhysioTrace, made by the Hack the
Change 2026 team and released under the MIT licence (see [LICENSE](LICENSE)).
The REHAB24-6 dataset used in the research is by Černek, Sedmidubský and
Budíková (2024).
