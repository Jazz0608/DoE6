from drivers.load_controller import LoadController
import time

LOAD_POINTS = [0.5, 1.0, 2.0]

print("=" * 72)
print("Load Controller Multi-Load-Point Validation")
print("=" * 72)

load = LoadController()

try:
    load.connect()

    print(
        f"{'Set(A)':<10}"
        f"{'Voltage(V)':<15}"
        f"{'Current(A)':<15}"
        f"{'Power(W)':<15}"
    )

    print("-" * 55)

    for current in LOAD_POINTS:

        load.apply_load(current)

        time.sleep(1)

        result = load.measure()

        print(
            f"{current:<10.3f}"
            f"{result.voltage:<15.3f}"
            f"{result.current:<15.3f}"
            f"{result.power:<15.3f}"
        )

    load.remove_load()

finally:

    try:
        load.remove_load()
    except Exception:
        pass

    try:
        load.disconnect()
    except Exception:
        pass

    print()
    print("Validation Complete")