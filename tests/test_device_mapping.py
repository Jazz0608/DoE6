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

devices = DeviceRepository.load(
    "profiles/devices.yaml"
)

for device in devices:

    print(
        device["name"],
        device["serial"]
    )