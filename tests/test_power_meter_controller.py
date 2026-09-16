from drivers.power_meter_controller import PowerMeterController

meter = PowerMeterController()

try:
    meter.connect()

    result = meter.measure()

    print()
    print("Power Meter Controller Result")
    print("-" * 40)
    print(result)

finally:
    meter.disconnect()

    print()
    print("Disconnect Complete")