"""Pose keypoints as the browser sends them. Video never reaches the API."""

from pydantic import BaseModel, ConfigDict, Field


class Point(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False, extra="forbid")
    x: float = Field(ge=-2, le=3)
    y: float = Field(ge=-2, le=3)
    z: float = Field(default=0, ge=-10, le=10)
    visibility: float = Field(default=0, ge=0, le=1)


class PoseFrame(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False, extra="forbid")
    t: float = Field(ge=0, le=20000)
    aspect_ratio: float = Field(default=1, ge=0.25, le=4)
    points: list[Point] = Field(min_length=33, max_length=33)
