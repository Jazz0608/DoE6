from dataclasses import dataclass


@dataclass(slots=True)
class TestPoint:
    voltage: int
    current: float


@dataclass(slots=True)
class ProductProfile:
    name: str
    test_points: list[TestPoint]