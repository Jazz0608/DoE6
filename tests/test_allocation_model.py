from drivers.allocation_models import AllocationDefinition

allocation = AllocationDefinition(
    scenario_name="ALL",
    allocations={
        "C1": 45,
        "C2": 30,
        "A1": 15,
        "A2": 15,
    },
)

print(allocation)
