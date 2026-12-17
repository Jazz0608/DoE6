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

    print(
        "KT002_1 PID =",
        ctrl1.pid,
    )

    print(
        "KT002_2 PID =",
        ctrl2.pid,
    )

    reply1 = ctrl1.lua_ping()

    reply2 = ctrl2.lua_ping()

    print(
        "KT002_1 ACK =",
        hex(reply1.header)
    )

    print(
        "KT002_2 ACK =",
        hex(reply2.header)
    )

print("PASS")