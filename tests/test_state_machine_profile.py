from drivers.doe_state_machine import DOEStateMachine
from drivers.profile_loader import load_profile

machine = DOEStateMachine()

profile = load_profile(
    "demo_pd_charger"
)

print()
print(f"STATE: {machine.state.name}")

machine.next()

print(f"STATE: {machine.state.name}")
print(f"PROFILE: {profile.name}")

machine.next()

for point in profile.test_points:

    print()
    print(f"STATE: {machine.state.name}")

    print(
        f"PDO={point.voltage}V "
        f"LOAD={point.current:.1f}A"
    )

machine.next()

print()
print(f"STATE: {machine.state.name}")

machine.next()

print(f"STATE: {machine.state.name}")