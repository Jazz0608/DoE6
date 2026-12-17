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

tests = [
    ("KT002_A", 0, 20),
    ("KT002_B", 1, 15),
    ("KT002_C", 2, 9),
    ("KT002_D", 3, 5),
]

passed = 0
failed = 0

for (
    name,
    device_index,
    voltage,
) in tests:

    print()
    print(
        "=" * 50
    )

    print(
        f"Testing {name} "
        f"({voltage}V)"
    )

    try:

        controller = KT002Controller(
            transport=KT002USBTransport(
                device_index=device_index
            )
        )

        with controller:

            result = (
                controller.set_voltage_result(
                    voltage
                )
            )

        print(
            f"{name} PASS"
        )

        print(
            f"Request="
            f"{result.requested_voltage}V"
        )

        print(
            f"Measure="
            f"{result.measured_voltage:.3f}V"
        )

        print(
            f"PDO="
            f"{result.pdo_index}"
        )

        passed += 1

    except Exception as exc:

        print(
            f"{name} FAIL"
        )

        print(exc)

        failed += 1

print()
print("=" * 50)

print(
    f"PASS={passed}"
)

print(
    f"FAIL={failed}"
)

print(
    "DONE"
)