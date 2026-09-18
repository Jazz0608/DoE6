from dataclasses import dataclass


@dataclass(slots=True)
class ReportRow:

    pdo_voltage: int

    load_current: float

    input_power: float

    output_voltage: float

    output_current: float

    output_power: float

    efficiency: float

    efficiency_pass: bool

    no_load_pass: bool

    final_pass: bool