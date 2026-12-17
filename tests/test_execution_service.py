import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(
    0,
    str(ROOT)
)

from core.services.execution_service import (
    ExecutionService,
)

service = ExecutionService()

ports = [
    (
        "C1",
        "PD",
        100,
        "PD100",
        "KT002_1",
    ),
    (
        "C2",
        "PD",
        100,
        "PD100",
        "KT002_2",
    ),
]

allocation = {
    "C1": 60,
    "C2": 20,
}

results = service.execute(
    ports,
    allocation,
)

for result in results:

    print(result)