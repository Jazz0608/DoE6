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

from drivers.kt002 import (
    KT002Controller,
)

from drivers.kt002.transport import (
    KT002USBTransport,
)

devices = DeviceRepository.load(
    "profiles/devices.yaml"
)

controllers = {}

for device in devices:

    transport = KT002USBTransport(
        serial=device[
            "serial"
        ]
    )

    controllers[
        device["name"]
    ] = KT002Controller(
        transport=transport
    )

for name, controller in (
    controllers.items()
):

    with controller:

        reply = (
            controller.lua_ping()
        )

        print(
            name,
            hex(reply.header)
        )

print("PASS")