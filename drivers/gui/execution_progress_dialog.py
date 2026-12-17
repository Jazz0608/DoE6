"""執行進度視窗 — 在背景執行緒跑測試時即時顯示進度。"""

from PyQt6.QtCore import QThread, pyqtSignal, QObject, Qt
from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QTextEdit,
    QPushButton,
    QSplitter,
)
from PyQt6.QtGui import QFont


class ExecutionWorker(QObject):
    """在背景執行緒執行 execute_by_name()，透過 signal 回報進度。"""

    # 開始一個新的 combo
    combo_started = pyqtSignal(str, int, int)  # combo_str, current, total

    # 一個量測點完成
    result_ready = pyqtSignal(str)  # 顯示用的文字

    # 全部完成
    finished = pyqtSignal(list, object, object)  # results, csv_path, xlsx_path

    # 發生錯誤
    error = pyqtSignal(str)

    def __init__(
        self,
        execution_service,
        ports,
        allocations,
        scenario_name,
        allocation_name,
        run_all_callback=None,  # 【新增】允許自訂執行邏輯
    ):
        super().__init__()
        self._service = execution_service
        self._ports = ports
        self._allocations = allocations
        self._scenario_name = scenario_name
        self._allocation_name = allocation_name
        self._stop_requested = False
        self._run_all_callback = run_all_callback  # 【新增】保存自訂回調

    def request_stop(self):
        """請求停止執行。"""
        self._stop_requested = True

    def run(self):
        try:
            # 【改進】若有自訂回調（run all 的情況），直接使用它
            if self._run_all_callback is not None:
                self._run_all_callback()
            else:
                # 【標準】單一 allocation 的情況
                results, csv_path, xlsx_path = self._service.execute_by_name(
                    ports=self._ports,
                    allocations=self._allocations,
                    scenario_name=self._scenario_name,
                    allocation_name=self._allocation_name,
                    progress_callback=self._on_progress,
                )
                if not self._stop_requested:
                    self.finished.emit(results, csv_path, xlsx_path)
                else:
                    # 用戶停止請求：不視為錯誤，發送完成 signal（結果為空）
                    self.finished.emit([], None, None)
        except RuntimeError as exc:
            # 【改進】Stop requested 不視為錯誤
            if "Stop requested" in str(exc):
                self.finished.emit([], None, None)
            else:
                self.error.emit(str(exc))
        except Exception as exc:
            import traceback
            self.error.emit(f"{exc}\n{traceback.format_exc()}")

    def _on_progress(self, combo_str: str, current: int, total: int, result: dict | None):
        if self._stop_requested:
            raise RuntimeError("Stop requested")
        
        self.combo_started.emit(combo_str, current, total)
        if result is not None:
            port = result.get("port", "")
            pdo_v = result.get("pdo_voltage", "")
            pdo_i = result.get("pdo_current", "")
            kt_v = result.get("kt002_voltage")
            ch_v = result.get("chroma_voltage")
            ch_i = result.get("chroma_current")
            err = result.get("error")

            if err:
                line = f"  ✗ {port} {pdo_v}V ERROR: {err}"
            elif kt_v is not None:
                chroma_str = ""
                if ch_v is not None:
                    chroma_str = f" | Chroma {ch_v:.3f}V {ch_i:.3f}A"
                line = f"  ✓ {port} {pdo_v}V/{pdo_i}A → KT002 {kt_v:.3f}V{chroma_str}"
            else:
                line = f"  - {port} {pdo_v}V (no data)"

            self.result_ready.emit(line)


