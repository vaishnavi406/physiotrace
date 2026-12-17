"""TrustPose API: patient sessions, clinician patients and exercises, access rules.

A fake Supabase stands in for the database: it records each call and answers by
path, so the tests check what the API asks for and what it refuses.
"""
import asyncio
from datetime import datetime, timedelta, timezone
from math import cos, radians, sin
from uuid import uuid4

import httpx
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.main import app
from app.physio import Point, PoseFrame
from app.routers.physio import Care, get_care

JOINT = {"rom": 80.0, "trusted_share": 0.9, "trusted": True}
TRUST = {"rom": 80.0, "trusted": True, "trusted_share": 0.9,
         "joint_trust": {"left_knee": JOINT, "right_knee": JOINT}}
NOW = datetime.now(timezone.utc).isoformat()


def frames(angles: list[float], visibility: float = 0.97) -> list[PoseFrame]:
    result = []
    for i, bend in enumerate(angles):
        points = [Point(x=0.5, y=0.5, visibility=visibility) for _ in range(33)]
        for hip, knee, ankle in ((23, 25, 27), (24, 26, 28)):
            points[knee] = Point(x=0.5, y=0.6, visibility=visibility)
            points[hip] = Point(x=0.5 + 0.2 * sin(radians(bend)), y=0.6 + 0.2 * cos(radians(bend)), visibility=visibility)
            points[ankle] = Point(x=0.5, y=0.8, visibility=visibility)
        result.append(PoseFrame(t=i * 300, points=points))
    return result


SQUAT = [f.model_dump() for f in frames([175, 165, 130, 95, 120, 165, 175])]


class FakeDb:
    """Answers Supabase calls by the first matching path fragment and records them."""

    def __init__(self, role: str, answers: dict[str, object] | None = None) -> None:
        self.user_id = str(uuid4())
        self.role = role
        self.answers = answers or {}
        self.calls: list[tuple[str, str, object, bool]] = []

    async def call(self, method: str, path: str, body: object = None, *, service: bool = False) -> object:
        self.calls.append((method, path, body, service))
        if path.startswith("/rest/v1/care_profiles?"):
            return [{"id": self.user_id, "display_name": "Sam", "email": "sam@example.com", "role": self.role}]
        for fragment, answer in self.answers.items():
            if fragment in path:
                if isinstance(answer, Exception):
                    raise answer
                return answer(body) if callable(answer) else answer
        return []

    def client(self) -> TestClient:
        ctx = Care({"id": self.user_id}, "Bearer test")
        ctx.call = self.call
        app.dependency_overrides[get_care] = lambda: ctx
        return TestClient(app)

    def paths(self, fragment: str = "") -> list[str]:
        return [path for _, path, _, _ in self.calls if fragment in path]


@pytest.fixture(autouse=True)
def clear_overrides():
    yield
    app.dependency_overrides.clear()


def session_row(ended: str | None = None) -> list[dict]:
    return [{"id": "s1", "ended_at": ended, "started_at": NOW, "exercise": "squat"}]


# ---------- auth and roles ----------

def test_routes_need_a_bearer_token() -> None:
    client = TestClient(app)
    assert client.get("/physio/today").status_code == 401
    assert client.get("/physio/patients", headers={"Authorization": "Basic token"}).status_code == 401


def test_removed_routes_are_gone() -> None:
    client = FakeDb("patient").client()
    for method, path in (("GET", "/physio/overview"), ("GET", "/physio/model"), ("GET", "/me"),
                         ("POST", "/ai/chat"), ("GET", "/admin/accounts"), ("GET", "/exercises"),
                         ("PUT", f"/physio/reps/{uuid4()}/clip"), ("POST", f"/physio/reps/{uuid4()}/review")):
        assert client.request(method, path).status_code in (404, 405), path


def test_patients_cannot_use_clinician_routes_and_back() -> None:
    patient = FakeDb("patient").client()
    assert patient.get("/physio/patients").status_code == 403
    assert patient.post("/physio/patients", json={"email": "a@b.co"}).status_code == 403
    clinician = FakeDb("clinician").client()
    assert clinician.get("/physio/today").status_code == 403
    assert clinician.post(f"/physio/sessions/{uuid4()}/reps",
                          json={"client_rep_id": str(uuid4()), "frames": SQUAT, "trust": TRUST}).status_code == 403


