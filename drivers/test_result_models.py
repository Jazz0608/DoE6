from dataclasses import dataclass


@dataclass(slots=True)
class TestResult:
    pdo_voltage: int
    load_current: float

    kt002_voltage: float

    input_power: float

    output_voltage: float
    output_current: float
    output_power: float
