"""Test doubles for the dependencies of EnergyManager.

FakeEventLog  — fake: a working in-memory journal, simpler than the model's real one.
StubNavigator — stub: returns canned positions and distances instead of moving an agent.
Mocks and spies are made in the tests with unittest.mock.
"""
from uav_swarm.energy import Point


class FakeEventLog:
    def __init__(self) -> None:
        self.entries: list[tuple[str, dict]] = []

    def record(self, event: str, **data: object) -> None:
        self.entries.append((event, data))

    @property
    def events(self) -> list[str]:
        return [name for name, _ in self.entries]


class StubNavigator:
    """Replays a scripted route: each move() returns the next (position, distance) pair."""

    def __init__(self, start: Point, route: list[tuple[Point, float]] = ()) -> None:
        self.position = start
        self.route = list(route)
        self.destination: Point | None = None
        self.moves = 0

    def set_destination(self, point: Point | None) -> None:
        self.destination = point

    def move(self) -> float:
        self.moves += 1
        self.position, distance = self.route.pop(0)
        return distance
