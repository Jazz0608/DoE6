from drivers.profile_loader import load_profile
from drivers.kt002.controller import KT002Controller


profile = load_profile(
    "demo_pd_charger"
)

kt = KT002Controller()

try:

    print()
    print("DOE6 Phase 13A")
    print("-" * 40)

    kt.connect()

    for point in profile.test_points:

        print()

        print(
            f"REQUEST PDO : "
            f"{point.voltage}V"
        )

        result = kt.set_voltage_result(
            point.voltage
        )

        print(
            f"KT002 : "
            f"{result.measured_voltage:.3f}V"
        )

finally:

    print()

    print("Returning to 5V...")

    try:
        kt.set_voltage_result(5)
    except Exception:
        pass

    try:
        kt.close()
    except Exception:
        pass

    print("Cleanup Complete")