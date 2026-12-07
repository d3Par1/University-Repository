"""Energy management of a UAV agent — story UAVS-19.

Parameter values close the requirement defects BR-AG-01 and UAVS-44 found in ПР4:
consumption 0.5 % per unit of distance, return to base when the level is *below*
20 %, charging 10 % per step up to 100 %. The level is checked at the start of a step.

Movement itself belongs to story UAVS-18, so the manager talks to it only through
the `Navigator` protocol; the model's journal is reached through `EventLog`.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from typing import Protocol

Point = tuple[float, float]
TOLERANCE = 1e-6


class State(Enum):
    IDLE = "IDLE"
    FLYING = "FLYING"
    RETURNING = "RETURNING"
    CHARGING = "CHARGING"


@dataclass(frozen=True)
class EnergyConfig:
    consumption_per_unit: float = 0.5
    return_threshold: float = 20.0
    charge_rate: float = 10.0
    capacity: float = 100.0

    def __post_init__(self) -> None:
        if self.capacity <= 0:
            raise ValueError(f"capacity must be positive, got {self.capacity}")
        if self.consumption_per_unit < 0:
            raise ValueError(f"consumption_per_unit must be non-negative, got {self.consumption_per_unit}")
        if not 0 <= self.return_threshold <= self.capacity:
            raise ValueError(f"return_threshold must be within 0..{self.capacity}, got {self.return_threshold}")
        if self.charge_rate <= 0:
            raise ValueError(f"charge_rate must be positive, got {self.charge_rate}")


class Battery:
    def __init__(self, level: float = 100.0, capacity: float = 100.0) -> None:
        if not 0 <= level <= capacity:
            raise ValueError(f"level must be within 0..{capacity}, got {level}")
        self.capacity = capacity
        self.level = float(level)

    def consume(self, distance: float, per_unit: float) -> float:
        if distance < 0:
            raise ValueError(f"distance must be non-negative, got {distance}")
        self.level = max(0.0, self.level - distance * per_unit)
        return self.level

    def charge(self, amount: float) -> float:
        self.level = min(self.capacity, self.level + amount)
        return self.level

    @property
    def is_full(self) -> bool:
        return self.level >= self.capacity - TOLERANCE

    @property
    def is_empty(self) -> bool:
        return self.level <= TOLERANCE


class Navigator(Protocol):
    """Movement of the agent (story UAVS-18)."""

    @property
    def position(self) -> Point: ...

    def set_destination(self, point: Point | None) -> None: ...

    def move(self) -> float:
        """Moves one step towards the destination and returns the distance travelled."""


class EventLog(Protocol):
    def record(self, event: str, **data: object) -> None: ...


class EnergyManager:
    def __init__(self, agent_id: int, battery: Battery, navigator: Navigator, log: EventLog,
                 base: Point, config: EnergyConfig | None = None) -> None:
        self.agent_id = agent_id
        self.battery = battery
        self.navigator = navigator
        self.log = log
        self.base = base
        self.config = config or EnergyConfig()
        self.state = State.IDLE
        self.mission_target: Point | None = None

    def assign_target(self, target: Point) -> None:
        self.mission_target = target
        if self.state in (State.IDLE, State.FLYING):
            self.state = State.FLYING
            self.navigator.set_destination(target)

    def step(self, step_no: int) -> None:
        if self.state is State.FLYING and self.battery.level < self.config.return_threshold:
            self.state = State.RETURNING
            self.navigator.set_destination(self.base)
            self.log.record("low_battery", agent=self.agent_id, step=step_no, level=self.battery.level)

        if self.state is State.CHARGING:
            self._charge(step_no)
        elif self.state in (State.FLYING, State.RETURNING):
            self._fly(step_no)

    def _charge(self, step_no: int) -> None:
        self.battery.charge(self.config.charge_rate)
        if not self.battery.is_full:
            return
        self.log.record("charged", agent=self.agent_id, step=step_no)
        if self.mission_target is None:
            self.state = State.IDLE
        else:
            self.state = State.FLYING
            self.navigator.set_destination(self.mission_target)

    def _fly(self, step_no: int) -> None:
        self.battery.consume(self.navigator.move(), self.config.consumption_per_unit)
        if self.state is State.RETURNING and self._at(self.base):
            self.state = State.CHARGING
            self.log.record("arrived_at_base", agent=self.agent_id, step=step_no)
        elif self.state is State.FLYING and self._at(self.mission_target):
            self.state = State.IDLE
            self.mission_target = None
            self.log.record("target_reached", agent=self.agent_id, step=step_no)
        elif self.battery.is_empty:
            self.state = State.IDLE
            self.navigator.set_destination(None)
            self.log.record("battery_depleted", agent=self.agent_id, step=step_no)

    def _at(self, point: Point | None) -> bool:
        return point is not None and math.dist(self.navigator.position, point) <= TOLERANCE
