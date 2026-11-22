"""Mesa model of a search mission that the browser map (UAVS-27) displays."""
from __future__ import annotations

import math

import mesa

from uav_swarm.energy import Battery, EnergyManager, State
from uav_swarm.environment import FlightArea
from uav_swarm.stand_ins import StraightLineNavigator, nearest_free_target

MISSION = {
    "width": 100, "height": 100, "base": (5, 5),
    "obstacles": [[(30, 30), (45, 30), (45, 45), (30, 45)],
                  [(60, 65), (75, 60), (80, 75), (65, 82)]],
    "no_fly_zones": [[(55, 15), (75, 15), (75, 30), (55, 30)]],
    "targets": [(20, 70), (50, 52), (88, 40), (90, 90), (15, 35), (70, 8)],
}
SENSOR_RANGE = 5.0


class EventLog:
    """Journal of the model; EnergyManager writes to it through EventLog.record()."""

    def __init__(self) -> None:
        self.entries: list[tuple[str, dict]] = []

    def record(self, event: str, **data: object) -> None:
        self.entries.append((event, data))


class Target(mesa.Agent):
    def __init__(self, model: SwarmModel, name: str, pos: tuple[float, float]) -> None:
        super().__init__(model)
        self.name, self.pos = name, pos
        self.found = False
        self.assigned_to: Drone | None = None


class Drone(mesa.Agent):
    def __init__(self, model: SwarmModel, number: int, start, level: float) -> None:
        super().__init__(model)
        self.number = number
        self.navigator = StraightLineNavigator(start)
        self.energy = EnergyManager(number, Battery(level), self.navigator, model.log, model.base)
        self.target: Target | None = None

    @property
    def position(self):
        return self.navigator.position

    def step(self) -> None:
        if self.energy.state is State.IDLE and not self.energy.battery.is_empty:
            self.target = nearest_free_target(self.position, self.model.targets)
            if self.target is not None:
                self.target.assigned_to = self
                self.energy.assign_target(self.target.pos)
        self.energy.step(self.model.step_count)
        for target in self.model.targets:
            if not target.found and math.dist(self.position, target.pos) <= SENSOR_RANGE:
                target.found = True
                self.model.log.record("target_found", agent=self.number,
                                      step=self.model.step_count, target=target.name)
        if self.target is not None and self.target.found and self.energy.state is State.FLYING:
            self.target = None
            self.energy.state = State.IDLE
        elif self.target is not None and self.energy.state is not State.FLYING:
            self.target.assigned_to = None      # returning or out of charge: release the target
            self.target = None


class SwarmModel(mesa.Model):
    def __init__(self, n_drones: int = 4, seed: int = 7, mission: dict | None = None) -> None:
        super().__init__(rng=seed)
        mission = mission or MISSION
        self.seed = seed
        self.area = FlightArea.from_config(mission)
        self.base = tuple(mission["base"])
        self.log = EventLog()
        self.step_count = 0
        self.targets = [Target(self, f"T{i}", tuple(p))
                        for i, p in enumerate(mission["targets"], 1)]
        self.drones = []
        for n in range(1, n_drones + 1):
            start = (self.base[0] + self.random.uniform(0, 4),
                     self.base[1] + self.random.uniform(0, 4))
            level = round(self.random.uniform(25, 100), 1)
            self.drones.append(Drone(self, n, start, level))

    @property
    def found(self) -> int:
        return sum(t.found for t in self.targets)

    def step(self) -> None:
        self.step_count += 1
        for drone in self.drones:
            drone.step()
        self.running = self.found < len(self.targets)
