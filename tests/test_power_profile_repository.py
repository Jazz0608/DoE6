import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(
    0,
    str(ROOT)
)

from core.repository import (
    PowerProfileRepository
)

profiles = PowerProfileRepository.load(
    "profiles/power_profiles.yaml"
)

print(profiles)