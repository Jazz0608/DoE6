from drivers.profile_loader import load_profile

from drivers.kt002.controller import KT002Controller
from drivers.load_controller import LoadController
from drivers.power_meter_controller import (
    PowerMeterController,
)

from drivers.test_data_models import TestResult
from drivers.result_repository import TestResultRepository

import time


profile = load_profile(
    "demo_pd_charger"
)

repo = TestResultRepository()

kt = KT002Controller()
load = LoadController()
power = PowerMeterController()

try:

    print()
    print("DOE6 Phase 14D")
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

        result = TestResult(
            pdo_voltage=point.voltage,
            load_current=point.current,

            kt002_voltage=kt_result.measured_voltage,

            input_power=power_result.power,

            output_voltage=load_result.voltage,
            output_current=load_result.current,
            output_power=load_result.power,
        )

        repo.add(result)

        print(result)

    print()
    print("=" * 60)
    print(f"RESULT COUNT : {len(repo.all())}")
    print("=" * 60)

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