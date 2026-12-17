# Design decisions

## 2026-11-07: implement PhysioTrace on the existing starter

The user approved `docs/architecture.md`. Keep the Next.js, FastAPI, and Supabase stack. Use private Supabase storage in place of introducing MinIO. Existing email/password auth remains the identity boundary. Application roles are assigned by database administrators; sign-up metadata cannot grant therapist access.

The browser runs MediaPipe Pose Landmarker and a versioned rule-based exercise classifier. The backend repeats the deterministic keypoint checks before recording a rep. Only the backend can call the service-only recording function. Reads and therapist review calls use the patient's or therapist's verified bearer token so PostgreSQL RLS applies. The secret key appears only in the backend `apikey` header.

The API router discovery already in `app/main.py` loads the new feature routes. That entry point is unchanged.

## 2026-11-07: consent and review semantics

Pose sequences and results are care records. Video stays in a bounded browser memory buffer unless an uncertain repetition is uploaded with review consent. Recording is video-only, capped at 10 MiB per rep. A recording started when movement was detected, so it missed the start of the rep (superseded below). Pose-only replay remains available.

Review-upload consent and future-training consent are separate and default off. A session snapshots consent. Upload checks the current consent again after storage completes; a concurrent revocation rejects attachment and removes that new upload. Revoking review consent hides prior clips; an already issued signed URL expires within 60 seconds. Revoking training consent removes dataset memberships and opts prior reps out permanently. A later opt-in applies only to newly recorded eligible reps.

Review is one transaction with a row lock and a unique rep label. A correct label changes the original record, preserving its exercise day in the patient's chosen timezone. Counting queries read that record directly, so reviews cannot increment a counter twice. Unique patient/client rep identifiers make network retries safe.

## 2026-11-07: no training in this implementation

Use uv-managed Python 3.12.16 and a committed lockfile. CUDA 12.8 PyTorch and NumPy live in the optional `ml` group. The API does not import either package. Dataset version and membership tables support an explicit future offline export; labeling a rep does not create a dataset or start training.

The initial rule ranges are prototype defaults for the two MVP movements, not validated clinical assessments. Confidence thresholds can be prescribed; the fixed range checks need therapist validation before clinical use. No public rehabilitation dataset or raw exercise footage was downloaded.

## 2026-11-07: CUDA or MLX for offline ML

The offline `ml` group installs one accelerator stack per platform: CUDA 12.8 PyTorch on Windows and Linux, and MLX on Apple Silicon macOS. PyTorch is no longer installed on macOS, because CPU or MPS torch is not a target. `backend/check_accelerator.py` picks CUDA first, then MLX, and exits non-zero when neither is usable, so a CPU-only environment is reported instead of silently used. Future training code should import `pick_accelerator()` from that module rather than probing devices itself. The API still imports neither package.

## 2026-11-07: frontend legibility and rep result feedback

Patients may read the screen from a distance during exercise, so the minimum text size was raised (most labels went from 8 to 10 px and 10 px text went to 12 px) and the font stack now starts with the platform UI font. The live session shows the latest rep result in a tinted banner, and an incorrect or uncertain rep scrolls its replay into view, matching the "pause and replay the last rep" routing rule. The session side panel shows today's accepted reps against the prescribed target. Arrows that looked like links on non-interactive cards were removed.

## 2026-11-07: recalibrate the rule baseline (rules-1.1.0)

Real sessions sent most good reps to review or marked them not counted. Confidence was the raw MediaPipe visibility of the weakest joint, compared against 0.8, and the lite pose model often reports 0.6 to 0.85 for knees and ankles that are clearly in frame. Confidence is now `(visibility - 0.3) / 0.4`, clamped to 0..1, so 0.7 visibility is fully trusted, 0.62 meets the default 0.8 threshold, and 0.5 still goes to review. Prescribed thresholds and the database default are unchanged. The single-frame drop-out cap moved from 0.35 to 0.2 visibility and the frame-gap cap from 500 to 700 ms. Segmentation gates on visibility 0.5, MediaPipe's own visible cut-off.

