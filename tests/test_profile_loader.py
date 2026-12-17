from drivers.profile_loader import load_profile

profile = load_profile(
    "demo_pd_charger"
)

print()
print("Profile Loaded")
print("-" * 40)

print(profile.name)

print()

for point in profile.test_points:

    print(
        f"{point.voltage}V "
        f"{point.current}A"
    )