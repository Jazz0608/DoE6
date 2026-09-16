from drivers.wt310 import WT310

meter = WT310()

try:
    meter.connect()

    print("=" * 72)
    print("WT310 Driver Validation")
    print("=" * 72)

    print()
    print("ID:")
    print(meter.get_id())

    print()
    print("Voltage:")
    print(meter.read_voltage())

    print()
    print("Current:")
    print(meter.read_current())

    print()
    print("Power:")
    print(meter.read_power())

finally:
    meter.disconnect()

    print()
    print("Disconnect Complete")