Ranges were widened for rehabilitation patients: squat knee angle at the bottom 50 to 130 degrees (was 55 to 115), standing at 155 or more (was 160); shoulder abduction peak 70 to 130 degrees (was 75 to 115), rest at 35 or less (was 30), asymmetry limit 35 degrees (was 30); minimum rep time 1.0 s (was 1.2 s). Browser and backend share the same constants and the version is now `rules-1.1.0`. These are still prototype defaults that need therapist validation.

Training from YouTube videos was requested and declined. The project rules forbid scraping YouTube or other websites, and downloading its videos breaks its terms. Calibration data should come from licensed rehab datasets (UI-PRMD, KIMORE after a license check), the team's own recorded reps, or therapist-accepted reps from patients with training consent.

## 2026-11-07: automatic start and visible instructions

Tracking starts on its own once body-in-frame, lighting, and distance checks have held for 2 s (1.5 s at first), replacing the Begin set button. After an incorrect or uncertain rep it waits 3 s for the replay, then resumes when the checks hold again. Pause stops automatic restarts until the patient presses Resume. Step-by-step instructions for each exercise appear on the Today page cards and below the camera in the session.

## 2026-11-07: rep videos for the therapist and in patient history

Every rep the camera records is now kept on the patient's device in IndexedDB (newest 60 clips), and the history page plays it with the skeleton overlay. This is local storage, not an upload, so it stays within "video stays on the device". If the browser blocks storage, history falls back to the pose replay.

The therapist review plays the real video first, with a toggle for the skeleton overlay. Uploading a clip to the therapist still requires the patient's review-sharing consent, as required by the project rules; without it the therapist sees the pose replay and a note saying no video was shared. The session screen states which mode is active. In the demo, where nothing leaves the browser, the therapist view plays the local clip of a camera-recorded rep. A patient's history also plays clips they shared from another device, through the existing signed-URL route.

## 2026-11-07: demo data survives refreshes

The demo's reps, therapist reviews, and privacy choices are saved in the browser's localStorage under `physiotrace-demo-v1`, and demo clips use the same on-device clip store as real sessions. Nothing is sent to the server. A "Clear demo data" button in the demo banner, behind a confirmation, removes the saved state and the demo clips. Saving waits until the restore has rendered, so React's development double effects cannot overwrite saved data with the empty starting state. If storage is blocked or full, the demo keeps working in memory.

## 2026-11-07: rep clips start before the movement

Clips used to start when the segmenter detected movement, about 30 degrees into a squat, plus encoder start-up time, and stopped the instant the patient was back at rest. While tracking waits at rest, the session now keeps two staggered recordings and restarts the older one every 3 s; when movement starts it keeps the older one, so each clip has 1.5 to 3 s of lead-in. Recording continues for 0.5 s after the return to rest.

The segmenter keeps up to 3 s of resting pose before a rep, and the saved pose sequence is trimmed to start where the video starts so the skeleton overlay lines up with it. Both classifiers first drop lead-in frames beyond the two resting frames before movement, which is what the segmenter always supplied, so the lead-in never changes duration, tempo, or labels. The 15 s abort now counts from movement start. Sequences stay within the 180-frame and 20 s limits.

## 2026-11-07: movement gauge beside the camera

A vertical gauge next to the camera shows the live knee angle (squat, filling downward) or arm angle (shoulder abduction, filling upward), the counting range as a striped target band, and a marker for the furthest point of the current rep, with a cue such as "Go a little lower" or "Good depth. Stand up slowly". `movementProgress` in `engine.ts` derives the band from the same `RULES` the classifier uses, so the gauge and the label always agree. The reading is shown only when tracking visibility is at least 0.5. Demo reps animate the gauge before they are judged. On phones the camera's idle text is shortened so the camera and gauge fit side by side.

