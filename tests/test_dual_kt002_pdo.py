import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(
    0,
    str(ROOT)
)

from drivers.kt002 import (
    KT002Controller,
)

from drivers.kt002.transport import (
    KT002USBTransport,
)

ctrl1 = KT002Controller(
    transport=KT002USBTransport(
        device_index=0
    )
)

ctrl2 = KT002Controller(
    transport=KT002USBTransport(
        device_index=1
    )
)

with ctrl1, ctrl2:

    print("KT002_1 PDO test")

    r1 = ctrl1.set_voltage_result(
        20
    )

    print(
    "KT002_1 OK",
    r1.measured_voltage
)

    print("KT002_2 PDO test")

    r2 = ctrl2.set_voltage_result(
        9
    )

    print(
    "KT002_2 OK",
    r2.measured_voltage
)

    print(
    "KT002_1",
    r1.requested_voltage,
    r1.measured_voltage,
    r1.pdo_index,
)

print(
    "KT002_2",
    r2.requested_voltage,
    r2.measured_voltage,
    r2.pdo_index,
)

print("PASS")