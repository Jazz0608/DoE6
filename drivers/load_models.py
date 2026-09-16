from dataclasses import dataclass


@dataclass(slots=True)
class LoadMeasurement:
    voltage: float
    current: float
    power: float