## 2026-11-07: therapist-defined exercises trained from a demo video

Approved by the user before implementation. Therapists add an exercise with a name, steps, camera view, and a demo video they upload or record in the app. The browser extracts pose keypoints from the video at 10 fps with the existing MediaPipe setup, so training uses keypoint sequences, never raw video, and the worker needs no video decoding or new dependencies.

Training runs in a separate Python worker (`ml/worker.py`, started with `scripts/worker.sh`), chosen by the user so the API never trains. It claims queued exercises through a service-only RPC (`for update skip locked`), fits the model, and records ready or failed with a reason the therapist sees. A worker that dies mid-fit leaves the row in `training`; the therapist resubmits (marked `ponytail:`).

The model is a template, not a neural network, because one demo video is too little data for one. The fitter picks the joint angle (elbows, shoulders, hips, knees, left/right pairs) with the largest range, derives the rest and movement edges (20% and 35% of the demo excursion), a counting band (75% to 135% of the mean demo excursion), a minimum rep time (half the demo mean, at least 0.6 s), and a 32-point time-normalized trajectory template of up to four moving joints with a tolerance of at least 15 degrees. A fit is rejected unless most demo reps pass their own model. numpy runs on the CPU here because the fit gains nothing from a GPU; the CUDA/MLX rule applies to future neural-network training.

The evaluator exists in TypeScript (live feedback) and pure Python (the API re-checks custom reps and cannot import numpy). The fitter exists in Python (worker) and TypeScript (the demo, which has no backend, and the instant "Found N reps" preview before a therapist saves). `ml/fixtures/demo_curl.json` and its expected fit are checked by both test suites so the ports cannot drift.

The engine now describes every movement with a `MovementSpec` (primary angle, direction, edges, band); the two built-ins use specs built from `RULES` and behave exactly as before. Custom prescriptions use `exercise = 'custom'` plus `custom_exercise_id`; a trigger allows only the therapist's own ready exercises. Patients see a custom exercise only once it is prescribed to them, and demo videos are served with 10-minute signed URLs.

## 2026-11-07: trim the demo video before training

Therapists can upload or record a longer video (up to 10 minutes and 50 MiB; recordings stop at 3 minutes) and choose the part used for the model with start and end handles, between 2 and 60 seconds. Only that part is analysed; demo keypoints start at 0 at the trim start. The original file is uploaded unchanged and the trim is stored as `demo_start_ms` and `demo_end_ms` (migration `20261108030000_custom_exercise_trim.sql`); every player loops between those times. This avoids re-encoding in the browser, which would be slow, lose quality, and is unavailable in Safari. The API rejects trims outside 2 to 60 seconds or keypoints that run past the trim.

## 2026-11-07: distance check from torso length; therapist sections

The "Comfortable distance" check used the vertical spread of the exercise's own joints. That shrinks during a squat, is tiny for arm-only custom exercises, and is skewed side-on, where the far side is hidden. It now uses torso length (shoulder to hip, on the clearer side, aspect-corrected) in frame heights: 0.12 to 0.34 passes, which roughly matches a standing body filling 40% to 100% of the frame and still works seated or side-on. The session shows "Move a little closer" or "Step back a little" when it fails.

