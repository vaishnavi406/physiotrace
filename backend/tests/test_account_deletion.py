"""Account deletion against the real database (migration 20261213030000).

Each test runs in one transaction that is rolled back, so nothing is kept.
Skipped when SUPABASE_DB_URL is not set (in the environment or the root .env).
"""

import json
import os
from pathlib import Path
from uuid import uuid4

import pytest

psycopg = pytest.importorskip("psycopg")


def db_url() -> str | None:
    if os.environ.get("SUPABASE_DB_URL"):
        return os.environ["SUPABASE_DB_URL"]
    env = Path(__file__).resolve().parents[2] / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.startswith("SUPABASE_DB_URL="):
                return line.split("=", 1)[1].strip() or None
    return None


URL = db_url()
pytestmark = pytest.mark.skipif(not URL, reason="SUPABASE_DB_URL not set")


@pytest.fixture
def db():
    conn = psycopg.connect(URL)
    try:
        yield conn
    finally:
        conn.rollback()
        conn.close()


def one(db, sql: str, *args):
    return db.execute(sql, args).fetchone()[0]


def account(db, role: str) -> str:
    """A user as sign-up creates it; the trigger adds the care profile."""
    uid = str(uuid4())
    meta = {"display_name": f"Test {role}", "role": role, "consent": "true"}
    db.execute("insert into auth.users (id, email, raw_user_meta_data) values (%s, %s, %s::jsonb)",
               (uid, f"{role}.{uid[:8]}@deletion.test", json.dumps(meta)))
    return uid


def care_setup(db) -> dict:
    """A linked clinician and patient, one prescription, one session with one rep."""
    patient, clinician = account(db, "patient"), account(db, "clinician")
    db.execute("insert into public.care_assignments (clinician_id, patient_id) values (%s, %s)", (clinician, patient))
    plan = one(db, "insert into public.exercise_prescriptions (clinician_id, patient_id, exercise, daily_target, "
                   "starts_on, ends_on) values (%s, %s, 'squat', 10, current_date, current_date + 7) returning id",
               clinician, patient)
    session = one(db, "insert into public.exercise_sessions (patient_id, prescription_id, timezone) "
                      "values (%s, %s, 'UTC') returning id", patient, plan)
    trust = {"rom": 48.0, "trusted": True, "trusted_share": 0.9, "joint_trust": {}}
    frames = [{"t": i * 100, "points": []} for i in range(6)]  # the table needs 6 to 180 frames
    db.execute("select public.record_care_rep(%s, %s, %s, 'squat', %s::jsonb, %s::jsonb)",
               (patient, session, str(uuid4()), json.dumps(frames), json.dumps(trust)))
    return {"patient": patient, "clinician": clinician, "plan": plan, "session": session}


def count(db, table: str, where: str, *args) -> int:
    return one(db, f"select count(*) from public.{table} where {where}", *args)


def test_session_takes_its_exercise_from_the_prescription(db) -> None:
    ids = care_setup(db)
    assert one(db, "select exercise from public.exercise_sessions where id = %s", ids["session"]) == "squat"


def test_deleting_a_clinician_keeps_the_patients_measurements(db) -> None:
    ids = care_setup(db)
    db.execute("delete from auth.users where id = %s", (ids["clinician"],))

    assert count(db, "care_profiles", "id = %s", ids["clinician"]) == 0
    assert count(db, "care_assignments", "clinician_id = %s", ids["clinician"]) == 0
    assert count(db, "exercise_prescriptions", "clinician_id = %s", ids["clinician"]) == 0
    # The patient keeps their profile, session and rep; only the plan pointer is cleared.
    assert count(db, "care_profiles", "id = %s", ids["patient"]) == 1
    session = db.execute("select prescription_id, exercise from public.exercise_sessions where id = %s",
                         (ids["session"],)).fetchone()
    assert session == (None, "squat")
    rep = db.execute("select prescription_id, rom, trusted from public.exercise_reps where patient_id = %s",
                     (ids["patient"],)).fetchall()
    assert rep == [(None, 48.0, True)]


def test_deleting_a_patient_removes_all_their_data(db) -> None:
    ids = care_setup(db)
    db.execute("delete from auth.users where id = %s", (ids["patient"],))

    assert count(db, "care_profiles", "id = %s", ids["patient"]) == 0
    assert count(db, "care_assignments", "patient_id = %s", ids["patient"]) == 0
    assert count(db, "exercise_prescriptions", "patient_id = %s", ids["patient"]) == 0
    assert count(db, "exercise_sessions", "patient_id = %s", ids["patient"]) == 0
    assert count(db, "exercise_reps", "patient_id = %s", ids["patient"]) == 0
    # The clinician's account is untouched.
    assert count(db, "care_profiles", "id = %s", ids["clinician"]) == 1
