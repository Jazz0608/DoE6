from drivers.profile_loader import load_profile

from drivers.kt002.controller import KT002Controller

from drivers.load_controller import LoadController

from drivers.power_meter_controller import (
    PowerMeterController,
)

import time


profile = load_profile(
    "demo_pd_charger"
)

kt = KT002Controller()
load = LoadController()
power = PowerMeterController()

try:

    print()
    print("DOE6 Phase 13C")
    print("-" * 60)

    kt.connect()
    load.connect()
    power.connect()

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

        time.sleep(1)

        load_result = load.measure()
        power_result = power.measure()

        print(
            f"KT002 Voltage : "
            f"{kt_result.measured_voltage:.3f}V"
        )

        print(
            f"Load Voltage  : "
            f"{load_result.voltage:.3f}V"
        )

        print(
            f"Load Current  : "
            f"{load_result.current:.3f}A"
        )

        print(
            f"Load Power    : "
            f"{load_result.power:.3f}W"
        )

        print(
            f"Input Power   : "
            f"{power_result.power:.3f}W"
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
        power.disconnect()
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
