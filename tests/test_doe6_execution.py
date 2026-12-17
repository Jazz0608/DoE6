import yaml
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


def build_controllers():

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

    return controllers


def main():

    controllers = build_controllers()

    PRODUCT_FILE = (
        "profiles/P7_REGRESSION.yaml"
    )

    with open(
        PRODUCT_FILE,
        "r",
        encoding="utf-8",
    ) as f:

        data = yaml.safe_load(f)

    ports = data["ports"]

    allocation = data[
    "allocations"
    ]["C1+C2+A1"][0]["ports"]

    for (
        port,
        power,
    ) in allocation.items():

        device_name = None

        for p in ports:

            if (
                p["port_name"]
                == port
            ):

                device_name = (
                    p["device"]
                )

                break

        if power >= 45:

            voltage = 20

        elif power >= 18:

            voltage = 9

        else:

            voltage = 5

        controller = (
            controllers[device_name]
        )

        print(
            f"{port}"
            f" -> "
            f"{device_name}"
            f" -> "
            f"{voltage}V"
        )

        with controller:

            result = (
                controller.set_voltage_result(
                    voltage
                )
            )

        print(
            result.requested_voltage,
            result.measured_voltage,
            result.pdo_index,
        )

    print("PASS")


if __name__ == "__main__":
    main()