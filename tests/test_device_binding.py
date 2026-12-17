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

devices = [
    {
        "name": "KT002_A",
        "serial": "5A5AA5A6001D003D5547500120353332",
    },
    {
        "name": "KT002_B",
        "serial": "5A5AA5A60042002A3036511236383539",
    },
]

DeviceRepository.save(
    "profiles/devices.yaml",
    devices,
)

print("SAVE OK")

loaded = DeviceRepository.load(
    "profiles/devices.yaml"
)

print(loaded)