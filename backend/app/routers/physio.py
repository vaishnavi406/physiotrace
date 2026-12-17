"""TrustPose API. Patients run sessions and send keypoints with range of motion and
trust flags worked out in the browser; clinicians see their own patients' progress
and assign exercises. Row-level security in Supabase decides who sees what."""

from datetime import date, datetime, timedelta, timezone
from typing import Annotated, Literal
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, Header, HTTPException, Response
from pydantic import BaseModel, Field, model_validator
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.auth import get_current_user
from app.config import settings
from app.physio import PoseFrame

router = APIRouter(prefix="/physio", tags=["physio"])
# Rep summaries never include the keypoints.
REP_FIELDS = ("id,session_id,prescription_id,patient_id,exercise,exercise_day,created_at,rom,trusted,trusted_share,"
              "joint_trust,rom_raw,source")
PROFILE_FIELDS = "id,display_name,email,role"
# The eight joints the TrustPose detector scores (research/mapping.py).
JOINT_NAMES = Literal["left_elbow", "left_shoulder", "left_hip", "left_knee",
                      "right_elbow", "right_shoulder", "right_hip", "right_knee"]
Exercise = Literal["squat", "shoulder_abduction"]
# How many days of reps the clinician's progress chart shows.
PROGRESS_DAYS = 90
# The longest date range a report covers.
REPORT_DAYS = 366
NOTE_FIELDS = "id,exercise,started_at,clinician_note,clinician_note_at"


class Care:
    def __init__(self, user: dict, token: str) -> None:
        self.user = user
        self.token = token

    async def call(self, method: str, path: str, body: object = None, *, service: bool = False) -> object:
        key = settings.supabase_secret_key if service else settings.supabase_publishable_key
        if not key or not settings.supabase_url:
            raise HTTPException(503, "Configure Supabase in .env first.")
        headers = {"apikey": key, "Prefer": "return=representation"}
        if not service:
            headers["Authorization"] = self.token
        try:
            async with httpx.AsyncClient(timeout=20) as client:
                r = await client.request(method, f"{settings.supabase_url}{path}", json=body, headers=headers)
        except httpx.HTTPError as exc:
            raise HTTPException(503, "The database is unavailable. Please retry.") from exc
        if r.is_error:
            data = r.json() if "json" in r.headers.get("content-type", "") else {}
            code = data.get("code", "") if isinstance(data, dict) else ""
            # A column or function the code expects is missing: a migration was not applied.
            if code in ("42703", "42P01", "42883", "PGRST202", "PGRST204", "PGRST205"):
                raise HTTPException(503, "The database is missing a TrustPose migration. Apply the files in "
                                         "backend/supabase/migrations, then retry.")
            # P0001 messages are written in our own migrations for people to read.
            if code == "P0001" and data.get("message"):
                raise HTTPException(409, data["message"])
            if code == "42501" or r.status_code in (401, 403):
                raise HTTPException(403, "This action is not allowed.")
            if code == "23505":
                raise HTTPException(409, "This record already exists.")
            raise HTTPException(502, "The database could not complete the request.")
        return r.json() if r.content else None

    async def profile(self, role: str | None = None) -> dict:
        rows = await self.call("GET", f"/rest/v1/care_profiles?id=eq.{self.user['id']}&select={PROFILE_FIELDS}")
        if not rows:
            raise HTTPException(409, "Your profile is missing. Apply the TrustPose migrations, then sign up again.")
        if role and rows[0]["role"] != role:
            raise HTTPException(403, f"This action needs a {role} account.")
        return rows[0]


def get_care(user: dict = Depends(get_current_user), authorization: str = Header(default="")) -> Care:
    return Care(user, authorization)


Context = Annotated[Care, Depends(get_care)]


def first(rows: object) -> object:
    return rows[0] if isinstance(rows, list) else rows


# ---------- Input models ----------

class SessionInput(BaseModel):
    prescription_id: UUID
    timezone: str = Field(max_length=80)


class JointTrust(BaseModel):
    rom: float = Field(ge=0, le=180)
    trusted_share: float = Field(ge=0, le=1)
    trusted: bool


