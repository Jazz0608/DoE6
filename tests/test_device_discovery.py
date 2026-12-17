import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(
    0,
    str(ROOT)
)

from core.services.device_discovery_service import (
    DeviceDiscoveryService,
)

service = DeviceDiscoveryService()

devices = service.scan()

for device in devices:

    print(device)