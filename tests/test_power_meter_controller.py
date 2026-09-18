from drivers.power_meter_controller import PowerMeterController

meter = PowerMeterController()

try:
    meter.connect()

    result = meter.measure()

    print(result)

finally:
    meter.disconnect()