The therapist workspace now has sidebar sections like the patient view: Review queue (with a count), Patients & plans (each assigned patient's current plans, from a new `prescriptions` list in the therapist overview, and the prescription form), and Your exercises. Saving a prescription shows a confirmation next to the button with the exercise, patient, target, and dates.

## 2026-11-07: keep tracking through brief misses; full pose model

Floor exercises such as push-ups lost the body often: any frame where MediaPipe found no pose reset the rep in progress and discarded its recording. A miss now keeps the rep, the last skeleton, and the gauge reading for up to 600 ms (`TRACKING_GRACE_MS`, just under the classifier's 700 ms gap limit, so a rep that survives the grace is still judged normally). A longer loss resets as before and tells the patient they went out of view mid-rep.

The browser now uses MediaPipe's full pose model instead of lite (9.4 MB instead of 5.8 MB, fetched by `npm run pose:setup`). It is more reliable for bodies that are not upright, at about twice the cost per frame, which fits within the 100 ms sampling interval. Detection, presence, and tracking confidence went from 0.6 to 0.5; per-joint visibility (`RULES.visible`) still decides what counts. The same model is used to extract keypoints from therapist demo videos.

## 2026-11-07: side-on demos follow the visible side (template-1.1.0)

A side-on push-up demo produced a target band in the wrong place and a "Body in frame" check that dropped near the floor. Three causes, reproduced with a synthetic side-on push-up fixture (`ml/fixtures/make_demo_pushup.py`, with a hidden far arm that has middling visibility and noisy guesses, as MediaPipe produces):

- The fitter scored left and right joints separately, so the hidden far limb's noisy range could drive the fit and its angles entered the movement-shape check. Side-on fits now follow the clearer side of each left/right pair frame by frame, always use the "visible" combine, and store active angles as pairs (`sideAgnostic`), measured on whichever side the camera sees better in each rep. A patient facing the other way from the demo is measured correctly.
- Rest came from the first 10 frames, so a trim that started mid-rep put the rest edge at 107 degrees instead of about 147 and moved the band; full push-ups then failed as the wrong movement. Rest is now the end of the range nearest the clip's first and last frames, taken as the median of frames dwelling there.
- "Body in frame" required joints 2% away from every edge; hands on the floor sit at the bottom edge. Joints now only need to be inside the frame.

Front-view fits are unchanged apart from the rest estimate (the curl fixture's rest edge moved by 0.3 degrees). The model version is `template-1.1.0`; older models still evaluate as before, so exercises fitted earlier need to be added again to get the fix.

## 2026-11-07: OpenAI-compatible LLM endpoint

`POST /ai/chat` now calls the OpenAI-compatible Chat Completions API (`{LLM_BASE_URL}/chat/completions`, key as a Bearer token) instead of Anthropic's Messages API, so the team can switch providers by changing settings. The user plans to use Gemini, whose OpenAI-compatible base URL is the default in `.env.example`. `ANTHROPIC_API_KEY` is replaced by `LLM_API_KEY`, and `LLM_BASE_URL` is new; `LLM_MODEL` stays empty until someone copies a current model id from the provider. The request sends `max_tokens`, which Gemini and most compatible providers accept; OpenAI's reasoning models would need `max_completion_tokens`. The daily limit, auth, and the reply shape for the frontend are unchanged, and the LLM is still not used by any care feature.

## 2026-11-07: Google sign-in and admin accounts

Approved by the user before implementation. Sign-in adds Google through Supabase OAuth with PKCE: a server action starts the flow and `/auth/callback` exchanges the code for a session. New Google accounts start as patients; the profile trigger now also reads Google's `full_name` or `name`, and metadata still never grants a role.

Admins are a separate flag (`care_profiles.is_admin`), so an admin can also be a therapist. The user chose account management only: admins list accounts (with email and provider), set patient or therapist, promote or demote admins, and assign or unassign patients through security-definer functions that check the caller is an admin. Clinical read policies are unchanged, so admins see reps, clips, and feedback only for patients assigned to them. Admins can use the patient and therapist experience for their own relationships (sessions, consent, and reviews accept admins), and pick the view with a top-bar switch (`/overview?view=`). At least one admin is always kept, under a row lock.

The user chose that admins can promote other admins and that the first admin comes from `.env`. Because email confirmation is off, `ADMIN_EMAILS` grants admin only to accounts with a Google identity; a password account with the same address is ignored. `backend/supabase/admin-grant.sql` covers password-only setups. Database messages written in our migrations (such as "Keep at least one admin") now reach the user as 409 responses instead of a generic error. The demo has an Admin tab with sample accounts saved in the demo state.

## 2026-11-08: Ask PhysioTrace assistant and favicon

Patients and therapists get an "Ask PhysioTrace" section that chats through `POST /ai/chat`. The user asked for the assistant; of the two options offered (general questions only, or aware of the patient's plan), the more private one was used: only what the user types in the conversation is sent to the LLM provider, never their plan, reps, feedback, or video. A server-side system prompt keeps answers general and short, forbids diagnosis or new prescriptions, defers to the therapist, and tells the user to stop and contact their therapist or a doctor on pain or warning signs. The browser keeps the conversation in memory only and sends the last 10 turns (validated as user or assistant roles, so a client cannot inject a system message). The daily limit of 20 requests still applies. The demo explains that the assistant needs an account. The unused starter `features/ai/chat.tsx` was removed.

The site now has a favicon (`app/favicon.ico` at 16, 32, and 48 px, `app/icon.svg`, and a 180 px `app/apple-icon.png`) drawn from the sidebar's pulse mark on the brand green, generated without image libraries.

## 2026-11-08: Google names for existing accounts

Accounts that signed up with Google before the admin migration kept the default name "Patient", because the old profile trigger only read `display_name`, which Google does not send. Migration `20261108050000_google_names.sql` fills in the Google name (`full_name` or `name`) for profiles still named "Patient", and a trigger on `auth.users` does the same on later sign-ins, since Supabase rewrites the metadata on each OAuth sign-in. A name the person chose is never overwritten, and the metadata still cannot change a role.

## 2026-11-08: deeper squat target (rules-1.2.0)

The user asked for the squat target band on the movement gauge to sit lower. The band's top edge is the classifier's squat depth limit, so both move together: the knee angle at the bottom must now be 50 to 115 degrees (was 50 to 130). A 120 degree squat that counted under rules-1.1.0 is now incorrect with `range_of_motion`. Browser and backend share the constant, the version is `rules-1.2.0`, and the squat step text points patients at the band while still telling them never to go past what is comfortable. Still a prototype default that needs therapist validation; a per-prescription depth would be the next step if therapists need different targets.

## 2026-12-12: TrustPose trust flags replace the verdict (Phase 7)

The TrustPose study found the rule verdict unreliable (random forest on MediaPipe angles reached 61.5% balanced accuracy, DTW was at chance), while a rep joint's trusted-frame share from the detector predicted large ROM errors well (AUROC 0.776). So the app now shows range of motion and a Trusted/Unclear flag per rep instead of correct/incorrect. The detector runs in the browser (`trust.ts`, a copy of the research code) and only keypoints, ROM and trust flags reach the API. Therapist charts use Trusted reps only. The review queue and the clip upload are hidden behind code paths that still exist; clip upload is off by default (`CLIP_UPLOAD`). The classifier still runs so older data and tests keep working.

## 2026-12-13: TrustPose as its own minimal app

The fork now ships as TrustPose: sign-in, three patient screens and two clinician screens. Everything the research showed to be unreliable (the correct/incorrect verdict) or that this project does not need (admin, review queue, clip upload, custom exercises, demo, assistant) was removed, including their tables, in one cleanup migration. Roles are chosen at sign-up with no approval; to limit misuse, a clinician can only link existing patient accounts by email, and the patient sees and can remove each link. A consent checkbox is required at sign-up and its time is stored. The PhysioTrace MIT licence is kept and credited in the README.

## 2026-12-13: Shorter still lead-in before each rep

The app now keeps at most 0.5 s of standing still before a rep (was 3 s, which only served the removed video replay). Long still lead-ins raised a rep's trusted-frame share and could hide Unclear reps. The shorter lead-in also brings app reps closer to the REHAB24-6 rep segmentation the detector was trained and tested on in `research/`, where a rep starts when the movement starts.

## 2026-12-13: Next.js 16.4.4 to 16.4.6

`npm audit` reported seven Next.js advisories for versions up to 16.4.4. Upgraded to 16.4.6, the newest patch release on the same 16.4 line; `npm audit` now reports no vulnerabilities.

## 2026-12-13: The 8° squat counted as Trusted (investigation; both rules applied, see the next entry)

**What happened.** During the end-to-end check, the test video included REHAB24-6 recording PM_029 (camera 17) cropped so the feet touch the bottom edge. One rep was saved as 8°, Trusted. A rerun with a temporary account stored the keypoints, and the rep was matched to the ground truth by its knee-angle curve. It is REHAB24-6 rep 7 of PM_029, labelled incorrect: the subject bends mainly the right knee and keeps the left leg almost straight. The right knee bottoms out at about 133°.

| | Left knee range | Right knee range |
|---|---|---|
| Ground truth (motion capture, 2D) | 8.3° | 35.9° |
| App, rerun | 9.2° | 35.3° |

Three reruns reported 35° (right knee); the first run reported 8° (left knee). Both values match the ground truth for their knee. So the detector did not miss a bad measurement, and nothing changes in the detector or its thresholds.

**Cause: two app rules choose the knee differently.**
- The rep counter follows the more visible knee frame by frame. A rep starts when that angle drops from resting (155° or more) below 145° and ends after 2 resting frames; it needs at least 6 frames (0.6 s at 10 FPS). There is no depth or minimum-ROM check, so a dip of about 10° to 15° counts. (The 50° to 115° depth band in `RULES` belonged to the removed verdict and is unused.)
- The reported ROM comes from the knee with the higher trusted-frame share (`repTrust`, `combine: "visible"`). In the first run that was the almost straight left knee.

**Ground-truth ROM of every REHAB24-6 rep** (`scripts/rep_rom_floor.py`, camera 17, reps with correct motion capture):

| Exercise | Reps | Larger side, min | Larger side, 5th pct | Smaller side, min | Mean of sides, min |
|---|---|---|---|---|---|
| Squat, correct | 130 | 28° | 31° | 1° | 17° |
| Squat, incorrect | 61 | 16° | 47° | 7° | 12° |
| Arm abduction, correct | 90 | 88° | 94° | 1° | 45° |
| Arm abduction, incorrect | 88 | 63° | 86° | 0° | 33° |

In 2D one knee of a correct squat can show almost no range (hidden or foreshortened), while the larger side always moves at least 28°. So a minimum ROM that keeps every correct squat cannot block rep 7 (its larger side is 36°); its "8°" came from reporting the straight leg, not from a tiny movement.

**Proposal** (approved and applied with changes; see the next entry):
1. Count a rep only if it reaches a per-exercise minimum ROM, measured on the side that moved most: squat 25° (below the 28° of every correct REHAB24-6 squat), shoulder abduction 40° on the mean of both shoulders as the app measures it (below the 45° of every correct one; REHAB24-6 raises one arm, so for two arms this floor is cautious). This blocks small dips and wobble, not shallow real attempts.
2. Report a squat rep's ROM and trust from the knee with the larger range, so a one-sided squat is not shown as 8°. This changes which joint's existing values are reported, not the detector or its threshold.

## 2026-12-13: Headline ROM from the side that moved most; minimum ROM to count a rep (applied)

Both app rules from the investigation above are applied. The detector and its thresholds are unchanged.

**1. Headline ROM and trust** (revised the same day, see the next entry). A rep's ROM and its Trusted/Unclear flag now come from the knee (squat) or shoulder (shoulder abduction) whose range was larger (`repTrust` in `frontend/src/features/physio/trust.ts`). The summary and the clinician's session detail also show both sides in one line, for example "L 9° · R 35°", each with its own trust flag (icon and screen-reader label). The API now returns each rep's stored `joint_trust` for this.

Trade-off: a limb that is lost or poorly lit can show a large false range. It then becomes the headline and the rep is Unclear, so it stays out of the progress chart. In the end-to-end check with the dim-light REHAB24-6 clip, 5 of 6 reps were Unclear under this rule (1 of 7 under the old rule, which picked the side with the higher trusted-frame share). This errs on the side of hiding doubtful reps rather than showing fake progress.

**2. Minimum ROM to count a rep.** A movement counts as a rep only if it reaches the minimum range; otherwise it is neither counted nor saved, and the patient sees "Last movement reached N°, below the M° needed to count as a rep." Defaults: squat 25° on the knee that moved most; shoulder abduction 40° on the mean of both shoulders (`frontend/src/features/physio/rep-rules.ts`). The clinician sets it per prescription in the assign/edit form ("Minimum range (°)", prefilled with the default; an empty box means the default). Stored as `exercise_prescriptions.min_rom` (migration `20261213040000_min_rom.sql`).

Why the clinician can change it: the defaults come from REHAB24-6, whose subjects are healthy. Real patients early in recovery may have a much smaller range, and the default must not stop their real reps from counting, so the clinician must be able to lower it.

## 2026-12-13: Headline side is the Trusted side that moved most (applied)

Rule 1 above is revised. The headline side is the side that moved most **among the Trusted sides**. If no side is Trusted, the rep is Unclear and the headline uses the side that moved most, flagged. One function (`headlineSide` in `frontend/src/features/physio/trust.ts`) makes the choice, and the minimum-range check uses it too (`countingRom` in `rep-rules.ts`), so an untrusted lost limb cannot make a rep count while a Trusted side exists:
- squat: the headline knee's range;
- shoulder abduction: the mean of the Trusted shoulders (both when both are Trusted, the one Trusted shoulder otherwise, both when neither is).

The both-sides line ("L 9° · R 35°") is unchanged. The detector and its thresholds are unchanged.

Why: with "side that moved most", a lost or poorly lit limb's false range became the headline and made otherwise well-measured reps Unclear. The shared test rep (`ml/fixtures/trust_rep.json`, lost left leg) is Trusted again, from the right knee.

**Dim-light check.** One 150 s session with the test video (REHAB24-6 PM_029 and the lights-off PM_022 squat clip), default 25° minimum. The three rules were applied to the same 27 stored reps using each rep's saved per-side ROM and trust:

| Reps | Count | Unclear: higher trusted share (original) | Unclear: side moved most (previous) | Unclear: Trusted side moved most (new) |
|---|---|---|---|---|
| Dim light | 14 | 2 | 9 | 2 |
| Normal light | 13 | 0 | 0 | 0 |

The one-sided REHAB24-6 rep (PM_029 rep 7) is reported from the Trusted right knee, about 35°, not from the almost straight left knee.


## 2026-12-16: Clinician session notes and the progress report

**Notes.** Each session has one optional `clinician_note` (at most 500 characters) and `clinician_note_at` (migration `20261216010000_session_notes.sql`).
- Write: only a clinician assigned to the session's patient. An update policy uses `is_my_patient`, and `authenticated` gets an update grant on the note column only. Patients and other clinicians update nothing; the API answers 404.
- `clinician_note_at` is set by a trigger, so it cannot be backdated. An empty note clears both columns.
- Read: unchanged `session_read` (the patient and their assigned clinicians).
- The patient sees the latest note on Home and each session's note on its Summary, with "Feedback is advice from your clinician, not a diagnosis."
- Why one note per session: feedback is about a whole session, and a single column needs no new table, thread model or notification.

**Report.** "Report" on the patient detail page opens `/clinician/patients/[id]/report?start=&end=` (default last 30 days), printed to PDF with the browser.
- It lists the plan, sessions, reps, Trusted and Unclear counts, ROM per exercise (mean, min, max, both sides) and the session list with notes.
- ROM figures use Trusted reps only. Left and right use only sides that were themselves Trusted, so a lost limb does not enter the figures.
- A CSV (one row per rep: date, time, exercise, rom_deg, left_deg, right_deg, trusted, trusted_ratio) is built in the browser from the same rep summaries.
- No new libraries; no keypoints or video are requested. `report.ts` holds the logic and `report.test.ts` checks the totals and CSV columns.
- The report shows ROM as stored. Reps saved before the 2026-12-13 headline-side change keep the old headline side, so a side's maximum can exceed the headline maximum for those reps.

**Instruction.** The clinician's instruction text was already stored and shown on Home. It now also shows on the Session screen, labelled "From your clinician".

## 2026-12-17: Recorded videos with corrected angles and the 3D checker

**What.** A patient can choose "Use a recorded video instead" on the Session screen. The video is opened from their device and analysed in the browser; it is never uploaded. Only keypoints (10 FPS, at most 180 frames a rep), ROM and trust flags reach the API, as for live reps.

**How a recorded rep is measured.**
1. MediaPipe (full model, VIDEO mode) reads every frame at 30 FPS, with image landmarks, presence and 3D world landmarks.
2. Reps are cut with the live rule (`RepSegmenter`, fed at 10 FPS). For a squat it follows one knee for the whole video: the knee whose 2D rule angle moves most (5th to 95th percentile). The live rule follows the knee MediaPipe is surer of in each frame, which in a side view can be the far knee that hardly moves; that found 0 of 5 squats in a REHAB24-6 test clip.
3. ROM is the range of the corrected 3D angle: Kalman filter plus bone-length depth correction (process noise 0.5, measurement noise 0.01), the best setting from the TrustPose correction study (Phase 5 in the outer project). `rom_raw` keeps MediaPipe's uncorrected 3D range for the same rep.
4. Every frame is scored by the 3D checker: 200 gradient-boosted trees on 28 features, including presence, world-landmark features and 0.5 s windows. It was trained on 3D angle errors and is a frame-joint Trusted when its score is below 0.478. Joint and rep trust use the same 50% share as live reps.

**Why it overrides decision 8 for this path.** Decision 8 limits the deployable detector to a 10 FPS logistic regression without presence, because the live camera samples at 10 FPS. A recorded video can be read at 30 FPS with presence, and its ROM is a 3D angle, which the 2D detector was not trained for. On held-out subjects the 3D checker reached AUROC 0.791 for bad 3D frames against 0.537 for visibility alone (outer project, `research/results/rq2/rq2.md`). Live reps keep the logistic regression unchanged.

**Parity.** `correction.ts` and `checker3d.ts` are TypeScript copies of the research code. `checker3d.test.ts` checks features, scores and raw and corrected angles against Python on a real REHAB24-6 squat (`checker3d.fixture.json`, written by the outer project's `research/export_browser.py`, 60 frames of MediaPipe output, no video).

**Storage.** Migration `20261217010000_recorded_video.sql` adds `exercise_reps.rom_raw` and `exercise_reps.source` ('live' or 'video'). `record_care_rep` is unchanged; for video reps the API sets the two columns with the service key right after it. Patients see "raw n°, from a recorded video" on the Summary; clinicians see "(raw n°)" on the rep chip.

**Limits.** Reading is slow, about 5 frames a second on this laptop, so a 1-minute video takes about 3 minutes. The correction changes ROM by a few degrees per rep, both up and down; it was tested on healthy REHAB24-6 subjects only.

**Demo video (2026-12-17).** A clinician shows a demo by pasting a video link into the instructions. The patient's Home, Session and recorded-video screens show any http or https link there as "Watch the demo video (host)", opening in a new tab (`links.ts`, `instruction-text.tsx`). No upload, no new column, no storage: the user chose this over a private Supabase bucket to keep the demo simple.
