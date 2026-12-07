"""Request and response bodies of the experiments API (JSON)."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Strategy = Literal["auction", "greedy"]


class Credentials(BaseModel):
    username: str = Field(min_length=1)
    password: str = Field(min_length=1)


class Token(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int


class ExperimentIn(BaseModel):
    """Body of POST and PUT: a complete description of an experiment series."""
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=3, max_length=100)
    strategy: Strategy
    n_drones: int = Field(ge=1, le=20)
    max_steps: int = Field(default=300, ge=1, le=2000)
    seeds: list[int] = Field(min_length=1, max_length=10)


class ExperimentPatch(BaseModel):
    """Body of PATCH: any subset of the fields."""
    model_config = ConfigDict(extra="forbid")
    name: str | None = Field(default=None, min_length=3, max_length=100)
    strategy: Strategy | None = None
    n_drones: int | None = Field(default=None, ge=1, le=20)
    max_steps: int | None = Field(default=None, ge=1, le=2000)
    seeds: list[int] | None = Field(default=None, min_length=1, max_length=10)


class Experiment(ExperimentIn):
    id: int
    status: Literal["created", "finished"]
    created_at: datetime
    updated_at: datetime


class RunResult(BaseModel):
    seed: int
    steps: int
    targets_found: int
    targets_total: int
    success_rate: float
    depleted_drones: int


class RunSummary(BaseModel):
    experiment_id: int
    runs: list[RunResult]
    avg_steps: float
    avg_success_rate: float
