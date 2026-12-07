"""Experiments API of the UAV swarm model — story UAVS-30 (series of runs with several seeds).

Run: uvicorn api.main:app --port 8000. Interactive description: http://127.0.0.1:8000/docs
Data is kept in memory; the token is a random bearer token valid for one hour.
"""
import secrets
import threading
import time
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, HTTPException, Query, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from api.schemas import (Credentials, Experiment, ExperimentIn, ExperimentPatch, RunResult,
                         RunSummary, Strategy, Token)
from uav_swarm.energy import State
from uav_swarm.model import SwarmModel

API_VERSION = "1.0"
TOKEN_TTL = 3600
USERS = {"researcher": "swarm-2026"}

app = FastAPI(title="UAV Swarm Experiments API", version=API_VERSION,
              description="Серії експериментів моделі рою БПЛА (історія UAVS-30)")
bearer = HTTPBearer(auto_error=False)
lock = threading.Lock()
tokens: dict[str, float] = {}
experiments: dict[int, Experiment] = {}
runs: dict[int, RunSummary] = {}
next_id = 1


@app.middleware("http")
async def version_header(request, call_next):
    response = await call_next(request)
    response.headers["X-API-Version"] = API_VERSION
    return response


def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> None:
    expires = tokens.get(credentials.credentials) if credentials else None
    if expires is None or expires < time.time():
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "missing or invalid token",
                            headers={"WWW-Authenticate": "Bearer"})


def find(experiment_id: int) -> Experiment:
    if experiment_id not in experiments:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"experiment {experiment_id} not found")
    return experiments[experiment_id]


def check_unique(name: str, own_id: int | None = None) -> None:
    if any(e.name == name and e.id != own_id for e in experiments.values()):
        raise HTTPException(status.HTTP_409_CONFLICT, f"experiment '{name}' already exists")


def now() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "version": API_VERSION}


@app.post("/auth/token", response_model=Token)
def login(body: Credentials) -> Token:
    if USERS.get(body.username) != body.password:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "wrong username or password")
    token = secrets.token_urlsafe(24)
    tokens[token] = time.time() + TOKEN_TTL
    return Token(access_token=token, expires_in=TOKEN_TTL)


@app.get("/experiments", response_model=list[Experiment], dependencies=[Depends(current_user)])
def list_experiments(strategy: Strategy | None = None,
                     limit: int = Query(default=50, ge=1, le=100)) -> list[Experiment]:
    found = [e for e in experiments.values() if strategy is None or e.strategy == strategy]
    return found[:limit]


@app.post("/experiments", response_model=Experiment, status_code=status.HTTP_201_CREATED,
          dependencies=[Depends(current_user)])
def create_experiment(body: ExperimentIn, response: Response) -> Experiment:
    global next_id
    with lock:
        check_unique(body.name)
        experiment = Experiment(**body.model_dump(), id=next_id, status="created",
                                created_at=now(), updated_at=now())
        experiments[next_id] = experiment
        next_id += 1
    response.headers["Location"] = f"/experiments/{experiment.id}"
    return experiment


@app.get("/experiments/{experiment_id}", response_model=Experiment,
         dependencies=[Depends(current_user)])
def get_experiment(experiment_id: int) -> Experiment:
    return find(experiment_id)


@app.put("/experiments/{experiment_id}", response_model=Experiment,
         dependencies=[Depends(current_user)])
def replace_experiment(experiment_id: int, body: ExperimentIn) -> Experiment:
    with lock:
        old = find(experiment_id)
        check_unique(body.name, experiment_id)
        experiments[experiment_id] = Experiment(**body.model_dump(), id=experiment_id,
                                                status="created", created_at=old.created_at,
                                                updated_at=now())
        runs.pop(experiment_id, None)            # old results no longer match the parameters
    return experiments[experiment_id]


@app.patch("/experiments/{experiment_id}", response_model=Experiment,
           dependencies=[Depends(current_user)])
def update_experiment(experiment_id: int, body: ExperimentPatch) -> Experiment:
    with lock:
        old = find(experiment_id)
        changes = body.model_dump(exclude_unset=True)
        if "name" in changes:
            check_unique(changes["name"], experiment_id)
        experiments[experiment_id] = old.model_copy(update={**changes, "status": "created",
                                                            "updated_at": now()})
        runs.pop(experiment_id, None)
    return experiments[experiment_id]


@app.delete("/experiments/{experiment_id}", status_code=status.HTTP_204_NO_CONTENT,
            dependencies=[Depends(current_user)])
def delete_experiment(experiment_id: int) -> Response:
    with lock:
        find(experiment_id)
        del experiments[experiment_id]
        runs.pop(experiment_id, None)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.post("/experiments/{experiment_id}/runs", response_model=RunSummary,
          status_code=status.HTTP_201_CREATED, dependencies=[Depends(current_user)])
def run_experiment(experiment_id: int) -> RunSummary:
    """Runs the swarm model once per seed (batch run) and stores the results."""
    experiment = find(experiment_id)
    results = [simulate(experiment, seed) for seed in experiment.seeds]
    summary = RunSummary(
        experiment_id=experiment_id, runs=results,
        avg_steps=round(sum(r.steps for r in results) / len(results), 1),
        avg_success_rate=round(sum(r.success_rate for r in results) / len(results), 1))
    with lock:
        runs[experiment_id] = summary
        experiments[experiment_id] = experiment.model_copy(update={"status": "finished"})
    return summary


@app.get("/experiments/{experiment_id}/runs", response_model=RunSummary,
         dependencies=[Depends(current_user)])
def get_runs(experiment_id: int) -> RunSummary:
    find(experiment_id)
    if experiment_id not in runs:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "the experiment has not been run yet")
    return runs[experiment_id]


def simulate(experiment: Experiment, seed: int) -> RunResult:
    model = SwarmModel(n_drones=experiment.n_drones, seed=seed)
    while model.running and model.step_count < experiment.max_steps:
        model.step()
    total = len(model.targets)
    depleted = sum(d.energy.battery.is_empty and d.energy.state is State.IDLE for d in model.drones)
    return RunResult(seed=seed, steps=model.step_count, targets_found=model.found,
                     targets_total=total, success_rate=round(100 * model.found / total, 1),
                     depleted_drones=depleted)
