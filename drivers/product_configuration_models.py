from dataclasses import dataclass, field


@dataclass(slots=True)
class PortDefinition:

    port_name: str

    protocol: str

    enabled: bool = True


@dataclass(slots=True)
class PortProfile:

    port_name: str

    power_levels: list[int] = field(
        default_factory=list
    )


@dataclass(slots=True)
class AllocationScenario:

    scenario_name: str

    allocations: dict[str, int] = field(
        default_factory=dict
    )


@dataclass(slots=True)
class ProductConfiguration:

    product_name: str

    ports: list[PortDefinition] = field(
        default_factory=list
    )

    port_profiles: list[PortProfile] = field(
        default_factory=list
    )

    scenarios: list[AllocationScenario] = field(
        default_factory=list
    )
