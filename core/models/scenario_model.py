from dataclasses import dataclass


@dataclass
class ScenarioModel:
    name: str

    allocation_name: str

    enabled: bool = True