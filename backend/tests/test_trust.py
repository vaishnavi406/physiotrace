"""TrustPose (Phase 7): ROM and trust flags from the browser, therapist progress data, clip flag."""
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app
from app.routers.physio import Care, get_care
from tests.test_physio import frames

JOINT = {"rom": 80.0, "trusted_share": 0.9, "trusted": True}
TRUST = {"rom": 80.0, "trusted": True, "trusted_share": 0.9,
         "joint_trust": {"left_knee": JOINT, "right_knee": JOINT}}
SQUAT = [175, 165, 130, 95, 120, 165, 175]


def patient_ctx(rpc_bodies: list) -> Care:
    ctx = Care({"id": str(uuid4())}, "Bearer test")

    async def call(method: str, path: str, body: object = None, **kwargs: object) -> object:
        if "care_profiles?" in path:
            return [{"role": "patient"}]
        if "exercise_sessions?" in path:
            return [{"ended_at": None, "started_at": datetime.now(timezone.utc).isoformat(),
                     "exercise_prescriptions": {"exercise": "squat", "confidence_threshold": 0.8}}]
        if "exercise_reps?" in path:
            return []
        if path.endswith("/rpc/record_care_rep"):
            rpc_bodies.append(body)
            return {"id": "new-rep", **(body["p_trust"] or {})}
        pytest.fail(f"Unexpected call {path}")
    ctx.call = call
    return ctx


def post_rep(ctx: Care, trust: object) -> object:
    app.dependency_overrides[get_care] = lambda: ctx
    try:
        body = {"client_rep_id": str(uuid4()), "frames": [f.model_dump() for f in frames(SQUAT)]}
        if trust is not None:
            body["trust"] = trust
        return TestClient(app).post(f"/physio/sessions/{uuid4()}/reps", json=body)
    finally:
        app.dependency_overrides.clear()


def test_trust_fields_are_stored_with_the_rep() -> None:
    bodies: list = []
    response = post_rep(patient_ctx(bodies), TRUST)
    assert response.status_code == 201
    assert bodies[0]["p_trust"] == TRUST
    # Keypoints and trust only: nothing else about the video is sent on.
    assert set(bodies[0]) == {"p_patient", "p_session", "p_client_id", "p_exercise", "p_evaluation",
                              "p_frames", "p_trust"}


def test_reps_without_trust_still_save() -> None:
    bodies: list = []
    assert post_rep(patient_ctx(bodies), None).status_code == 201
    assert bodies[0]["p_trust"] is None


@pytest.mark.parametrize("bad", [
    {**TRUST, "rom": 200},
    {**TRUST, "trusted_share": 1.5},
    {**TRUST, "joint_trust": {"left_ankle": JOINT}},
    {"rom": 80.0},
])
def test_trust_fields_are_validated(bad: dict) -> None:
    bodies: list = []
    assert post_rep(patient_ctx(bodies), bad).status_code == 422
    assert not bodies


def test_therapist_overview_returns_patient_reps_not_a_queue() -> None:
    calls: list = []
    ctx = Care({"id": str(uuid4())}, "Bearer test")

    async def call(method: str, path: str, *args: object, **kwargs: object) -> object:
        calls.append(path)
        if "care_profiles?" in path:
            return [{"role": "therapist"}]
        if "exercise_reps?" in path:
            return [{"id": "r1", "rom": 80.0, "trusted": True}]
        return []
    ctx.call = call
    app.dependency_overrides[get_care] = lambda: ctx
    try:
        data = TestClient(app).get("/physio/overview?day=2026-12-12").json()
    finally:
        app.dependency_overrides.clear()
    assert data["reps"] == [{"id": "r1", "rom": 80.0, "trusted": True}]
    assert "queue" not in data
    rep_query = next(p for p in calls if "exercise_reps?" in p)
    assert "exercise_day=gte.2026-09-13" in rep_query and "label=eq" not in rep_query
    assert "rom,trusted,trusted_share,joint_trust" in rep_query and "frames" not in rep_query


def test_clip_upload_is_off_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    assert type(settings).model_fields["clip_upload"].default is False
    monkeypatch.setattr(settings, "clip_upload", False)
    ctx = Care({"id": str(uuid4())}, "Bearer test")

    async def call(method: str, path: str, *args: object, **kwargs: object) -> object:
        if "care_profiles?" in path:
            return [{"role": "patient", "review_consent": True}]
        pytest.fail("No rep lookup or upload when clip upload is off.")
    ctx.call = call
    app.dependency_overrides[get_care] = lambda: ctx
    try:
        response = TestClient(app).put(f"/physio/reps/{uuid4()}/clip", content=b"x",
                                       headers={"Content-Type": "video/webm"})
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 403
