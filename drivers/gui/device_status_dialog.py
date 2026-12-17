"""設備連接狀態檢查視窗"""

from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTextEdit,
    QTabWidget,
    QWidget,
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QObject
from PyQt6.QtGui import QFont, QColor, QTextCharFormat
from PyQt6.QtGui import QTextCursor


class DeviceStatusChecker(QObject):
    """在后台线程检查设备状态"""
    
    # 信号：发送检查结果
    kt002_ready = pyqtSignal(str)
    chroma_ready = pyqtSignal(str)
    wt310_ready = pyqtSignal(str)
    finished = pyqtSignal()
    
    def __init__(self, execution_service):
        super().__init__()
        self.execution_service = execution_service
    
    def check_all(self):
        """检查所有设备"""
        self.kt002_ready.emit(self._check_kt002())
        self.chroma_ready.emit(self._check_chroma())
        self.wt310_ready.emit(self._check_wt310())
        self.finished.emit()
    
    def _check_kt002(self):
        """检查 KT002 设备"""
        status_text = "🔍 Checking KT002 Devices...\n"
        status_text += "=" * 65 + "\n\n"

        if not self.execution_service:
            status_text += "❌ ExecutionService not available\n"
            return status_text

        try:
            devices = self.execution_service._devices
            if not devices:
                status_text += "❌ No devices configured\n"
            else:
                for i, device in enumerate(devices, 1):
                    status_text += f"Device #{i}: {device.get('name', 'N/A')}\n"
                    status_text += f"  Serial: {device.get('serial', 'N/A')}\n"
                    
                    try:
                        from drivers.kt002 import KT002USBTransport, KT002Controller
                        transport = KT002USBTransport(serial=device.get('serial'))
                        controller = KT002Controller(transport=transport, caller_id=1)
                        
                        try:
                            controller.connect()
                            controller.ping()
                            status_text += f"  Status: ✅ CONNECTED (ping OK)\n"
                            controller.close()
                        except Exception as e:
                            status_text += f"  Status: ⚠️  DETECTED (but ping failed)\n"
                            status_text += f"  Error: {str(e)[:60]}\n"
                    except Exception as e:
                        status_text += f"  Status: ❌ NOT FOUND\n"
                        status_text += f"  Error: {str(e)[:60]}\n"
                    
                    status_text += "\n"

        except Exception as e:
            status_text += f"❌ Error: {e}\n"

        return status_text
    
    def _check_chroma(self):
        """检查 Chroma 设备"""
        status_text = "🔍 Checking Chroma DC Load...\n"
        status_text += "=" * 65 + "\n\n"

        if not self.execution_service:
            status_text += "❌ ExecutionService not available\n"
            return status_text

        try:
            chroma_instances = self.execution_service._chroma_instances
            port_map = self.execution_service._port_to_chroma
            
            if not chroma_instances:
                status_text += "❌ No Chroma devices configured\n"
            else:
                for i, (port, chroma) in enumerate(chroma_instances.items(), 1):
                    status_text += f"Chroma #{i}: {port}\n"
                    status_text += f"  Channel Mapping:\n"
                    
                    for mapped_port, (ch_obj, ch_num) in port_map.items():
                        if ch_obj == chroma:
                            status_text += f"    - CH{ch_num} → {mapped_port}\n"
                    
                    try:
                        chroma.connect(retries=1)
                        idn = chroma.query("*IDN?")
                        status_text += f"  Status: ✅ CONNECTED\n"
                        status_text += f"  IDN: {idn[:50] if idn else 'N/A'}\n"
                        chroma.disconnect()
                    except Exception as e:
                        status_text += f"  Status: ❌ CONNECTION FAILED\n"
                        status_text += f"  Error: {str(e)[:60]}\n"
                    
                    status_text += "\n"

        except Exception as e:
            status_text += f"❌ Error: {e}\n"

        return status_text
    
    def _check_wt310(self):
        """檢查 WT310 設備"""
        status_text = "🔍 Checking WT310 Power Meter...\n"
        status_text += "=" * 65 + "\n\n"

        if not self.execution_service:
            status_text += "❌ ExecutionService not available\n"
            return status_text

        try:
            wt310 = self.execution_service._wt310
            
            if wt310 is None:
                status_text += "❌ WT310 not initialized during startup\n"
                status_text += "   嘗試自動偵測中...\n\n"
                
                # 嘗試自動偵測
                try:
                    from drivers.wt310 import WT310
                    wt310_new = WT310()
                    port = wt310_new.auto_connect()
                    
                    status_text += f"Status: ✅ DETECTED & AUTO-CONNECTED\n"
                    status_text += f"Port: {port}\n"
                    
                    try:
                        idn = wt310_new.query("*IDN?")
                        status_text += f"IDN: {idn[:60] if idn else 'N/A'}\n"
                        
                        # 嘗試讀取數據
                        try:
                            data = wt310_new.read_all()
                            status_text += f"\nCurrent Reading:\n"
                            status_text += f"  Voltage: {data.get('voltage', 'N/A')} V\n"
                            status_text += f"  Current: {data.get('current', 'N/A')} A\n"
                            status_text += f"  Power: {data.get('power', 'N/A')} W\n"
                            status_text += f"  Power Factor: {data.get('power_factor', 'N/A')}\n"
                        except Exception as e:
                            status_text += f"⚠️  Could not read data: {str(e)[:50]}\n"
                    except Exception as e:
                        status_text += f"Query failed: {str(e)[:50]}\n"
                    
                    wt310_new.disconnect()
                    
                except Exception as e:
                    status_text += f"Status: ❌ NOT FOUND\n"
                    status_text += f"Error: {str(e)[:70]}\n"
            else:
                status_text += "Device: Yokogawa WT310\n"
                status_text += f"Status: ✅ ALREADY CONNECTED\n"
                
                try:
                    idn = wt310.query("*IDN?")
                    status_text += f"IDN: {idn[:60] if idn else 'N/A'}\n"
                    
                    try:
                        data = wt310.read_all()
                        status_text += f"\nCurrent Reading:\n"
                        status_text += f"  Voltage: {data.get('voltage', 'N/A')} V\n"
                        status_text += f"  Current: {data.get('current', 'N/A')} A\n"
                        status_text += f"  Power: {data.get('power', 'N/A')} W\n"
                        status_text += f"  Power Factor: {data.get('power_factor', 'N/A')}\n"
                    except Exception as e:
                        status_text += f"⚠️  Could not read data: {str(e)[:50]}\n"
                except Exception as e:
                    status_text += f"Status: ❌ CONNECTION FAILED\n"
                    status_text += f"Error: {str(e)[:60]}\n"

        except Exception as e:
            status_text += f"❌ Error: {e}\n"

        return status_text


