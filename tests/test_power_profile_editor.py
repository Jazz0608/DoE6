import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import sys

from PyQt6.QtWidgets import QApplication

from drivers.gui.power_profile_editor import (
    PowerProfileEditor,
)

app = QApplication(sys.argv)

w = PowerProfileEditor()
w.show()

app.exec()