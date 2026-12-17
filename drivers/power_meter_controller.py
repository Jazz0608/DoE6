from drivers.wt310 import WT310
from drivers.power_meter_models import PowerMeasurement


class PowerMeterController:

    def __init__(self):
        self.meter = WT310()

    def connect(self):
        self.meter.connect()

    def disconnect(self):
        self.meter.disconnect()

    def measure(self):
        return PowerMeasurement(
            voltage=self.meter.read_voltage(),
            current=self.meter.read_current(),
            power=self.meter.read_power(),
            power_factor=self.meter.read_pf(),
            frequency=self.meter.read_frequency(),
        )