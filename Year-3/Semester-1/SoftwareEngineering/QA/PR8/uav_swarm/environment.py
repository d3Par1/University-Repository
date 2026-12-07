"""Flight area of the swarm — story UAVS-16.

A continuous 2-D map of a given size with polygonal obstacles and no-fly zones loaded from the
scenario configuration, plus checks whether a point or a flight segment is blocked.
"""
from __future__ import annotations

from dataclasses import dataclass, field

Point = tuple[float, float]


@dataclass(frozen=True)
class Polygon:
    vertices: tuple[Point, ...]

    def contains(self, p: Point) -> bool:
        """Ray casting; points on the border count as inside."""
        x, y = p
        inside = False
        n = len(self.vertices)
        for i in range(n):
            (x1, y1), (x2, y2) = self.vertices[i], self.vertices[(i + 1) % n]
            if _on_segment(p, (x1, y1), (x2, y2)):
                return True
            if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
                inside = not inside
        return inside

    def crosses(self, a: Point, b: Point) -> bool:
        if self.contains(a) or self.contains(b):
            return True
        n = len(self.vertices)
        return any(_segments_intersect(a, b, self.vertices[i], self.vertices[(i + 1) % n])
                   for i in range(n))


@dataclass(frozen=True)
class FlightArea:
    width: float
    height: float
    obstacles: tuple[Polygon, ...] = field(default=())
    no_fly_zones: tuple[Polygon, ...] = field(default=())

    def __post_init__(self) -> None:
        if self.width <= 0 or self.height <= 0:
            raise ValueError("map size must be positive")

    @classmethod
    def from_config(cls, config: dict) -> FlightArea:
        polygons = lambda key: tuple(Polygon(tuple(map(tuple, v))) for v in config.get(key, ()))
        return cls(config["width"], config["height"], polygons("obstacles"), polygons("no_fly_zones"))

    def inside(self, p: Point) -> bool:
        return 0 <= p[0] <= self.width and 0 <= p[1] <= self.height

    def is_blocked(self, p: Point) -> bool:
        return not self.inside(p) or any(z.contains(p) for z in self.obstacles + self.no_fly_zones)

    def segment_blocked(self, a: Point, b: Point) -> bool:
        return (not self.inside(a) or not self.inside(b)
                or any(z.crosses(a, b) for z in self.obstacles + self.no_fly_zones))


def _cross(o: Point, a: Point, b: Point) -> float:
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _on_segment(p: Point, a: Point, b: Point) -> bool:
    return (abs(_cross(a, b, p)) < 1e-9 and min(a[0], b[0]) <= p[0] <= max(a[0], b[0])
            and min(a[1], b[1]) <= p[1] <= max(a[1], b[1]))


def _segments_intersect(a: Point, b: Point, c: Point, d: Point) -> bool:
    d1, d2, d3, d4 = _cross(c, d, a), _cross(c, d, b), _cross(a, b, c), _cross(a, b, d)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)) and 0 not in (d1, d2, d3, d4):
        return True
    return any(_on_segment(p, s, e) for p, s, e in ((a, c, d), (b, c, d), (c, a, b), (d, a, b)))
