from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QListWidget,
    QTableWidget,
    QTableWidgetItem,
)

from core.repository import (
    PowerProfileRepository,
)


class PowerProfileEditor(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)

        main_layout = QHBoxLayout(self)

        # Left Panel
        left_layout = QVBoxLayout()

        left_layout.addWidget(
            QLabel("Profiles")
        )

        self.profile_list = QListWidget()

        left_layout.addWidget(
            self.profile_list
        )

        main_layout.addLayout(
            left_layout,
            1
        )

        # Right Panel
        right_layout = QVBoxLayout()

        right_layout.addWidget(
            QLabel("Profile Name")
        )

        self.profile_name = QLineEdit()

        right_layout.addWidget(
            self.profile_name
        )

        right_layout.addWidget(
            QLabel("Protocol")
        )

        self.protocol = QLineEdit(
            "PD"
        )

        right_layout.addWidget(
            self.protocol
        )

        right_layout.addWidget(
            QLabel("Max Power (W)")
        )

        self.max_power = QLineEdit(
            "100"
        )

        right_layout.addWidget(
            self.max_power
        )

        right_layout.addWidget(
            QLabel("PDO List")
        )

        self.pdo_table = QTableWidget()

        self.pdo_table.setColumnCount(2)

        self.pdo_table.setHorizontalHeaderLabels(
            [
                "Voltage (V)",
                "Current (A)",
            ]
        )

        right_layout.addWidget(
            self.pdo_table
        )

        btn_layout = QHBoxLayout()

        self.btn_add = QPushButton(
            "Add PDO"
        )

        self.btn_delete = QPushButton(
            "Delete PDO"
        )

        self.btn_save = QPushButton(
            "Save Profile"
        )

        btn_layout.addWidget(
            self.btn_add
        )

        btn_layout.addWidget(
            self.btn_delete
        )

        btn_layout.addWidget(
            self.btn_save
        )

        right_layout.addLayout(
            btn_layout
        )

        main_layout.addLayout(
            right_layout,
            3
        )

        self.btn_add.clicked.connect(
            self.add_pdo
        )

        self.btn_delete.clicked.connect(
            self.delete_pdo
        )

        self.btn_save.clicked.connect(
            self.save_profile
        )

        self.profile_list.currentTextChanged.connect(
            self.profile_changed
        )

        self.load_profiles()

    def load_profiles(self):

        self.profile_list.clear()

        try:

            profiles = (
                PowerProfileRepository.load(
                    "profiles/power_profiles.yaml"
                )
            )

            for profile in profiles:

                self.profile_list.addItem(
                    profile.get(
                        "name",
                        ""
                    )
                )

        except Exception as e:

            print(
                f"Load Profile List Error: {e}"
            )

    def profile_changed(self, name):

        if not name:
            return

        profiles = (
            PowerProfileRepository.load(
                "profiles/power_profiles.yaml"
            )
        )

        for profile in profiles:

            if profile.get("name") == name:

                self.load_profile(
                    profile
                )
                break

    def add_pdo(self):

        row = self.pdo_table.rowCount()

        self.pdo_table.insertRow(
            row
        )

        self.pdo_table.setItem(
            row,
            0,
            QTableWidgetItem("5")
        )

        self.pdo_table.setItem(
            row,
            1,
            QTableWidgetItem("3")
        )

    def delete_pdo(self):

        row = self.pdo_table.currentRow()

        if row >= 0:

            self.pdo_table.removeRow(
                row
            )

    def get_profile(self):

        pdo_list = []

        for row in range(
            self.pdo_table.rowCount()
        ):

            try:

                voltage = float(
                    self.pdo_table.item(
                        row,
                        0
                    ).text()
                )

                current = float(
                    self.pdo_table.item(
                        row,
                        1
                    ).text()
                )

                pdo_list.append(
                    {
                        "voltage":
                            voltage,
                        "current":
                            current,
                    }
                )

            except Exception:

                pass

        return {
            "name":
                self.profile_name.text(),

            "protocol":
                self.protocol.text(),

            "max_power":
                float(
                    self.max_power.text()
                    or 0
                ),

            "pdo_list":
                pdo_list,
        }

    def load_profile(
        self,
        profile
    ):

        self.profile_name.setText(
            profile.get(
                "name",
                ""
            )
        )

        self.protocol.setText(
            profile.get(
                "protocol",
                "PD"
            )
        )

        self.max_power.setText(
            str(
                profile.get(
                    "max_power",
                    0
                )
            )
        )

        self.pdo_table.setRowCount(0)

        for pdo in profile.get(
            "pdo_list",
            []
        ):

            row = self.pdo_table.rowCount()

            self.pdo_table.insertRow(
                row
            )

            self.pdo_table.setItem(
                row,
                0,
                QTableWidgetItem(
                    str(
                        pdo["voltage"]
                    )
                ),
            )

            self.pdo_table.setItem(
                row,
                1,
                QTableWidgetItem(
                    str(
                        pdo["current"]
                    )
                ),
            )

    def save_profile(self):

        profile = self.get_profile()

        try:

            profiles = (
                PowerProfileRepository.load(
                    "profiles/power_profiles.yaml"
                )
            )

        except Exception:

            profiles = []

        profile_name = profile.get(
            "name",
            ""
        )

        profiles = [
            p
            for p in profiles
            if p.get("name") != profile_name
        ]

        profiles.append(profile)

        PowerProfileRepository.save(
            "profiles/power_profiles.yaml",
            profiles
        )

        self.load_profiles()

        print(
            f"Saved: {profile_name}"
        )