class DeviceStatusDialog(QDialog):
    """顯示所有設備的連接狀態"""

    def __init__(self, parent=None, execution_service=None):
        super().__init__(parent)
        self.setWindowTitle("Device Connection Status")
        self.setMinimumWidth(750)
        self.setMinimumHeight(550)
        self.execution_service = execution_service

        layout = QVBoxLayout(self)

        # 標題
        title = QLabel("🔍 Device Connection Status")
        title_font = QFont()
        title_font.setPointSize(12)
        title_font.setBold(True)
        title.setFont(title_font)
        layout.addWidget(title)

        # 狀態標籤（會動態更新）
        self.status_label = QLabel("⏳ Checking devices... Please wait...")
        status_font = QFont()
        status_font.setPointSize(10)
        status_font.setBold(True)
        self.status_label.setFont(status_font)
        self.status_label.setStyleSheet("color: #FF9800;")  # 橙色
        layout.addWidget(self.status_label)

        # 標籤卡（Tab）
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        # KT002 標籤
        self.kt002_text = QTextEdit()
        self.kt002_text.setReadOnly(True)
        mono_font = QFont()
        mono_font.setFamily("Monospace")
        mono_font.setPointSize(9)
        self.kt002_text.setFont(mono_font)
        self.kt002_text.setText("⏳ Checking KT002 devices...")
        self.tabs.addTab(self.kt002_text, "KT002 Devices")

        # Chroma 標籤
        self.chroma_text = QTextEdit()
        self.chroma_text.setReadOnly(True)
        self.chroma_text.setFont(mono_font)
        self.chroma_text.setText("⏳ Checking Chroma devices...")
        self.tabs.addTab(self.chroma_text, "Chroma DC Load")

        # WT310 標籤
        self.wt310_text = QTextEdit()
        self.wt310_text.setReadOnly(True)
        self.wt310_text.setFont(mono_font)
        self.wt310_text.setText("⏳ Checking WT310...")
        self.tabs.addTab(self.wt310_text, "WT310 Power Meter")

        # 按鈕列
        button_layout = QHBoxLayout()
        
        self.refresh_btn = QPushButton("🔄 Refresh Status")
        self.refresh_btn.clicked.connect(self._start_check)
        button_layout.addWidget(self.refresh_btn)

        button_layout.addStretch()

        self.close_btn = QPushButton("Close")
        self.close_btn.clicked.connect(self.accept)
        button_layout.addWidget(self.close_btn)

        layout.addLayout(button_layout)

        # 後台檢查線程
        self.checker_thread = None
        self.checker = None

        # 初始化顯示
        self._start_check()

    def _start_check(self):
        """啟動後台檢查"""
        # 禁用按钮
        self.refresh_btn.setEnabled(False)
        self.status_label.setText("⏳ Checking devices... Please wait...")
        self.status_label.setStyleSheet("color: #FF9800;")  # 橙色
        
        # 重置文本
        self.kt002_text.setText("⏳ Checking KT002 devices...")
        self.chroma_text.setText("⏳ Checking Chroma devices...")
        self.wt310_text.setText("⏳ Checking WT310...")

        # 建立後台線程
        self.checker_thread = QThread()
        self.checker = DeviceStatusChecker(self.execution_service)
        self.checker.moveToThread(self.checker_thread)

        # 連接信號
        self.checker_thread.started.connect(self.checker.check_all)
        self.checker.kt002_ready.connect(self._on_kt002_ready)
        self.checker.chroma_ready.connect(self._on_chroma_ready)
        self.checker.wt310_ready.connect(self._on_wt310_ready)
        self.checker.finished.connect(self._on_check_finished)
        self.checker_thread.finished.connect(self.checker_thread.deleteLater)

        # 啟動線程
        self.checker_thread.start()

    def _on_kt002_ready(self, text):
        """KT002 檢查完成"""
        self.kt002_text.setText(text)

    def _on_chroma_ready(self, text):
        """Chroma 檢查完成"""
        self.chroma_text.setText(text)

    def _on_wt310_ready(self, text):
        """WT310 檢查完成"""
        self.wt310_text.setText(text)

    def _on_check_finished(self):
        """所有檢查完成"""
        # 重新啟用按鈕
        self.refresh_btn.setEnabled(True)
        self.status_label.setText("✅ Check completed!")
        self.status_label.setStyleSheet("color: #4CAF50;")  # 綠色
        
        # 停止線程
        if self.checker_thread:
            self.checker_thread.quit()
            self.checker_thread.wait()
