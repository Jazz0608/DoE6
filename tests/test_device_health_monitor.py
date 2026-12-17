import sys

from PyQt6.QtWidgets import QApplication

from core.services.execution_service import (
    ExecutionService,
)

from drivers.gui.device_health_monitor import (
    DeviceHealthMonitor,
)

from PyQt6.QtCore import QTimer

app = QApplication(sys.argv)

service = ExecutionService()

service.device_manager.connect(
    "KT002_A"
)

service.device_manager.error(
    "KT002_A",
    "USB timeout"
)

dlg = DeviceHealthMonitor(
    service.device_manager
)

dlg.resize(
    1200,
    600,
)

dlg.show()

app.exec()