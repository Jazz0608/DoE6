from drivers.allocation_models import AllocationDefinition


def create_empty_allocations(configuration):

    allocations = []

    for scenario in configuration.scenarios:

        allocation_map = {}

        for port in scenario.ports:
            allocation_map[port] = 0

        allocations.append(
            AllocationDefinition(
                scenario_name=scenario.scenario_name,
                allocations=allocation_map,
            )
        )

    return allocations
