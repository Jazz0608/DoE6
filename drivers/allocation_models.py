from dataclasses import dataclass, field


@dataclass(slots=True)
class AllocationDefinition:

    scenario_name: str

    allocations: dict[str, int] = field(
        default_factory=dict
    )
