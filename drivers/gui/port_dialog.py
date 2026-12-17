from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QLabel,
    QLineEdit,
    QComboBox,
    QPushButton,
    QHBoxLayout,
)

from core.repository import (
    PowerProfileRepository,
)

from core.repository import (
    DeviceRepository,
)

from drivers.gui.power_profile_manager import (
    PowerProfileManager,
)

class PortDialog(QDialog):

    def __init__(
        self,
        parent=None,
        port_name="",
        protocol="PD",
        max_power=0,
        profile="",
        device="",
    ):
        super().__init__(parent)

        self.setWindowTitle("Port")

        self._init_profile = profile
        
        self._init_device = device

        layout = QVBoxLayout(self)

        #
        # Port Name
        #

        layout.addWidget(QLabel("Port Name"))

        self.port_name = QLineEdit(port_name)

        layout.addWidget(self.port_name)

        #
        # Protocol
        #

        layout.addWidget(QLabel("Protocol"))

        self.protocol = QComboBox()

        self.protocol.addItems(
            [
                "PD",
                "BC1.2",
                "QC",
            ]
        )

        idx = self.protocol.findText(protocol)

        if idx >= 0:
            self.protocol.setCurrentIndex(idx)

        layout.addWidget(self.protocol)

        #
        # Max Power
        #

        layout.addWidget(QLabel("Max Power (W)"))

        self.max_power = QLineEdit(
            str(max_power)
        )

        layout.addWidget(self.max_power)

        #
        # Power Profile
        #

        layout.addWidget(
            QLabel("Power Profile")
        )

        profile_layout = QHBoxLayout()

        self.profile_combo = QComboBox()
        self.profile_combo.setEditable(True)  # 可搜尋輸入
        self.profile_combo.setMaxVisibleItems(8)  # 最多顯示 8 項

        profile_layout.addWidget(
            self.profile_combo
        )

        self.btn_manage_profile = QPushButton(
            "Manage..."
        )

        profile_layout.addWidget(
            self.btn_manage_profile
        )

        layout.addLayout(
            profile_layout
        )

        #
        # Device
        #

        layout.addWidget(
            QLabel("Device")
        )

        self.device_combo = QComboBox()

        layout.addWidget(
            self.device_combo
        )
        
        #
        # Protocol Filter
        #

        self.protocol.currentTextChanged.connect(
            self.reload_profiles
        )

        self.reload_profiles()
        self.reload_devices()

        self.btn_manage_profile.clicked.connect(
            self.manage_profiles
        )
        #
        # OK
        #

        ok = QPushButton("OK")

        ok.clicked.connect(
            self.accept
        )

        layout.addWidget(ok)

    def manage_profiles(self):

        dlg = PowerProfileManager(self)

        dlg.resize(
            550,
            450
        )

        geo = self.geometry()

        dlg.move(
            geo.x() + geo.width() + 10,
            geo.y()
        )

        dlg.exec()

        self.reload_profiles()
    
    def reload_devices(self):

            self.device_combo.clear()

            try:

                devices = (
                    DeviceRepository.load(
                        "profiles/devices.yaml"
                    )
                )

                for device in devices:

                    self.device_combo.addItem(
                        device["name"]
                    )

                if self._init_device:

                    idx = self.device_combo.findText(
                        self._init_device
                    )

                    if idx >= 0:

                        self.device_combo.setCurrentIndex(
                            idx
                        )
        
            except Exception as e:

                print(
                    f"Device load error: {e}"
                )
        
    def reload_profiles(self):

        protocol = (
            self.protocol.currentText()
        )

        current_profile = (
            self.profile_combo.currentText()
        )

        self.profile_combo.clear()

        try:

            profiles = (
                PowerProfileRepository.load(
                    "profiles/power_profiles.yaml"
                )
            )

            for profile in profiles:

                if (
                    profile.get(
                        "protocol",
                        ""
                    )
                    == protocol
                ):

                    self.profile_combo.addItem(
                        profile["name"]
                    )

        except Exception as e:

            print(
                f"Profile load error: {e}"
            )

            return

        #
        # 編輯既有 Port 時恢復選項
        #

        target = (
            current_profile
            or self._init_profile
        )

        if target:

            idx = (
                self.profile_combo.findText(
                    target
                )
            )

            if idx >= 0:

                self.profile_combo.setCurrentIndex(
                    idx
                )

    def get_result(self):

        try:

            max_power = int(
                self.max_power.text()
            )

        except ValueError:

            max_power = 0

        return (
            self.port_name.text().strip(),
            self.protocol.currentText(),
            max_power,
            self.profile_combo.currentText(),
            self.device_combo.currentText(),
        )