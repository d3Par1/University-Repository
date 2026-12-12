"""The web application under load: the mission map (UAVS-27) and the experiments API (UAVS-30).

Both parts are served from one address, so one HTTP Request Defaults element covers all pages:
  /map/                  mission map, Solara page (QA/PR7)
  /docs                  description of the API
  /experiments           list of experiments (QA/PR8)
  /experiments/1/runs    batch run of the swarm model (POST)

Run:  uvicorn webapp:app --port 8000 --no-access-log
EXPERIMENTS=<n> fills the storage with n experiments (volume testing), 100 by default.
A fixed token is registered for the load test, so that logins do not distort the results.
"""
import os
import sys
import time
from pathlib import Path

QA = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(QA / "PR7"), str(QA / "PR8")]       # uav_swarm with the page, then the API
os.environ.setdefault("SOLARA_APP", "uav_swarm.app")

import solara.server.fastapi  # noqa: E402

from api import main  # noqa: E402
from api.schemas import Experiment  # noqa: E402

LOAD_TOKEN = "load-test-token"
main.tokens[LOAD_TOKEN] = time.time() + 24 * 3600
for n in range(1, int(os.environ.get("EXPERIMENTS", "100")) + 1):
    main.experiments[n] = Experiment(
        id=n, name=f"Експеримент {n}", strategy="auction" if n % 2 else "greedy", n_drones=4,
        max_steps=300, seeds=[7], status="created", created_at=main.now(), updated_at=main.now())
main.next_id = len(main.experiments) + 1

app = main.app
app.mount("/map", app=solara.server.fastapi.app)
