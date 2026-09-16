from drivers.load_controller import LoadController
import time

PROFILE = [
    0.5,
    1.0,
    2.0,
]

print("=" * 72)
print("Load Profile Validation")
print("=" * 72)

load = LoadController()

try:
    load.connect()

    for current in PROFILE:

        print()
        print(f"Applying Load = {current:.1f}A")

        load.apply_load(current)

        time.sleep(1)

        result = load.measure()

        print(result)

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
print("Profile Validation Complete")