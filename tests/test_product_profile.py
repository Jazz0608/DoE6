from profiles.demo_pd_charger import PROFILE

print()
print("Product Profile")
print("-" * 40)

print(f"Name : {PROFILE.name}")

print()
print("Test Points")
print("-" * 40)

for point in PROFILE.test_points:

    print(
        f"PDO={point.voltage}V "
        f"Load={point.current:.1f}A"
    )