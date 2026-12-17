from drivers.product_builder import create_product_configuration

config = create_product_configuration(
    '100W_2C2A',
    [
        ('C1', 'PD'),
        ('C2', 'PD'),
        ('A1', 'QC'),
        ('A2', 'QC'),
    ]
)

print(f'Product: {config.product_name}')
print(f'Ports: {len(config.ports)}')
print(f'Scenarios: {len(config.scenarios)}')

for scenario in config.scenarios:
    print(scenario.scenario_name)
