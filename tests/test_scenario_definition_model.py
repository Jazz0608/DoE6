from drivers.scenario_definition_models import ScenarioDefinition

scenario = ScenarioDefinition(
    scenario_name="C1+C2",
    ports=["C1", "C2"],
)

print(scenario)