class RepTrust(BaseModel):
    """Range of motion and trust flag, worked out in the browser by the TrustPose detector.

    Reps from a recorded video (source "video") are measured with the corrected 3D angle
    and the 3D checker; rom_raw is MediaPipe's uncorrected range for the same rep.
    """
    rom: float = Field(ge=0, le=180)
    trusted: bool
    trusted_share: float = Field(ge=0, le=1)
    joint_trust: dict[JOINT_NAMES, JointTrust] = Field(default_factory=dict)
    rom_raw: float | None = Field(default=None, ge=0, le=180)
    source: Literal["live", "video"] = "live"


class RepInput(BaseModel):
    client_rep_id: UUID
    frames: list[PoseFrame] = Field(min_length=6, max_length=180)
    trust: RepTrust


class NoteInput(BaseModel):
    note: str = Field(max_length=500)  # empty clears the note


class PatientInput(BaseModel):
    email: str = Field(min_length=3, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def check_dates(starts_on: date, ends_on: date) -> None:
    if ends_on < starts_on or (ends_on - starts_on).days > 366:
        raise ValueError("Choose an end date on or after the start date, at most a year later.")


class PrescriptionInput(BaseModel):
    patient_id: UUID
    exercise: Exercise
    daily_target: int = Field(ge=1, le=200)
    instructions: str = Field(default="", max_length=2000)
    starts_on: date
    ends_on: date
    min_rom: int | None = Field(default=None, ge=0, le=180)  # degrees; None = exercise default

    @model_validator(mode="after")
    def dates(self) -> "PrescriptionInput":
        check_dates(self.starts_on, self.ends_on)
        return self


class PrescriptionEdit(BaseModel):
    daily_target: int | None = Field(default=None, ge=1, le=200)
    instructions: str | None = Field(default=None, max_length=2000)
    starts_on: date | None = None
    ends_on: date | None = None
    min_rom: int | None = Field(default=None, ge=0, le=180)  # an explicit null resets to the default


# ---------- Patient ----------

@router.get("/today")
async def today(ctx: Context, day: date | None = None) -> dict:
    """Home: today's exercises, today's reps, and the clinicians linked to this patient."""
    profile = await ctx.profile("patient")
    chosen = day or datetime.now(timezone.utc).date()
    uid = ctx.user["id"]
    plans = await ctx.call("GET", f"/rest/v1/exercise_prescriptions?patient_id=eq.{uid}"
                                  f"&starts_on=lte.{chosen}&ends_on=gte.{chosen}&select=*&order=created_at.asc")
    reps = await ctx.call("GET", f"/rest/v1/exercise_reps?patient_id=eq.{uid}&exercise_day=eq.{chosen}"
                                 f"&select={REP_FIELDS}&order=created_at.asc&limit=1000")
    links = await ctx.call("GET", f"/rest/v1/care_assignments?patient_id=eq.{uid}"
                                  "&select=clinician:care_profiles!care_assignments_clinician_id_fkey(id,display_name)")
    notes = await ctx.call("GET", f"/rest/v1/exercise_sessions?patient_id=eq.{uid}&clinician_note=not.is.null"
                                  f"&select={NOTE_FIELDS}&order=clinician_note_at.desc&limit=1")
    return {"profile": profile, "prescriptions": plans, "reps": reps,
            "clinicians": [link["clinician"] for link in links if link.get("clinician")],
            "latest_note": notes[0] if notes else None}


@router.delete("/clinicians/{clinician_id}", status_code=204)
async def remove_clinician(clinician_id: UUID, ctx: Context) -> Response:
    await ctx.profile("patient")
    await ctx.call("POST", "/rest/v1/rpc/remove_my_clinician", {"p_clinician": str(clinician_id)})
    return Response(status_code=204)


@router.post("/sessions", status_code=201)
async def start_session(data: SessionInput, ctx: Context) -> object:
    await ctx.profile("patient")
    try:
        ZoneInfo(data.timezone)
    except (ZoneInfoNotFoundError, ValueError):
        raise HTTPException(422, "Choose a valid IANA timezone.")
    return first(await ctx.call("POST", "/rest/v1/exercise_sessions", {
        "patient_id": ctx.user["id"], "prescription_id": str(data.prescription_id), "timezone": data.timezone,
    }))


@router.get("/sessions/{session_id}")
async def session_summary(session_id: UUID, ctx: Context) -> dict:
    """Summary: the session, its exercise and its reps (without keypoints)."""
    await ctx.profile()
    rows = await ctx.call("GET", f"/rest/v1/exercise_sessions?id=eq.{session_id}"
                                 "&select=*,prescription:exercise_prescriptions(min_rom,instructions)")
    if not rows:
        raise HTTPException(404, "Session not found.")
    reps = await ctx.call("GET", f"/rest/v1/exercise_reps?session_id=eq.{session_id}"
                                 f"&select={REP_FIELDS}&order=created_at.asc")
    return {"session": rows[0], "reps": reps}


@router.post("/sessions/{session_id}/finish")
async def finish_session(session_id: UUID, ctx: Context) -> object:
    await ctx.profile("patient")
    return await ctx.call("POST", "/rest/v1/rpc/finish_care_session", {"p_session": str(session_id)})


@router.post("/sessions/{session_id}/reps", status_code=201)
async def submit_rep(session_id: UUID, data: RepInput, ctx: Context, response: Response) -> object:
    await ctx.profile("patient")
    sessions = await ctx.call("GET", f"/rest/v1/exercise_sessions?id=eq.{session_id}&patient_id=eq.{ctx.user['id']}"
                                     "&select=*")
    if not sessions:
        raise HTTPException(404, "Session not found.")
    session = sessions[0]
    # Check the idempotency key before rejecting a finished session: retrying a saved rep is safe.
    existing = await ctx.call("GET", f"/rest/v1/exercise_reps?session_id=eq.{session_id}"
                                     f"&client_rep_id=eq.{data.client_rep_id}&select={REP_FIELDS}")
    if existing:
        response.status_code = 200
        return existing[0]
    if session["ended_at"]:
        raise HTTPException(409, "This session has ended.")
    started = datetime.fromisoformat(session["started_at"].replace("Z", "+00:00"))
    if datetime.now(timezone.utc) - started > timedelta(hours=2):
        raise HTTPException(409, "Start a new session after two hours.")
    saved = first(await ctx.call("POST", "/rest/v1/rpc/record_care_rep", {
        "p_patient": ctx.user["id"], "p_session": str(session_id), "p_client_id": str(data.client_rep_id),
        "p_exercise": session["exercise"],
        "p_frames": [f.model_dump() for f in data.frames],
        "p_trust": data.trust.model_dump(exclude={"rom_raw", "source"}),
    }, service=True))
    if data.trust.source == "video":
        # Stored after the rep, so record_care_rep keeps its signature (migration 20261217010000).
        extra = {"rom_raw": data.trust.rom_raw, "source": "video"}
        await ctx.call("PATCH", f"/rest/v1/exercise_reps?id=eq.{saved['id']}", extra, service=True)
        saved = {**saved, **extra}
    return {key: value for key, value in saved.items() if key not in ("frames", "joint_trust")}


# ---------- Clinician ----------

@router.get("/patients")
async def patients(ctx: Context) -> dict:
    profile = await ctx.profile("clinician")
    links = await ctx.call("GET", f"/rest/v1/care_assignments?clinician_id=eq.{ctx.user['id']}"
                                  f"&select=patient:care_profiles!care_assignments_patient_id_fkey({PROFILE_FIELDS})")
    found = sorted((link["patient"] for link in links if link.get("patient")),
                   key=lambda p: p["display_name"].lower())
    return {"profile": profile, "patients": found}


@router.post("/patients", status_code=201)
async def add_patient(data: PatientInput, ctx: Context) -> dict:
    await ctx.profile("clinician")
    patient = first(await ctx.call("POST", "/rest/v1/rpc/add_patient_by_email", {"p_email": data.email}))
    return {key: patient[key] for key in ("id", "display_name", "email", "role")}


async def my_patient(ctx: Care, patient_id: UUID) -> dict:
    await ctx.profile("clinician")
    rows = await ctx.call("GET", f"/rest/v1/care_assignments?clinician_id=eq.{ctx.user['id']}&patient_id=eq.{patient_id}"
                                 f"&select=patient:care_profiles!care_assignments_patient_id_fkey({PROFILE_FIELDS})")
    if not rows or not rows[0].get("patient"):
        raise HTTPException(404, "This patient is not linked to you.")
    return rows[0]["patient"]


async def care_record(ctx: Care, patient_id: UUID, start: date, end: date | None = None) -> dict:
    """Exercises, reps (no keypoints) and session notes for one patient between two days.
    Sessions are matched to reps by id; a day either side covers time zones."""
    reps_query = f"exercise_day=gte.{start}" + (f"&exercise_day=lte.{end}" if end else "")
    sessions_query = f"started_at=gte.{start - timedelta(days=1)}" + (
        f"&started_at=lt.{end + timedelta(days=2)}" if end else "")
    plans = await ctx.call("GET", f"/rest/v1/exercise_prescriptions?patient_id=eq.{patient_id}"
                                  "&select=*&order=created_at.asc")
    reps = await ctx.call("GET", f"/rest/v1/exercise_reps?patient_id=eq.{patient_id}&{reps_query}"
                                 f"&select={REP_FIELDS}&order=created_at.desc&limit=5000")
    sessions = await ctx.call("GET", f"/rest/v1/exercise_sessions?patient_id=eq.{patient_id}&{sessions_query}"
                                     f"&select={NOTE_FIELDS}&order=started_at.asc")
    used = {rep.get("session_id") for rep in reps}
    return {"prescriptions": plans, "reps": reps, "sessions": [s for s in sessions if s.get("id") in used]}


@router.get("/patients/{patient_id}")
async def patient_detail(patient_id: UUID, ctx: Context) -> dict:
    """Patient detail: profile, exercises, the last 90 days of reps and session notes. Own patients only."""
    patient = await my_patient(ctx, patient_id)
    since = datetime.now(timezone.utc).date() - timedelta(days=PROGRESS_DAYS)
    return {"patient": patient} | await care_record(ctx, patient_id, since)


@router.get("/patients/{patient_id}/report")
async def patient_report(patient_id: UUID, start: date, end: date, ctx: Context) -> dict:
    """Report data for a date range (patient-local days). No keypoints, no video."""
    if end < start or (end - start).days > REPORT_DAYS:
        raise HTTPException(422, "Choose an end date on or after the start date, at most a year later.")
    patient = await my_patient(ctx, patient_id)
    return {"patient": patient, "start": str(start), "end": str(end)} | await care_record(ctx, patient_id, start, end)


@router.put("/sessions/{session_id}/note")
async def save_note(session_id: UUID, data: NoteInput, ctx: Context) -> object:
    """The assigned clinician's feedback on one session. Row-level security allows
    only a clinician linked to the session's patient; anyone else updates nothing."""
    await ctx.profile("clinician")
    rows = await ctx.call("PATCH", f"/rest/v1/exercise_sessions?id=eq.{session_id}&select={NOTE_FIELDS}",
                          {"clinician_note": data.note.strip() or None})
    if not rows:
        raise HTTPException(404, "Session not found.")
    return rows[0]


@router.post("/prescriptions", status_code=201)
async def prescribe(data: PrescriptionInput, ctx: Context) -> object:
    await ctx.profile("clinician")
    body = data.model_dump(mode="json") | {"clinician_id": ctx.user["id"]}
    return first(await ctx.call("POST", "/rest/v1/exercise_prescriptions", body))


@router.patch("/prescriptions/{prescription_id}")
async def edit_prescription(prescription_id: UUID, data: PrescriptionEdit, ctx: Context) -> object:
    await ctx.profile("clinician")
    changes = {key: value for key, value in data.model_dump(mode="json", exclude_unset=True).items()
               if value is not None or key == "min_rom"}
    if not changes:
        raise HTTPException(422, "Change at least one field.")
    rows = await ctx.call("GET", f"/rest/v1/exercise_prescriptions?id=eq.{prescription_id}"
                                 f"&clinician_id=eq.{ctx.user['id']}&select=starts_on,ends_on")
    if not rows:
        raise HTTPException(404, "Exercise not found.")
    starts = date.fromisoformat(changes.get("starts_on", rows[0]["starts_on"]))
    ends = date.fromisoformat(changes.get("ends_on", rows[0]["ends_on"]))
    try:
        check_dates(starts, ends)
    except ValueError as error:
        raise HTTPException(422, str(error))
    return first(await ctx.call("PATCH", f"/rest/v1/exercise_prescriptions?id=eq.{prescription_id}", changes))
