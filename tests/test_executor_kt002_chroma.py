from drivers.profile_loader import load_profile
from drivers.kt002.controller import KT002Controller
from drivers.load_controller import LoadController

profile = load_profile(
    "demo_pd_charger"
)

kt = KT002Controller()
load = LoadController()

try:

    print()
    print("DOE6 Phase 13B")
    print("-" * 40)

    kt.connect()
    load.connect()

    for point in profile.test_points:

        print()

        print(
            f"PDO  : {point.voltage}V"
        )

        print(
            f"LOAD : {point.current:.1f}A"
        )

        kt_result = kt.set_voltage_result(
            point.voltage
        )

        load.apply_load(
            point.current
        )

        measurement = load.measure()

        print(
            f"KT002 Voltage : "
            f"{kt_result.measured_voltage:.3f}V"
        )

        print(
            f"Load Voltage  : "
            f"{measurement.voltage:.3f}V"
        )

        print(
            f"Load Current  : "
            f"{measurement.current:.3f}A"
        )

        print(
            f"Load Power    : "
            f"{measurement.power:.3f}W"
        )

finally:

    print()

    print("Cleanup...")

    try:
        load.remove_load()
    except Exception:
        pass

    try:
        load.disconnect()
    except Exception:
        pass

    try:
        kt.set_voltage_result(5)
    except Exception:
        pass

    try:
        kt.close()
    except Exception:
        pass

    print("Cleanup Complete")