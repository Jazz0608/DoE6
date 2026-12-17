from dataclasses import dataclass


@dataclass(slots=True)
class RuleSet:

    standard: str

    power_type: str

    efficiency_limit: float

    no_load_limit: float