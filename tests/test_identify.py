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

controller = KT002Controller(
    transport=KT002USBTransport(
        device_index=0
    )
)

with controller:

    reply = controller.send_command(
        "ID_A"
    )

    print(reply)