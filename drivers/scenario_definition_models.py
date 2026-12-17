from dataclasses import dataclass, field


@dataclass(slots=True)
class ScenarioDefinition:

    scenario_name: str

    ports: list[str] = field(
        default_factory=list
    )

    enabled: bool = True

    custom: bool = False
