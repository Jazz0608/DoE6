from drivers.chroma6312 import Chroma6312
from drivers.load_models import LoadMeasurement


class LoadController:

    def __init__(self):
        self.load = Chroma6312()

    def connect(self):
        return self.load.connect()

    def disconnect(self):
        self.load.disconnect()

    def apply_load(self, current):
        self.load.set_current(current)
        self.load.load_on()

    def remove_load(self):
        self.load.load_off()

    def measure(self):
        return LoadMeasurement(
            voltage=self.load.read_voltage(),
            current=self.load.read_current(),
            power=self.load.read_power(),
        )