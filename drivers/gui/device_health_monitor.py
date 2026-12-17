from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
)

from PyQt6.QtCore import QTimer

from PyQt6.QtGui import QColor

class DeviceHealthMonitor(QDialog):

    def __init__(
        self,
        device_manager,
        parent=None,
    ):
        super().__init__(parent)

        self.device_manager = device_manager

        self.setWindowTitle(
            "Device Health Monitor"
        )

        layout = QVBoxLayout(self)

        self.table = QTableWidget()

        self.table.verticalHeader().setVisible(
            False
        )

        layout.addWidget(
            self.table
        )

        self.refresh()

        self.timer = QTimer(self)

        self.timer.timeout.connect(
            self.refresh
        )

        self.timer.start(1000)

    def refresh(self):

        data = (
            self.device_manager
            .get_dashboard_data()
        )

        print(data)
        
        self.table.setColumnCount(6)

        self.table.setHorizontalHeaderLabels(
            [
                "Device",
                "Status",
                "Errors",
                "Last Error",
                "Last Seen",
                "Disconnect",
            ]
        )

        self.table.setRowCount(
            len(data)
        )

        self.table.horizontalHeader().setStretchLastSection(
            True
        )

        header = self.table.horizontalHeader()

        header.setSectionResizeMode(
            0,
            QHeaderView.ResizeMode.ResizeToContents
        )

        header.setSectionResizeMode(
            1,
            QHeaderView.ResizeMode.ResizeToContents
        )

        header.setSectionResizeMode(
            2,
            QHeaderView.ResizeMode.ResizeToContents
        )

        header.setSectionResizeMode(
            3,
            QHeaderView.ResizeMode.Stretch
        )

        header.setSectionResizeMode(
            4,
            QHeaderView.ResizeMode.Stretch
        )

        header.setSectionResizeMode(
            5,
            QHeaderView.ResizeMode.Stretch
        )
        
        for row, item in enumerate(data):

            self.table.setItem(
                row,
                0,
                QTableWidgetItem(
                    item["name"]
                ),
            )

            status = item["status"]

            status_item = QTableWidgetItem(
                 status
            )

            if status == "ONLINE":

                  status_item.setBackground(
                      QColor("#90EE90")
                   )

            elif status == "ERROR":

                  status_item.setBackground(
                     QColor("#FF7F7F")
                   )

            else:

                  status_item.setBackground(
                      QColor("#D3D3D3")
                   )

            self.table.setItem(
                 row,
                  1,
                status_item,
            )

            self.table.setItem(
                row,
                2,
                QTableWidgetItem(
                    str(
                        item["error_count"]
                    )
                ),
            )

            self.table.setItem(
                row,
                3,
                QTableWidgetItem(
                    str(
                        item["last_error"]
                    )
                ),
            )

            self.table.setItem(
                row,
                4,
                QTableWidgetItem(
                    str(
                        item["last_seen"]
                    )
                ),
            )

            self.table.setItem(
                row,
                5,
                QTableWidgetItem(
                    str(
                        item[
                            "disconnect_reason"
                        ]
                    )
                ),
            )