from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QComboBox,
    QTableWidget,
    QTableWidgetItem,
    QHBoxLayout,
)


class PowerProfileDialog(QDialog):

    def __init__(
        self,
        parent=None,
        profile=None,
    ):
        super().__init__(parent)

        self.setWindowTitle(
            "Power Profile"
        )

        if profile is None:
            profile = {
                "name": "",
                "protocol": "PD",
                "max_power": 0,
                "pdo_list": [],
            }

        layout = QVBoxLayout(self)

        layout.addWidget(
            QLabel("Profile ID")
        )

        self.profile_id = QLineEdit(
            profile.get(
                "name",
                "",
            )
        )

        layout.addWidget(
            self.profile_id
        )

        layout.addWidget(
            QLabel("Protocol")
        )

        self.protocol = QComboBox()

        self.protocol.addItems(
            [
                "PD",
                "QC",
                "BC1.2",
            ]
        )

        idx = self.protocol.findText(
            profile.get(
                "protocol",
                "PD",
            )
        )

        if idx >= 0:
            self.protocol.setCurrentIndex(
                idx
            )

        layout.addWidget(
            self.protocol
        )

        layout.addWidget(
            QLabel("Power (W)")
        )

        self.power = QLineEdit(
            str(
                profile.get(
                    "max_power",
                    0,
                )
            )
        )

        layout.addWidget(
            self.power
        )

        layout.addWidget(
            QLabel("PDO List")
        )

        self.table = QTableWidget()

        self.table.setColumnCount(2)

        self.table.setHorizontalHeaderLabels(
            [
                "Voltage",
                "Current",
            ]
        )

        pdo_list = profile.get(
            "pdo_list",
            [],
        )

        self.table.setRowCount(
            len(pdo_list)
        )

        for row, pdo in enumerate(
            pdo_list
        ):

            self.table.setItem(
                row,
                0,
                QTableWidgetItem(
                    str(
                        pdo.get(
                            "voltage",
                            "",
                        )
                    )
                ),
            )

            self.table.setItem(
                row,
                1,
                QTableWidgetItem(
                    str(
                        pdo.get(
                            "current",
                            "",
                        )
                    )
                ),
            )

        layout.addWidget(
            self.table
        )

        btn_layout = QHBoxLayout()

        btn_add = QPushButton(
            "Add Row"
        )
        btn_add.clicked.connect(
            self.add_row
        )

        btn_delete = QPushButton(
            "Delete Row"
        )
        btn_delete.clicked.connect(
            self.delete_row
        )

        btn_layout.addWidget(
            btn_add
        )

        btn_layout.addWidget(
            btn_delete
        )

        layout.addLayout(
            btn_layout
        )

        btn_ok = QPushButton("OK")
        btn_ok.clicked.connect(
            self.accept
        )

        layout.addWidget(btn_ok)

    def add_row(self):

        self.table.insertRow(
            self.table.rowCount()
        )

    def delete_row(self):

        row = self.table.currentRow()

        if row >= 0:

            self.table.removeRow(row)

    def get_result(self):

        pdo_list = []

        for row in range(
            self.table.rowCount()
        ):

            try:

                voltage_item = (
                    self.table.item(
                        row,
                        0,
                    )
                )

                current_item = (
                    self.table.item(
                        row,
                        1,
                    )
                )

                if (
                    voltage_item is None
                    or current_item is None
                ):
                    continue

                pdo_list.append(
                    {
                        "voltage": float(
                            voltage_item.text()
                        ),
                        "current": float(
                            current_item.text()
                        ),
                    }
                )

            except Exception:
                pass

        try:
            power = float(
                self.power.text()
            )

        except Exception:
            power = 0

        return {
            "name":
                self.profile_id.text().strip(),

            "protocol":
                self.protocol.currentText(),

            "max_power":
                power,

            "pdo_list":
                pdo_list,
        }