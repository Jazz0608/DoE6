from services.device_manager import DeviceManager

manager = DeviceManager()

manager.register("KT002_A")
manager.register("KT002_B")
manager.register("LOAD_A")

print(manager.get_all())