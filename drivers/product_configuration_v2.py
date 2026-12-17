from dataclasses import dataclass, field

from drivers.product_configuration_models import (
    ProductConfiguration,
    PortDefinition,
    PortProfile,
)
from drivers.scenario_definition_models import (
    ScenarioDefinition,
)
from drivers.allocation_models import (
    AllocationDefinition,
)


@dataclass(slots=True)
class ProductConfigurationV2:

    product_name: str

    ports: list[PortDefinition] = field(
        default_factory=list
    )

    port_profiles: list[PortProfile] = field(
        default_factory=list
    )

    scenarios: list[ScenarioDefinition] = field(
        default_factory=list
    )

    allocations: list[AllocationDefinition] = field(
        default_factory=list
    )
