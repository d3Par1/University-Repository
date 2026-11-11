"""Test double for the part of the model that is not implemented yet.

Movement of an agent (story UAVS-18) is still missing, so the navigator stays a stub.
The event journal is no longer a double: the tests use the real PostgresEventLog.
"""
from uav_swarm.energy import Point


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
