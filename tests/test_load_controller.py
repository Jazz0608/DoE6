from drivers.load_controller import LoadController

load = LoadController()

load.connect()

load.apply_load(0.5)

result = load.measure()

print(result)

load.remove_load()

load.disconnect()