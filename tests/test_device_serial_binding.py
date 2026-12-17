from core.repository import (
    DeviceRepository,
)

from drivers.kt002.transport import (
    KT002USBTransport,
)

devices = DeviceRepository.load(
    "profiles/devices.yaml"
)

for device in devices:

    transport = KT002USBTransport(
        serial=device["serial"]
    )

    found, pid = transport.find_device()

    print(
        device["name"],
        device["serial"],
        found is not None,
        pid,
    )