class ExecutionProgressDialog(QDialog):
    """進度視窗，顯示目前組合、進度條、即時 log（上下分割）。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Testing...")
        self.setMinimumWidth(700)
        self.setMinimumHeight(600)
        
        self._worker = None
        self._thread = None  # 【新增】持有執行緒參考
        self._was_stopped = False

        layout = QVBoxLayout(self)

        # 目前組合
        self.combo_label = QLabel("Preparing...")
        font = QFont()
        font.setPointSize(11)
        font.setBold(True)
        self.combo_label.setFont(font)
        layout.addWidget(self.combo_label)

        # 進度條
        progress_row = QHBoxLayout()
        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setValue(0)
        self.progress_count = QLabel("0 / 0")
        progress_row.addWidget(self.progress_bar)
        progress_row.addWidget(self.progress_count)
        layout.addLayout(progress_row)

        # 【改進】分割窗口：上方為測試結果，下方為實時日誌（可拉動調整）
        splitter = QSplitter(Qt.Orientation.Vertical)
        splitter.setHandleWidth(5)  # 拉動條寬度
        
        # 上方：測試結果 log
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setFont(QFont("Monospace", 9))
        self.log_text.setPlaceholderText("測試結果會顯示在這裡...")
        splitter.addWidget(self.log_text)
        
        # 下方：實時日誌同步（來自主視窗的後台日誌）
        log_container = QVBoxLayout()
        log_container.setContentsMargins(0, 0, 0, 0)
        
        log_label = QLabel("🔄 Backend Log (from main window):")
        log_label_font = QFont()
        log_label_font.setPointSize(9)
        log_label_font.setBold(True)
        log_label.setFont(log_label_font)
        log_container.addWidget(log_label)
        
        self.backend_log = QTextEdit()
        self.backend_log.setReadOnly(True)
        # 【改進】下方視窗字體大小改為 9（與上方一致）
        self.backend_log.setFont(QFont("Monospace", 9))
        # 【改進】移除 setMaximumHeight，讓它可以自由調整大小
        self.backend_log.setPlaceholderText("後台日誌會同步顯示...")
        log_container.addWidget(self.backend_log)
        
        # 建立 container widget 以容納下方日誌區
        from PyQt6.QtWidgets import QWidget
        log_widget = QWidget()
        log_widget.setLayout(log_container)
        splitter.addWidget(log_widget)
        
        # 【改進】設定分割比例 (上方佔 60%，下方佔 40%)
        splitter.setStretchFactor(0, 6)
        splitter.setStretchFactor(1, 4)
        # 【改進】允許拉動調整
        splitter.setCollapsible(0, False)  # 上方不能完全收起
        splitter.setCollapsible(1, False)  # 下方不能完全收起
        
        layout.addWidget(splitter)

        # 按鈕列
        button_row = QHBoxLayout()
        
        # 停止按鈕（測試中可按）
        self.stop_btn = QPushButton("Stop")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self._on_stop_clicked)
        button_row.addWidget(self.stop_btn)
        
        button_row.addStretch()
        
        # 關閉按鈕（測試完成後才能按）
        self.close_btn = QPushButton("Close")
        self.close_btn.setEnabled(False)
        self.close_btn.clicked.connect(self.accept)
        button_row.addWidget(self.close_btn)
        
        layout.addLayout(button_row)

    def set_worker(self, worker):
        """設定背景執行緒 worker，以便呼叫 request_stop()。"""
        self._worker = worker

    def _on_stop_clicked(self):
        """使用者點擊停止按鈕。"""
        if self._worker:
            self._worker.request_stop()
        self._was_stopped = True
        self.stop_btn.setEnabled(False)
        self.log_text.append("\n⏹ Stop requested... (等待目前量測完成)")

    def on_combo_started(self, combo_str: str, current: int, total: int):
        self.combo_label.setText(f"[{current}/{total}]  {combo_str}")
        self.progress_bar.setMaximum(total)
        self.progress_bar.setValue(current - 1)
        self.progress_count.setText(f"{current} / {total}")
        self.log_text.append(f"\n▶ {combo_str}")
        
        # 【改進】自動滾動到最底部
        scrollbar = self.log_text.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
        
        # 測試開始時啟用 Stop 按鈕
        self.stop_btn.setEnabled(True)

    def on_result_ready(self, line: str):
        self.log_text.append(line)
        # 【改進】自動滾動到最底部
        scrollbar = self.log_text.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def on_backend_log(self, log_line: str):
        """【新增】接收來自後台的日誌行。"""
        try:
            # 簡單追加（QTextEdit.append 是執行緒安全的）
            self.backend_log.append(log_line)
            
            # 自動滾動到最底部
            scrollbar = self.backend_log.verticalScrollBar()
            scrollbar.setValue(scrollbar.maximum())
        except Exception:
            pass  # 忽略任何異常

    def on_finished(self):
        # 【改進】判斷是否是用戶停止（結果為空）
        if hasattr(self, '_was_stopped') and self._was_stopped:
            self.combo_label.setText("⏹  Execution Stopped")
        else:
            self.combo_label.setText("✅  Execution Finished")
        self.progress_bar.setValue(self.progress_bar.maximum())
        self.stop_btn.setEnabled(False)
        self.close_btn.setEnabled(True)

    def on_error(self, msg: str):
        self.combo_label.setText("❌  Execution Error")
        self.log_text.append(f"\nERROR: {msg}")
        self.stop_btn.setEnabled(False)
        self.close_btn.setEnabled(True)

    def closeEvent(self, event):
        """使用者點擊右上 x 時的行為。"""
        if self.stop_btn.isEnabled():
            # 測試中：詢問是否要停止
            from PyQt6.QtWidgets import QMessageBox
            reply = QMessageBox.question(
                self,
                "Stop Execution?",
                "測試執行中，確定要停止嗎？\n\n"
                "點 Yes 停止 / 點 No 繼續",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.Yes:
                self._on_stop_clicked()
                event.accept()
            else:
                event.ignore()
        else:
            # 測試完成：直接關閉
            event.accept()
