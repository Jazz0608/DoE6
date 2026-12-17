from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QComboBox,
    QPushButton,
    QTableWidget,
    QFrame,
)

from core.repository import (
    DeviceRepository,
    InstrumentRepository,
)

from core.services.device_discovery_service import (
    DeviceDiscoveryService,
)

from drivers.kt002 import (
    KT002Controller,
)

from drivers.kt002.transport import (
    KT002USBTransport,
)

from drivers.chroma6312 import Chroma6312


# DUT port options for Chroma channel assignment - will be populated dynamically
_PORT_OPTIONS = ["(unassigned)"]


class DeviceBindingDialog(QDialog):

    def __init__(self, parent=None):

        super().__init__(parent)

        self.setWindowTitle(
            "Device Manager"
        )

        self.rows = []
        self.chroma_rows = []   # list of (instrument_dict, ch, combo)
        self.available_ports = []  # 動態從產品配置讀取的 port 名稱

        layout = QVBoxLayout(self)

        # --------------------------------------------------
        # KT002 區段
        # --------------------------------------------------

        layout.addWidget(QLabel("── KT002 ──"))

        self.scan_button = QPushButton("Scan KT002")
        layout.addWidget(self.scan_button)

        self.content_layout = QVBoxLayout()
        layout.addLayout(self.content_layout)

        self.health_table = QTableWidget()
        layout.addWidget(self.health_table)

        # --------------------------------------------------
        # Chroma 區段
        # --------------------------------------------------

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setFrameShadow(QFrame.Shadow.Sunken)
        layout.addWidget(sep)

        layout.addWidget(QLabel("── Chroma 6312 DC Load ──"))

        # 【新增】負載測試模式選擇
        load_mode_layout = QHBoxLayout()
        load_mode_label = QLabel("Load Test Mode:")
        from PyQt6.QtWidgets import QComboBox
        self.load_mode_combo = QComboBox()
        self.load_mode_combo.addItems(["Independent Mode", "Ramp-up Mode"])
        self.load_mode_combo.setCurrentText("Ramp-up Mode")  # 【改進】預設改為 Ramp-up Mode
        load_mode_layout.addWidget(load_mode_label)
        load_mode_layout.addWidget(self.load_mode_combo)
        load_mode_layout.addStretch()
        layout.addLayout(load_mode_layout)

        self.chroma_layout = QVBoxLayout()
        layout.addLayout(self.chroma_layout)

        # --------------------------------------------------
        # Save 按鈕
        # --------------------------------------------------

        self.save_button = QPushButton("Save")
        layout.addWidget(self.save_button)

        # --------------------------------------------------
        # Signals
        # --------------------------------------------------

        self.scan_button.clicked.connect(
            self.scan_devices
        )

        self.save_button.clicked.connect(
            self.save_devices
        )

        # --------------------------------------------------
        # 載入已儲存的 KT002 binding
        # --------------------------------------------------

        self.saved_devices = {}

        try:
            data = DeviceRepository.load(
                "profiles/devices.yaml"
            )

            for device in data:
                self.saved_devices[
                    device["serial"]
                ] = device["name"]

        except Exception:
            self.saved_devices = {}
        
        # 【新增】載入已儲存的 load_mode 設定
        try:
            import yaml
            with open("profiles/devices.yaml", "r", encoding="utf-8") as f:
                file_data = yaml.safe_load(f)
            
            if isinstance(file_data, dict) and "load_mode" in file_data:
                load_mode_value = file_data.get("load_mode", "independent")
                if load_mode_value == "ramp_up":
                    self.load_mode_combo.setCurrentText("Ramp-up Mode")
                else:
                    self.load_mode_combo.setCurrentText("Independent Mode")
        except Exception:
            # 文件不存在或無 load_mode，保持預設值
            pass

        # --------------------------------------------------
        # 載入已儲存的 instruments
        # --------------------------------------------------

        self.saved_instruments = []

        try:
            self.saved_instruments = InstrumentRepository.load(
                "profiles/instruments.yaml"
            )
        except Exception:
            self.saved_instruments = []

        # --------------------------------------------------
        # 從主視窗的 ports 清單讀取所有可用的 port 名稱
        # --------------------------------------------------
        self._update_available_ports()

        # --------------------------------------------------
        # Initial scan
        # --------------------------------------------------

        self.scan_devices()
        self._build_chroma_rows()

    def _update_available_ports(self):
        """從 main_window 的 ports 清單更新可用的 port 名稱。
        
        如果 main_window 未提供，則嘗試從載入的產品配置中讀取。
        """
        self.available_ports = ["(unassigned)"]
        
        # 嘗試從 parent (main_window) 的 ports 取得
        parent = self.parent()
        if parent and hasattr(parent, 'ports'):
            ports = parent.ports
            if ports:
                # ports 是 tuple list: (port_name, protocol, max_power, profile, device)
                port_names = [p[0] for p in ports]
                self.available_ports = port_names + ["(unassigned)"]
                return
        
        # 如果無法從 parent 取得，使用預設
        # （這樣設計讓新增 port 時自動生效）

    # ======================================================
    # KT002
    # ======================================================

    def clear_rows(self):

        while self.content_layout.count():

            item = self.content_layout.takeAt(0)

            if item.layout():

                row_layout = item.layout()

                while row_layout.count():

                    child = row_layout.takeAt(0)

                    if child.widget():

                        child.widget().deleteLater()

            elif item.widget():

                item.widget().deleteLater()

        self.rows = []

    def scan_devices(self):

        self.clear_rows()

        devices = (
            DeviceDiscoveryService()
            .scan()
        )

        for device in devices:

            row = QHBoxLayout()

            label = QLabel(
                f"index={device['index']} "
                f"PID={device['product_id']}\n"
                f"SN={device['serial']}"
            )

            combo = QComboBox()

            combo.addItems(
                [
                    "KT002_A",
                    "KT002_B",
                    "KT002_C",
                    "KT002_D",
                ]
            )

            saved_name = (
                self.saved_devices.get(
                    device["serial"]
                )
            )

            if saved_name:

                index = combo.findText(saved_name)

                if index >= 0:
                    combo.setCurrentIndex(index)

            identify = QPushButton("Identify")

            identify.clicked.connect(
                lambda checked=False,
                       d=device,
                       c=combo:
                    self.identify_device(
                        d["index"],
                        c.currentText()
                    )
            )

            row.addWidget(label)
            row.addWidget(combo)
            row.addWidget(identify)

            self.content_layout.addLayout(row)

            self.rows.append((device, combo))

    def identify_device(
        self,
        device_index,
        device_name,
    ):
        from PyQt6.QtWidgets import QMessageBox
        from PyQt6.QtCore import QThread, pyqtSignal, QObject
        import threading

        # 背景執行緒執行，不阻塞 GUI
        def _run():
            controller = KT002Controller(
                transport=KT002USBTransport(
                    device_index=device_index
                )
            )
            try:
                with controller:
                    try:
                        controller.send_command_result(
                            f"ID_{device_name[-1]}",
                            accept=lambda line: line.startswith("OK:ID_"),
                            timeout=10.0,
                        )
                    except Exception:
                        pass  # 回應超時靜默忽略，螢幕顯示即確認
            except Exception:
                pass  # connect 失敗也靜默，不在背景執行緒跳 QMessageBox

        t = threading.Thread(target=_run, daemon=True)
        t.start()

    # ======================================================
    # Chroma
    # ======================================================

    def _clear_chroma_rows(self):

        while self.chroma_layout.count():

            item = self.chroma_layout.takeAt(0)

            if item.layout():

                sub = item.layout()

                while sub.count():

                    child = sub.takeAt(0)

                    if child.widget():

                        child.widget().deleteLater()

            elif item.widget():

                item.widget().deleteLater()

        self.chroma_rows = []

    def _build_chroma_rows(self):
        """Build one row per channel from saved_instruments."""

        self._clear_chroma_rows()

        for instrument in self.saved_instruments:

            name = instrument.get("name", "")
            port = instrument.get("port", "")
            channels = instrument.get("channels", [])

            # Instrument header label
            header = QLabel(
                f"{name}  ({port})"
            )

            self.chroma_layout.addWidget(header)

            for ch_entry in channels:

                ch = ch_entry.get("ch", 1)
                assigned_port = ch_entry.get("port", "(unassigned)")

                row = QHBoxLayout()

                label = QLabel(f"  CH{ch}")

                combo = QComboBox()
                combo.addItems(self.available_ports)

                idx = combo.findText(assigned_port)
                if idx >= 0:
                    combo.setCurrentIndex(idx)

                identify_btn = QPushButton("Identify")

                identify_btn.clicked.connect(
                    lambda checked=False,
                           p=port,
                           c=ch:
                        self._identify_chroma(p, c)
                )

                row.addWidget(label)
                row.addWidget(combo)
                row.addWidget(identify_btn)

                self.chroma_layout.addLayout(row)

                self.chroma_rows.append(
                    (instrument, ch, combo)
                )

    def _identify_chroma(self, port: str, ch: int) -> None:
        """Connect to Chroma at *port*, select *ch*, pulse 0.1 A for 1 s."""

        load = Chroma6312(port=port)

        try:
            load.connect(retries=2, retry_delay=1.0)
            load.identify(ch)

        except Exception as exc:
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.warning(
                self,
                "Chroma Identify Error",
                f"{port} CH{ch}: {exc}",
            )

        finally:
            try:
                load.disconnect()
            except Exception:
                pass

    # ======================================================
    # Save
    # ======================================================

    def save_devices(self):

        # --- KT002 ---
        devices = []

        for (device, combo) in self.rows:

            devices.append(
                {
                    "name": combo.currentText(),
                    "serial": device["serial"],
                }
            )

        # 【改進】只在有新掃描設備時才更新 devices
        # 否則保留現有配置，只更新 load_mode
        if devices:
            # 有新掃描設備，使用新的
            devices_to_save = devices
        else:
            # 沒有新掃描，保持現有設備（從 saved_devices 重建）
            devices_to_save = []
            for serial, name in self.saved_devices.items():
                devices_to_save.append({
                    "name": name,
                    "serial": serial,
                })
        
        # 保存 load_mode 設定
        load_mode = self.load_mode_combo.currentText()
        if load_mode == "Independent Mode":
            load_mode_value = "independent"
        else:
            load_mode_value = "ramp_up"
        
        # 寫入 devices.yaml，添加 load_mode 欄位
        import yaml
        from pathlib import Path
        devices_data = {
            "load_mode": load_mode_value,
            "devices": devices_to_save
        }
        
        Path("profiles").mkdir(parents=True, exist_ok=True)
        with open("profiles/devices.yaml", "w", encoding="utf-8") as f:
            yaml.dump(devices_data, f, allow_unicode=True)

        # --- Chroma ---
        # Rebuild instruments list from combo selections
        instruments_map: dict[str, dict] = {}

        for (instrument, ch, combo) in self.chroma_rows:

            inst_name = instrument["name"]

            if inst_name not in instruments_map:
                instruments_map[inst_name] = {
                    "name": instrument["name"],
                    "type": instrument.get("type", "chroma6312"),
                    "port": instrument["port"],
                    "channels": [],
                }

            instruments_map[inst_name]["channels"].append(
                {
                    "ch": ch,
                    "port": combo.currentText(),
                }
            )

        InstrumentRepository.save(
            "profiles/instruments.yaml",
            list(instruments_map.values()),
        )

        self.accept()
