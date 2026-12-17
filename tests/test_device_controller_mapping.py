import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(
    0,
    str(ROOT)
)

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
        serial=device[
            "serial"
        ]
    )

    usb_device, pid = (
        transport.find_device()
    )

    print(
        device["name"],
        usb_device is not None,
        pid,
    )