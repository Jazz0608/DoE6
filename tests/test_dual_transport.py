import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(
    0,
    str(ROOT)
)

from drivers.kt002.transport import (
    KT002USBTransport,
)

t1 = KT002USBTransport(
    device_index=0
)

t2 = KT002USBTransport(
    device_index=1
)

print(
    "KT002_1 =",
    t1.find_device()
)

print(
    "KT002_2 =",
    t2.find_device()
)