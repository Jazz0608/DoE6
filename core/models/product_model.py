from dataclasses import dataclass, field

from .allocation_model import AllocationModel
from .power_profile import PowerProfile
from .scenario_model import ScenarioModel


@dataclass
class PortModel:
    name: str

    port_type: str

    enabled: bool = True

    supported_profiles: list[str] = field(
        default_factory=list
    )


@dataclass
class ProductInfo:
    model_name: str = ""

    vendor: str = ""

    total_power: float = 0.0


@dataclass
class ProductModel:
    product_info: ProductInfo = field(
        default_factory=ProductInfo
    )

    ports: list[PortModel] = field(
        default_factory=list
    )

    power_profiles: list[PowerProfile] = field(
        default_factory=list
    )

    allocations: list[AllocationModel] = field(
        default_factory=list
    )

    scenarios: list[ScenarioModel] = field(
        default_factory=list
    )