def test_secret_key_stays_out_of_authorization(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = []
    async def request(self: httpx.AsyncClient, method: str, url: str, **kwargs: object) -> httpx.Response:
        captured.append(kwargs["headers"])
        return httpx.Response(200, json={"ok": True})
    monkeypatch.setattr(httpx.AsyncClient, "request", request)
    asyncio.run(Care({"id": str(uuid4())}, "Bearer user-token").call("POST", "/rest/v1/rpc/record_care_rep", {}, service=True))
    assert "apikey" in captured[0] and "Authorization" not in captured[0]


def test_database_messages_reach_the_user(monkeypatch: pytest.MonkeyPatch) -> None:
    async def request(self: httpx.AsyncClient, method: str, url: str, **kwargs: object) -> httpx.Response:
        return httpx.Response(400, json={"code": "P0001", "message": "No patient account uses that email."})
    monkeypatch.setattr(httpx.AsyncClient, "request", request)
    with pytest.raises(HTTPException) as error:
        asyncio.run(Care({"id": "x"}, "Bearer t").call("POST", "/rest/v1/rpc/add_patient_by_email", {}))
    assert error.value.status_code == 409 and error.value.detail == "No patient account uses that email."


# ---------- patient ----------

def test_today_returns_plans_reps_and_clinicians() -> None:
    db = FakeDb("patient", {
        "exercise_prescriptions?": [{"id": "p1", "exercise": "squat"}],
        "exercise_reps?": [{"id": "r1", "rom": 80.0, "trusted": True}],
        "care_assignments?": [{"clinician": {"id": "c1", "display_name": "Dr Lee"}}],
    })
    data = db.client().get("/physio/today?day=2026-12-12").json()
    assert data["clinicians"] == [{"id": "c1", "display_name": "Dr Lee"}]
    assert data["reps"][0]["rom"] == 80.0 and data["prescriptions"][0]["id"] == "p1"
    assert "starts_on=lte.2026-12-12" in db.paths("exercise_prescriptions?")[0]
    assert "frames" not in db.paths("exercise_reps?")[0]


def test_patient_removes_a_clinician() -> None:
    db = FakeDb("patient")
    clinician = str(uuid4())
    assert db.client().delete(f"/physio/clinicians/{clinician}").status_code == 204
    assert db.calls[-1][1:3] == ("/rest/v1/rpc/remove_my_clinician", {"p_clinician": clinician})


def test_session_needs_a_real_timezone() -> None:
    db = FakeDb("patient", {"/rest/v1/exercise_sessions": [{"id": "s1"}]})
    client = db.client()
    assert client.post("/physio/sessions", json={"prescription_id": str(uuid4()), "timezone": "Mars/Base"}).status_code == 422
    response = client.post("/physio/sessions", json={"prescription_id": str(uuid4()), "timezone": "Asia/Kolkata"})
    assert response.status_code == 201 and response.json() == {"id": "s1"}
    assert set(db.calls[-1][2]) == {"patient_id", "prescription_id", "timezone"}


def test_rep_stores_keypoints_and_trust_only() -> None:
    db = FakeDb("patient", {
        "exercise_sessions?": session_row(),
        "exercise_reps?": [],
        "rpc/record_care_rep": lambda body: {"id": "new", "frames": body["p_frames"], **body["p_trust"]},
    })
    response = db.client().post(f"/physio/sessions/{uuid4()}/reps",
                                json={"client_rep_id": str(uuid4()), "frames": SQUAT, "trust": TRUST})
    assert response.status_code == 201
    body = db.calls[-1][2]
    assert db.calls[-1][3] is True  # written with the service key, after the checks above
    assert set(body) == {"p_patient", "p_session", "p_client_id", "p_exercise", "p_frames", "p_trust"}
    assert body["p_trust"] == TRUST and body["p_exercise"] == "squat"
    assert "frames" not in response.json() and "joint_trust" not in response.json()


def test_recorded_video_rep_stores_raw_range_and_source() -> None:
    db = FakeDb("patient", {
        "exercise_sessions?": session_row(),
        "exercise_reps?": [],
        "rpc/record_care_rep": lambda body: {"id": "new", "frames": body["p_frames"], **body["p_trust"]},
    })
    trust = {**TRUST, "rom_raw": 95.0, "source": "video"}
    response = db.client().post(f"/physio/sessions/{uuid4()}/reps",
                                json={"client_rep_id": str(uuid4()), "frames": SQUAT, "trust": trust})
    assert response.status_code == 201
    rpc = next(call for call in db.calls if call[1].endswith("rpc/record_care_rep"))
    assert rpc[2]["p_trust"] == TRUST  # record_care_rep gets exactly what it got before
    method, path, body, service = db.calls[-1]
    assert (method, path, body, service) == ("PATCH", "/rest/v1/exercise_reps?id=eq.new",
                                             {"rom_raw": 95.0, "source": "video"}, True)
    assert response.json()["source"] == "video" and response.json()["rom_raw"] == 95.0


def test_live_rep_does_not_write_twice() -> None:
    db = FakeDb("patient", {
        "exercise_sessions?": session_row(),
        "exercise_reps?": [],
        "rpc/record_care_rep": lambda body: {"id": "new", **body["p_trust"]},
    })
    db.client().post(f"/physio/sessions/{uuid4()}/reps", json={"client_rep_id": str(uuid4()), "frames": SQUAT, "trust": TRUST})
    assert not [call for call in db.calls if call[0] == "PATCH"]


@pytest.mark.parametrize("bad", [{**TRUST, "rom_raw": 200}, {**TRUST, "source": "upload"}])
def test_bad_recorded_fields_are_refused(bad: dict) -> None:
    db = FakeDb("patient", {"exercise_sessions?": session_row(), "exercise_reps?": []})
    response = db.client().post(f"/physio/sessions/{uuid4()}/reps",
                                json={"client_rep_id": str(uuid4()), "frames": SQUAT, "trust": bad})
    assert response.status_code == 422


@pytest.mark.parametrize("bad", [
    None,
    {**TRUST, "rom": 200},
    {**TRUST, "trusted_share": 1.5},
    {**TRUST, "joint_trust": {"left_ankle": JOINT}},
    {"rom": 80.0},
])
def test_rep_trust_is_required_and_validated(bad: object) -> None:
    db = FakeDb("patient", {"exercise_sessions?": session_row()})
    body = {"client_rep_id": str(uuid4()), "frames": SQUAT}
    if bad is not None:
        body["trust"] = bad
    assert db.client().post(f"/physio/sessions/{uuid4()}/reps", json=body).status_code == 422
    assert not db.paths("record_care_rep")


def test_retry_returns_the_saved_rep_even_after_the_session_ended() -> None:
    db = FakeDb("patient", {"exercise_sessions?": session_row(ended=NOW),
                            "exercise_reps?": [{"id": "saved-rep"}]})
    response = db.client().post(f"/physio/sessions/{uuid4()}/reps",
                                json={"client_rep_id": str(uuid4()), "frames": SQUAT, "trust": TRUST})
    assert response.status_code == 200 and response.json()["id"] == "saved-rep"
    assert not db.paths("record_care_rep")


def test_no_reps_after_the_session_ends_or_after_two_hours() -> None:
    old = (datetime.now(timezone.utc) - timedelta(hours=3)).isoformat()
    for row in (session_row(ended=NOW), [{**session_row()[0], "started_at": old}]):
        db = FakeDb("patient", {"exercise_sessions?": row})
        response = db.client().post(f"/physio/sessions/{uuid4()}/reps",
                                    json={"client_rep_id": str(uuid4()), "frames": SQUAT, "trust": TRUST})
        assert response.status_code == 409


def test_session_summary_lists_reps_without_keypoints() -> None:
    db = FakeDb("patient", {"exercise_sessions?": [{"id": "s1", "exercise": "squat", "prescription_id": None}],
                            "exercise_reps?": [{"id": "r1", "rom": 81.0, "trusted": False}]})
    data = db.client().get(f"/physio/sessions/{uuid4()}").json()
    assert data["reps"][0]["trusted"] is False
    assert data["session"]["exercise"] == "squat"  # kept when the prescription is deleted
    assert "joint_trust" in db.paths("exercise_reps?")[0]  # both sides for the "L · R" line
    assert "min_rom" in db.paths("exercise_sessions?")[0]  # the session applies the minimum range
    assert "frames" not in db.paths("exercise_reps?")[0]
    assert FakeDb("patient").client().get(f"/physio/sessions/{uuid4()}").status_code == 404


# ---------- clinician ----------

def test_clinician_lists_only_their_patients() -> None:
    db = FakeDb("clinician", {"care_assignments?": [
        {"patient": {"id": "b", "display_name": "zoe", "email": "z@x.co", "role": "patient"}},
        {"patient": {"id": "a", "display_name": "Alex", "email": "a@x.co", "role": "patient"}}]})
    data = db.client().get("/physio/patients").json()
    assert [p["display_name"] for p in data["patients"]] == ["Alex", "zoe"]
    assert f"clinician_id=eq.{db.user_id}" in db.paths("care_assignments?")[0]


def test_add_patient_by_email() -> None:
    db = FakeDb("clinician", {"rpc/add_patient_by_email": {
        "id": "p1", "display_name": "Alex", "email": "alex@x.co", "role": "patient", "consent_at": NOW}})
    client = db.client()
    assert client.post("/physio/patients", json={"email": "not-an-email"}).status_code == 422
    response = client.post("/physio/patients", json={"email": "alex@x.co"})
    assert response.status_code == 201
    assert response.json() == {"id": "p1", "display_name": "Alex", "email": "alex@x.co", "role": "patient"}
    assert db.calls[-1][2] == {"p_email": "alex@x.co"} and db.calls[-1][3] is False


def test_patient_detail_only_for_linked_patients() -> None:
    assert FakeDb("clinician").client().get(f"/physio/patients/{uuid4()}").status_code == 404
    db = FakeDb("clinician", {
        "care_assignments?": [{"patient": {"id": "p1", "display_name": "Alex", "email": "a@x.co", "role": "patient"}}],
        "exercise_prescriptions?": [{"id": "e1"}],
        "exercise_reps?": [{"id": "r1", "rom": 80.0, "trusted": True}],
    })
    data = db.client().get(f"/physio/patients/{uuid4()}").json()
    assert data["patient"]["display_name"] == "Alex" and data["reps"][0]["id"] == "r1"
    reps_query = db.paths("exercise_reps?")[0]
    assert "exercise_day=gte." in reps_query and "frames" not in reps_query


def test_prescribe_and_edit_exercises() -> None:
    db = FakeDb("clinician", {
        "/rest/v1/exercise_prescriptions?id=eq.": lambda body: [{"starts_on": "2026-12-01", "ends_on": "2026-12-31"}]
        if body is None else [{"id": "e1", **body}],
        "/rest/v1/exercise_prescriptions": lambda body: [{"id": "e1", **body}],
    })
    client = db.client()
    plan = {"patient_id": str(uuid4()), "exercise": "squat", "daily_target": 10,
            "starts_on": "2026-12-01", "ends_on": "2026-12-31"}
    created = client.post("/physio/prescriptions", json=plan)
    assert created.status_code == 201 and created.json()["clinician_id"] == db.user_id
    assert client.post("/physio/prescriptions", json={**plan, "exercise": "custom"}).status_code == 422
    assert client.post("/physio/prescriptions", json={**plan, "ends_on": "2026-11-01"}).status_code == 422
    edited = client.patch(f"/physio/prescriptions/{uuid4()}", json={"daily_target": 12})
    assert edited.status_code == 200 and db.calls[-1][2] == {"daily_target": 12}
    assert client.patch(f"/physio/prescriptions/{uuid4()}", json={"ends_on": "2026-11-01"}).status_code == 422
    assert client.patch(f"/physio/prescriptions/{uuid4()}", json={}).status_code == 422


def test_minimum_range_is_optional_per_prescription() -> None:
    db = FakeDb("clinician", {
        "/rest/v1/exercise_prescriptions?id=eq.": lambda body: [{"starts_on": "2026-12-01", "ends_on": "2026-12-31"}]
        if body is None else [{"id": "e1", **body}],
        "/rest/v1/exercise_prescriptions": lambda body: [{"id": "e1", **body}],
    })
    client = db.client()
    plan = {"patient_id": str(uuid4()), "exercise": "squat", "daily_target": 10,
            "starts_on": "2026-12-01", "ends_on": "2026-12-31"}
    assert client.post("/physio/prescriptions", json=plan).json()["min_rom"] is None  # exercise default
    assert client.post("/physio/prescriptions", json={**plan, "min_rom": 15}).json()["min_rom"] == 15
    assert client.post("/physio/prescriptions", json={**plan, "min_rom": 181}).status_code == 422
    assert client.post("/physio/prescriptions", json={**plan, "min_rom": -1}).status_code == 422
    client.patch(f"/physio/prescriptions/{uuid4()}", json={"min_rom": 12})
    assert db.calls[-1][2] == {"min_rom": 12}
    # An explicit null resets to the default; other fields still ignore null.
    client.patch(f"/physio/prescriptions/{uuid4()}", json={"min_rom": None, "daily_target": None})
    assert db.calls[-1][2] == {"min_rom": None}
    assert client.patch(f"/physio/prescriptions/{uuid4()}", json={"daily_target": None}).status_code == 422


def test_editing_someone_elses_exercise_is_not_found() -> None:
    db = FakeDb("clinician")
    assert db.client().patch(f"/physio/prescriptions/{uuid4()}", json={"daily_target": 5}).status_code == 404
    assert not [c for c in db.calls if c[0] == "PATCH"]


def test_points_reject_bad_numbers() -> None:
    with pytest.raises(ValidationError):
        Point(x=float("nan"), y=0)


# ---------- clinician notes and report ----------

def test_only_clinicians_save_notes_and_others_get_not_found() -> None:
    assert FakeDb("patient").client().put(f"/physio/sessions/{uuid4()}/note", json={"note": "Hi"}).status_code == 403
    # Row-level security updates nothing for a session that is not the clinician's patient's.
    assert FakeDb("clinician").client().put(f"/physio/sessions/{uuid4()}/note", json={"note": "Hi"}).status_code == 404
    db = FakeDb("clinician", {"exercise_sessions?": lambda body: [{"id": "s1", "clinician_note": body["clinician_note"]}]})
    client = db.client()
    assert client.put(f"/physio/sessions/{uuid4()}/note", json={"note": "  Keep your back straight. "}).json() \
        == {"id": "s1", "clinician_note": "Keep your back straight."}
    assert db.calls[-1][0] == "PATCH" and db.calls[-1][3] is False  # the user's token, so RLS applies
    assert client.put(f"/physio/sessions/{uuid4()}/note", json={"note": ""}).json()["clinician_note"] is None
    assert client.put(f"/physio/sessions/{uuid4()}/note", json={"note": "x" * 501}).status_code == 422


def test_patient_home_and_summary_carry_the_note_and_instruction() -> None:
    note = {"id": "s1", "exercise": "squat", "clinician_note": "Good depth", "clinician_note_at": NOW}
    db = FakeDb("patient", {"exercise_sessions?": [note]})
    assert db.client().get("/physio/today?day=2026-12-12").json()["latest_note"] == note
    assert "clinician_note=not.is.null" in db.paths("exercise_sessions?")[0]
    db = FakeDb("patient", {"exercise_sessions?": [{"id": "s1", "exercise": "squat"}]})
    db.client().get(f"/physio/sessions/{uuid4()}")
    assert "prescription:exercise_prescriptions(min_rom,instructions)" in db.paths("exercise_sessions?")[0]


def test_report_covers_the_range_for_own_patients_only() -> None:
    url = f"/physio/patients/{uuid4()}/report?start=2026-11-17&end=2026-12-16"
    assert FakeDb("clinician").client().get(url).status_code == 404
    assert FakeDb("patient").client().get(url).status_code == 403
    db = FakeDb("clinician", {
        "care_assignments?": [{"patient": {"id": "p1", "display_name": "Sam", "email": "s@x.co", "role": "patient"}}],
        "exercise_reps?": [{"id": "r1", "session_id": "s1", "rom": 50.0, "trusted": True}],
        "exercise_sessions?": [{"id": "s1", "clinician_note": "Good"}, {"id": "s9", "clinician_note": None}],
    })
    data = db.client().get(url).json()
    assert data["start"] == "2026-11-17" and data["end"] == "2026-12-16"
    assert [s["id"] for s in data["sessions"]] == ["s1"]  # only sessions with reps in the range
    reps_query = db.paths("exercise_reps?")[0]
    assert "exercise_day=gte.2026-11-17" in reps_query and "exercise_day=lte.2026-12-16" in reps_query
    assert "frames" not in reps_query
    bad = f"/physio/patients/{uuid4()}/report?start=2026-12-16&end=2026-11-17"
    assert db.client().get(bad).status_code == 422
