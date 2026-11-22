"""Temporary stand-ins for the teammate's stories, so that the map has something to show.

Movement (UAVS-18), target detection (UAVS-20) and the auction (UAVS-22) are developed by
another team member and are not merged yet. These deliberately simple versions take their
place in the demo model only: straight flight without obstacle avoidance, detection by
distance and "nearest free target" instead of an auction.
"""
from __future__ import annotations

import math

from uav_swarm.energy import Point


class StraightLineNavigator:
    """Stand-in for UAVS-18: flies straight to the destination at most max_speed per step."""

    def __init__(self, position: Point, max_speed: float = 2.0) -> None:
        self.position = position
        self.max_speed = max_speed
        self.destination: Point | None = None

    def set_destination(self, point: Point | None) -> None:
        self.destination = point

    def move(self) -> float:
        if self.destination is None:
            return 0.0
        distance = math.dist(self.position, self.destination)
        if distance <= self.max_speed:
            self.position = self.destination
            return distance
        k = self.max_speed / distance
        x, y = self.position
        self.position = (x + (self.destination[0] - x) * k, y + (self.destination[1] - y) * k)
        return self.max_speed


def nearest_free_target(position: Point, targets: list) -> object | None:
    """Stand-in for the auction of UAVS-22."""
    free = [t for t in targets if not t.found and t.assigned_to is None]
    return min(free, key=lambda t: math.dist(position, t.pos), default=None)
