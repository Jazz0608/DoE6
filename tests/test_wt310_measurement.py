from drivers.wt310 import WT310

meter = WT310()

try:
    meter.connect()

    print("=" * 72)
    print("WT310 Measurement Validation")
    print("=" * 72)

    print(f"Voltage  : {meter.read_voltage()}")
    print(f"Current  : {meter.read_current()}")
    print(f"Power    : {meter.read_power()}")
    print(f"PF       : {meter.read_pf()}")
    print(f"Frequency: {meter.read_frequency()}")

finally:
    meter.disconnect()

    print()
    print("Disconnect Complete")
