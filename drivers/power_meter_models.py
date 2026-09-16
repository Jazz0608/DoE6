from dataclasses import dataclass


@dataclass(slots=True)
class PowerMeasurement:
    voltage: float
    current: float
    power: float
    power_factor: float
    frequency: float