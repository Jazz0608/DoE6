from dataclasses import dataclass, field


@dataclass
class AllocationModel:
    name: str

    port_limits: dict[str, float] = field(default_factory=dict)