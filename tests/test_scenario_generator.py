from drivers.scenario_generator import generate_scenarios

scenarios = generate_scenarios([
    "C1",
    "C2",
    "A1",
    "A2",
])

for scenario in scenarios:
    print("+".join(scenario))
