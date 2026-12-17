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

for index in range(4):

    controller = KT002Controller(
        transport=KT002USBTransport(
            device_index=index
        )
    )

    print(
        f"Testing KT002_{chr(65 + index)}"
    )

    with controller:

        ack = controller.lua_ping()

        print(
            f"KT002_{chr(65 + index)}",
            ack,
        )

print("PASS")