from drivers.product_configuration_models import (
    ProductConfiguration,
    PortDefinition,
    AllocationScenario,
)

config = ProductConfiguration(
    product_name="100W_2C2A"
)

config.ports.extend(
    [
        PortDefinition(
            port_name="C1",
            protocol="PD",
        ),
        PortDefinition(
            port_name="C2",
            protocol="PD",
        ),
        PortDefinition(
            port_name="A1",
            protocol="QC",
        ),
        PortDefinition(
            port_name="A2",
            protocol="QC",
        ),
    ]
)

config.scenarios.append(
    AllocationScenario(
        scenario_name="ALL",
        allocations={
            "C1": 45,
            "C2": 30,
            "A1": 15,
            "A2": 15,
        },
    )
)

print(config)
