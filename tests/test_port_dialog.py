import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PyQt6.QtWidgets import QApplication

from drivers.gui.port_dialog import (
    PortDialog,
)

app = QApplication(sys.argv)

dlg = PortDialog()

if dlg.exec():
    print(
        dlg.get_result()
    )