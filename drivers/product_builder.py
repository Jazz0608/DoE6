from drivers.product_configuration_v2 import ProductConfigurationV2
from drivers.product_configuration_models import PortDefinition
from drivers.scenario_definition_models import ScenarioDefinition
from drivers.scenario_generator import generate_scenarios


def create_product_configuration(product_name, ports):

    config = ProductConfigurationV2(
        product_name=product_name
    )

    for port_name, protocol in ports:
        config.ports.append(
            PortDefinition(
                port_name=port_name,
                protocol=protocol,
            )
        )

    port_names = [name for name, _ in ports]

    for scenario_ports in generate_scenarios(port_names):
        config.scenarios.append(
            ScenarioDefinition(
                scenario_name='+'.join(scenario_ports),
                ports=scenario_ports,
            )
        )

    return config
