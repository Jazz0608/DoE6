from drivers.product_configuration_v2 import ProductConfigurationV2
from drivers.product_configuration_models import PortDefinition
from drivers.product_configuration_yaml import (
    save_configuration,
    load_configuration,
)

config = ProductConfigurationV2(
    product_name="100W_2C2A"
)

config.ports.extend([
    PortDefinition("C1", "PD"),
    PortDefinition("C2", "PD"),
    PortDefinition("A1", "QC"),
    PortDefinition("A2", "QC"),
])

save_configuration(
    config,
    "product_config.yaml",
)

loaded = load_configuration(
    "product_config.yaml"
)

print(loaded)
