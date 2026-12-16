"""Session notes against the real database (migration 20261216010000).

Each test acts as a signed-in user (role authenticated plus JWT claims) inside one
transaction that is rolled back. Skipped when SUPABASE_DB_URL is not set.
"""

import json

import pytest

from tests.test_account_deletion import URL, account, care_setup, one

psycopg = pytest.importorskip("psycopg")
pytestmark = pytest.mark.skipif(not URL, reason="SUPABASE_DB_URL not set")


@pytest.fixture
def db():
    conn = psycopg.connect(URL)
    try:
        yield conn
    finally:
        conn.rollback()
        conn.close()


def act_as(db, uid: str | None) -> None:
    """Switch to a signed-in user so row-level security applies (None: back to the owner)."""
    if uid is None:
        db.execute("reset role")
        return
    db.execute("select set_config('request.jwt.claims', %s, true)", (json.dumps({"sub": uid, "role": "authenticated"}),))
    db.execute("set local role authenticated")


def write_note(db, session: str, text: str) -> int:
    return db.execute("update public.exercise_sessions set clinician_note = %s where id = %s", (text, session)).rowcount


def stored_note(db, session: str):
    act_as(db, None)
    return db.execute("select clinician_note, clinician_note_at from public.exercise_sessions where id = %s",
                      (session,)).fetchone()


def test_assigned_clinician_writes_a_note_with_a_server_time(db) -> None:
    ids = care_setup(db)
    act_as(db, ids["clinician"])
    assert write_note(db, ids["session"], "  Keep your back straight.  ") == 1
    note, at = stored_note(db, ids["session"])
    assert note == "Keep your back straight." and at is not None
    act_as(db, ids["clinician"])
    write_note(db, ids["session"], "")
    assert stored_note(db, ids["session"]) == (None, None)


def test_clinician_cannot_write_a_note_for_another_clinicians_patient(db) -> None:
    ids = care_setup(db)
    stranger = account(db, "clinician")
    act_as(db, stranger)
    assert write_note(db, ids["session"], "Not my patient") == 0
    assert stored_note(db, ids["session"])[0] is None


def test_patient_cannot_write_a_note(db) -> None:
    ids = care_setup(db)
    act_as(db, ids["patient"])
    assert write_note(db, ids["session"], "I did great") == 0
    assert stored_note(db, ids["session"])[0] is None


def test_note_column_only_and_at_most_500_characters(db) -> None:
    ids = care_setup(db)
    act_as(db, ids["clinician"])
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        db.execute("update public.exercise_sessions set ended_at = now() where id = %s", (ids["session"],))
    db.rollback()
    ids = care_setup(db)
    act_as(db, ids["clinician"])
    with pytest.raises(psycopg.errors.CheckViolation):
        write_note(db, ids["session"], "x" * 501)


def test_only_the_patient_and_assigned_clinician_read_the_note(db) -> None:
    ids = care_setup(db)
    other = care_setup(db)
    act_as(db, ids["clinician"])
    write_note(db, ids["session"], "Private advice")
    read = "select clinician_note from public.exercise_sessions where id = %s"
    act_as(db, ids["patient"])
    assert one(db, read, ids["session"]) == "Private advice"
    act_as(db, other["patient"])
    assert db.execute(read, (ids["session"],)).fetchone() is None
    act_as(db, other["clinician"])
    assert db.execute(read, (ids["session"],)).fetchone() is None
