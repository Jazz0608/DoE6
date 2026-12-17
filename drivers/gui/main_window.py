from pathlib import Path
import sys
import yaml

from PyQt6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
    QFileDialog,
    QMainWindow,
    QAbstractItemView,
)

from PyQt6.QtCore import QThread

from drivers.gui.port_dialog import PortDialog

from drivers.gui.allocation_editor import AllocationEditor
from drivers.scenario_generator import generate_scenarios

from drivers.gui.power_profile_manager import (
    PowerProfileManager,
)

from core.repository import PowerProfileRepository

from core.services.execution_service import (
    ExecutionService,
)

from drivers.gui.device_binding_dialog import (
    DeviceBindingDialog,
)

from drivers.gui.execution_progress_dialog import (
    ExecutionProgressDialog,
    ExecutionWorker,
)

from drivers.gui.device_status_dialog import (
    DeviceStatusDialog,
)



class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.execution_service = (
            ExecutionService()
        )

        self.ports = []
        self.allocations = {}

        self.setWindowTitle("DOE6")

        c = QWidget()
        v = QVBoxLayout(c)

        v.addWidget(QLabel("Product Name"))

        self.product_name = QLineEdit()

        v.addWidget(self.product_name)

        v.addWidget(QLabel("Total Power (W)"))

        self.total_power = QLineEdit()
        self.total_power.setText("90")

        v.addWidget(self.total_power)

        self.port_list = QListWidget()

        v.addWidget(self.port_list)

        button_layout = QHBoxLayout()

        for text, func in [
            ("Add Port", self.add_port),
            ("Edit Port", self.edit_port),
            ("Delete Port", self.delete_port),
            (
                "Manage Power Profiles",
                self.manage_power_profiles,
            ),
            (
                "Manage Devices",
                self.manage_devices,
            ),
            ("🔍 Check Device Status", self.check_device_status),  # 【新增】設備狀態檢查
            ("Generate Scenarios", self.gen),
            ("Run Allocation", self.run_allocation),
            ("Run Scenario", self.run_scenario),
            ("Run All", self.run_all),
        ]:

            btn = QPushButton(text)

            btn.clicked.connect(func)

            button_layout.addWidget(btn)

        v.addLayout(button_layout)

        h = QHBoxLayout()

        # Scenario 清單 + Delete Scenario 按鈕
        scenario_panel = QVBoxLayout()
        self.scenario_list = QListWidget()
        # 設定為多選模式
        self.scenario_list.setSelectionMode(
            QAbstractItemView.SelectionMode.MultiSelection
        )
        self.scenario_list.itemSelectionChanged.connect(
            self.sc_changed
        )
        scenario_panel.addWidget(self.scenario_list)

        btn_delete_scenario = QPushButton("Delete Scenario")
        btn_delete_scenario.clicked.connect(self.delete_scenario)
        scenario_panel.addWidget(btn_delete_scenario)

        h.addLayout(scenario_panel)

        # self.alloc_editor = AllocationEditor()

        # self.alloc_editor.save_button.clicked.connect(
        #     self.save_alloc
        # )

        # h.addWidget(self.alloc_editor)

        self.alloc_editor = AllocationEditor()

        self.alloc_editor.save_button.clicked.connect(
            self.save_alloc
        )

        self.alloc_editor.delete_button.clicked.connect(
            self.delete_alloc
        )

        self.alloc_editor.allocation_selected.connect(
            self.allocation_changed
        )

        # 載入 power profile 名稱注入 AllocationEditor
        self._refresh_profile_names()

        h.addWidget(self.alloc_editor)
        
        v.addLayout(h)

        btn_save = QPushButton("Save YAML")
        btn_save.clicked.connect(self.save_yaml)
        v.addWidget(btn_save)

        btn_load = QPushButton("Load YAML")
        btn_load.clicked.connect(self.load_yaml)
        v.addWidget(btn_load)

        self.setCentralWidget(c)

        self.resize(
            1200,
            700
        )
    
    def refresh(self):

        self.port_list.clear()

        for (
            name,
            protocol,
            max_power,
            profile,
            device,
        ) in self.ports:

            self.port_list.addItem(
                f"{name} ({protocol}) "
                f"{max_power}W "
                f"[{profile}] "
                f"<{device}>"
            )

    def add_port(self):

        dlg = PortDialog(self)

        if dlg.exec():

            self.ports.append(
                dlg.get_result()
            )

            self.refresh()

    def edit_port(self):

        row = self.port_list.currentRow()

        if row < 0:
            return

        (
            name,
            protocol,
            max_power,
            profile,
            device,
        ) = self.ports[row]

        dlg = PortDialog(
            self,
            name,
            protocol,
            max_power,
            profile,
            device,
        )

        if dlg.exec():

            self.ports[row] = (
                dlg.get_result()
            )

            self.refresh()

    def delete_port(self):

        row = self.port_list.currentRow()

        if row >= 0:

            del self.ports[row]

            self.refresh()

    # def manage_power_profiles(self):

    #     self.profile_manager = (
    #         PowerProfileManager(self)
    #     )

    #     self.profile_manager.resize(
    #         550,
    #         450
    #     )

    #     geo = self.geometry()

    #     self.profile_manager.move(
    #         geo.x() + geo.width() + 10,
    #         geo.y()
    #     )

    #     self.profile_manager.show()

    def _refresh_profile_names(self) -> None:
        """從 power_profiles.yaml 讀取 profile 名稱，注入 AllocationEditor。"""
        try:
            profiles = PowerProfileRepository.load(
                "profiles/power_profiles.yaml"
            )
            names = [p["name"] for p in profiles]
        except Exception:
            names = []
        self.alloc_editor.set_profile_names(names)

    def manage_power_profiles(self):

        self.profile_manager = (
            PowerProfileManager(self)
        )

        self.profile_manager.resize(
            550,
            450
        )

        geo = self.geometry()

        self.profile_manager.move(
            geo.x() + geo.width() + 10,
            geo.y()
        )

        # PowerProfileManager 關閉後重新注入 profile 名稱
        self.profile_manager.destroyed.connect(
            self._refresh_profile_names
        )

        self.profile_manager.show()


    def manage_devices(self):

        dlg = DeviceBindingDialog(
            self
        )

        dlg.resize(
            500,
            300
        )

        dlg.exec()

    def check_device_status(self):
        """【新增】檢查所有設備的連接狀態"""
        dlg = DeviceStatusDialog(self, self.execution_service)
        dlg.exec()

    def gen(self):

        self.scenario_list.clear()

        scenarios = generate_scenarios(
            [
                name
                for (
                    name,
                    _,
                    _,
                    _,
                    _
                ) in self.ports
            ]
        )

        for scenario in scenarios:

            self.scenario_list.addItem(
                "+".join(scenario)
            )

    def delete_scenario(self):

        row = self.scenario_list.currentRow()

        if row < 0:
            return

        item = self.scenario_list.item(row)
        scenario_name = item.text()

        # 同時清除該 scenario 底下的 allocations
        if scenario_name in self.allocations:
            del self.allocations[scenario_name]

        self.scenario_list.takeItem(row)

  
    def sc_changed(self):
        """處理 Scenario 選擇變化（支持多選）"""
        
        # 獲取所有選中的 items
        selected_items = self.scenario_list.selectedItems()
        
        if not selected_items:
            # 如果沒有選中任何項，清空編輯器
            self.alloc_editor.load_allocations([])
            self.alloc_editor.load_ports([], {})
            return
        
        # 使用第一個選中的 scenario 顯示 allocations（用戶可以查看）
        first_item = selected_items[0]
        scenario_name = first_item.text()
        
        # 解析 scenario 名稱以提取埠名
        scenario_ports = []
        for port_name in scenario_name.split("+"):
            profile = ""
            for (
                p_name,
                protocol,
                max_power,
                p_profile,
                device,
            ) in self.ports:
                if p_name == port_name:
                    profile = p_profile
                    break
            scenario_ports.append(
                (
                    port_name,
                    profile,
                )
            )
        
        values = {}
        allocations = self.allocations.get(
            scenario_name,
            []
        )
        
        if allocations:
            values = allocations[0].get(
                "ports",
                {}
            )
            self.alloc_editor.load_allocations(
                allocations
            )
        else:
            self.alloc_editor.load_allocations(
                []
            )
        
        self.alloc_editor.load_ports(
            scenario_ports,
            values,
        )

    def allocation_changed(self, allocation_name):

        # 在多選模式下，使用第一個選中的 scenario
        selected_items = self.scenario_list.selectedItems()
        if not selected_items:
            return
        
        scenario = selected_items[0].text()

        allocations = self.allocations.get(
            scenario,
            []
        )

        for allocation in allocations:

            if (
                allocation.get("name")
                == allocation_name
            ):

                values = allocation.get(
                    "ports",
                    {}
                )

                scenario_ports = []

                for (
                    p_name,
                    protocol,
                    max_power,
                    p_profile,
                    device,
                ) in self.ports:

                    if p_name in values:

                        scenario_ports.append(
                            (
                                p_name,
                                p_profile,
                            )
                        )

                self.alloc_editor.load_ports(
                    scenario_ports,
                    values,
                )

                break
    
    
    def delete_alloc(self):

        # 在多選模式下，使用第一個選中的 scenario
        selected_items = self.scenario_list.selectedItems()
        if not selected_items:
            return

        scenario = selected_items[0].text()

        row = (
            self.alloc_editor
            .allocation_list
            .currentRow()
        )

        if row < 0:
            return

        del self.allocations[
            scenario
        ][row]

        self.alloc_editor.load_allocations(
            self.allocations[scenario]
        )
    
    def validate_port_power(self, alloc):
        """Check selected profile power does not exceed port max_power."""

        # port max_power lookup
        limits = {
            name: max_power
            for (name, protocol, max_power, profile, device) in self.ports
        }

        # profile power lookup
        try:
            profiles = PowerProfileRepository.load(
                "profiles/power_profiles.yaml"
            )
            profile_power = {p["name"]: float(p.get("power", 0)) for p in profiles}
        except Exception:
            profile_power = {}

        for port, value in alloc.items():
            limit = limits.get(port, 0)

            # value 是 profile 名稱
            if isinstance(value, str):
                power = profile_power.get(value, 0)
            else:
                power = float(value)

            if power > limit:
                QMessageBox.warning(
                    self,
                    "Port Power Error",
                    f"{port}={value} ({power}W) > Max={limit}W",
                )
                return False

        return True

        return True

     

    def save_alloc(self):

        # 在多選模式下，使用第一個選中的 scenario
        selected_items = self.scenario_list.selectedItems()
        if not selected_items:
            return

        item = selected_items[0]

        alloc = self.alloc_editor.get_allocations()

        if not self.validate_port_power(
            alloc
        ):
            return

        scenario = item.text()

        allocation_name = "+".join(
            str(v)
            for v in alloc.values()
        )

        allocation_entry = {
            "name": allocation_name,
            "ports": alloc,
        }

        #
        # Scenario 第一次建立
        #

        if scenario not in self.allocations:

            self.allocations[scenario] = []

        # #
        # # 同名 Allocation 覆蓋
        # #

        # replaced = False

        # for idx, existing in enumerate(
        #     self.allocations[scenario]
        # ):

        #     if (
        #         existing.get("name")
        #         == allocation_name
        #     ):

        #         self.allocations[scenario][idx] = (
        #             allocation_entry
        #         )

        #         replaced = True

        #         break

        # #
        # # 新增 Allocation
        # #

        # if not replaced:

        #     self.allocations[scenario].append(
        #         allocation_entry
        #     )
        selected_row = (
            self.alloc_editor
            .allocation_list
            .currentRow()
        )

        print(
            "selected_row =",
            selected_row
        )
        
        #
        # 有選到 Allocation
        # 視為編輯
        #

        if (
            selected_row >= 0
            and selected_row
            < len(
                self.allocations[
                    scenario
                ]
            )
        ):

            self.allocations[
                scenario
            ][selected_row] = (
                allocation_entry
            )

        #
        # 沒選到 Allocation
        # 視為新增
        #

        else:

            self.allocations[
                scenario
            ].append(
                allocation_entry
            )
        #
        # 無論新增或覆蓋
        # 都更新 Allocation List
        #

        # self.alloc_editor.load_allocations(
        #     self.allocations[scenario]
        # )

        self.alloc_editor.load_allocations(
            self.allocations[scenario]
        )

        if selected_row >= 0:

            self.alloc_editor.allocation_list.setCurrentRow(
                selected_row
            )
    
    def run_allocation(self):

        scenario_item = (
            self.scenario_list.currentItem()
        )

        allocation_item = (
            self.alloc_editor
            .allocation_list
            .currentItem()
        )

        if scenario_item is None:

            QMessageBox.warning(
                self,
                "DOE6",
                "No Scenario Selected",
            )

            return

        if allocation_item is None:

            QMessageBox.warning(
                self,
                "DOE6",
                "No Allocation Selected",
            )

            return

        scenario_name = (
            scenario_item.text()
        )

        allocation_name = (
            allocation_item.text()
        )
        
        # 【新增】捕獲 NO_LOAD 數據
        no_load_data = None
        try:
            no_load_data = self.execution_service._capture_no_load_baseline(
                ports=self.ports
            )
            self.execution_service._log.info(f"✅ NO_LOAD captured: {no_load_data.get('wt310_power', 'N/A')}W")
        except Exception as e:
            self.execution_service._log.warning(f"NO_LOAD capture failed: {e}, will use default")
            no_load_data = None

        # 建立進度視窗
        progress_dlg = ExecutionProgressDialog(self)

        # 建立背景執行緒
        worker = ExecutionWorker(
            execution_service=self.execution_service,
            ports=self.ports,
            allocations=self.allocations,
            scenario_name=scenario_name,
            allocation_name=allocation_name,
            run_all_callback=None,  # run_allocation 使用標準流程（無自訂回調）
        )
        
        # 設定 worker 給進度視窗（以便呼叫 request_stop()）
        progress_dlg.set_worker(worker)
        
        # 【新增】後台日誌轉發（使用更安全的方法）
        import logging
        import queue
        
        # 使用 queue 來確保執行緒安全
        log_queue = queue.Queue()
        
        class QtLogHandler(logging.Handler):
            """將日誌轉發到 progress_dlg 的後台日誌區（執行緒安全）。"""
            def __init__(self, log_queue):
                super().__init__()
                self.log_queue = log_queue
            
            def emit(self, record):
                try:
                    msg = self.format(record)
                    self.log_queue.put(msg)
                except Exception:
                    pass
        
        # 註冊日誌處理器
        log_handler = QtLogHandler(log_queue)
        log_handler.setFormatter(
            logging.Formatter('%(asctime)s  %(levelname)-8s  %(message)s')
        )
        
        # 將 handler 加入到 root logger
        root_logger = logging.getLogger()
        old_level = root_logger.level
        root_logger.addHandler(log_handler)
        
        # 【新增】定時器定期從 queue 拉取日誌並更新 UI
        from PyQt6.QtCore import QTimer
        
        def pull_logs():
            """從 queue 拉取日誌並推送到 progress_dlg。"""
            try:
                while True:
                    msg = log_queue.get_nowait()
                    progress_dlg.on_backend_log(msg)
            except queue.Empty:
                pass
        
        log_timer = QTimer()
        log_timer.timeout.connect(pull_logs)
        log_timer.start(100)  # 每 100ms 檢查一次
        
        thread = QThread()
        worker.moveToThread(thread)

        # 連接 signals
        thread.started.connect(worker.run)
        worker.combo_started.connect(progress_dlg.on_combo_started)
        worker.result_ready.connect(progress_dlg.on_result_ready)
        worker.error.connect(progress_dlg.on_error)
        worker.error.connect(lambda _: thread.quit())

        def on_finished(results, csv_path, xlsx_path):
            progress_dlg.on_finished()
            thread.quit()
            # 【改進】停止日誌定時器並移除日誌處理器
            log_timer.stop()
            root_logger.removeHandler(log_handler)
            root_logger.setLevel(old_level)
            self._show_execution_results(results, csv_path, xlsx_path)

        worker.finished.connect(on_finished)
        thread.finished.connect(thread.deleteLater)

        # 儲存 worker/thread 避免 GC
        self._exec_thread = thread
        self._exec_worker = worker

        thread.start()
        progress_dlg.exec()
    
    def _show_execution_results(self, results, csv_path, xlsx_path):
        """顯示執行完成的結果彈窗，只列出失敗項目。"""

        errors = []
        for result in results:
            if result.get("error"):
                errors.append(
                    f"✗ {result['port']} "
                    f"{result['pdo_voltage']}V: "
                    f"{result['error']}"
                )
            elif result.get("chroma_voltage") is None and result.get("kt002_voltage") is not None:
                errors.append(
                    f"✗ {result['port']} "
                    f"{result['pdo_voltage']}V: Chroma no data"
                )

        total = len(results)
        fail = len(errors)
        ok = total - fail

        message = f"完成 {ok}/{total}  失敗 {fail}/{total}\n"

        if errors:
            message += "\n失敗項目：\n"
            message += "\n".join(errors)
        else:
            message += "\n所有量測點成功 ✓"

        if csv_path:
            message += f"\n\nCSV:   {csv_path}"
        if xlsx_path:
            message += f"\nExcel: {xlsx_path}"

        QMessageBox.information(
            self,
            "Execution Finished",
            message,
        )

    def run_scenario(self):
        """執行選中 scenarios 底下所有 allocations，結果合併成一份報告。
        
        支持多選 scenarios，將按順序執行每個 scenario 的所有 allocations。
        """

        # 獲取所有選中的 scenarios
        selected_items = self.scenario_list.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "DOE6", "No Scenario Selected")
            return

        # 蒐集所有選中 scenarios 的 allocations
        all_jobs = []  # list of (scenario_name, allocation)
        for item in selected_items:
            scenario_name = item.text()
            alloc_list = self.allocations.get(scenario_name, [])
            
            if not alloc_list:
                QMessageBox.warning(
                    self, "DOE6",
                    f"No allocations defined for {scenario_name}"
                )
                continue
            
            for allocation in alloc_list:
                all_jobs.append((scenario_name, allocation))
        
        if not all_jobs:
            QMessageBox.warning(self, "DOE6", "No allocations to execute")
            return

        # 【改進】使用 Device Manager 中設定的負載模式
        load_mode = self.execution_service.load_mode
        self.execution_service._log.info(f"Using load mode: {load_mode}")
        
        # 【新增】捕獲 NO_LOAD 數據（run_scenario 層級）
        no_load_data = None
        try:
            no_load_data = self.execution_service._capture_no_load_baseline(
                ports=self.ports
            )
            self.execution_service._log.info(f"✅ NO_LOAD captured: {no_load_data.get('wt310_power', 'N/A')}W")
        except Exception as e:
            self.execution_service._log.warning(f"NO_LOAD capture failed: {e}")
            no_load_data = None

        # 建立進度視窗
        progress_dlg = ExecutionProgressDialog(self)

        all_alloc_results = []  # list of (scenario_name, alloc_name, results)
        errors = []
        total_jobs = len(all_jobs)

        def run_all_selected():
            # 【改進】失敗重試機制
            MAX_RETRIES = 2
            
            import logging
            logger = logging.getLogger(__name__)
            
            for job_idx, (scenario_name, allocation) in enumerate(all_jobs):
                allocation_name = allocation.get("name", "")
                combo_str = f"[{scenario_name}] {allocation_name}"
                
                # 【改進】每個 allocation 開始前進行深度硬體清理
                if job_idx > 0:
                    logger.info(f"🔧 Deep cleanup between allocations (10s)...")
                    import time
                    time.sleep(10.0)  # allocation 之間等待 10 秒讓硬體完全恢復
                
                success = False
                last_error = None
                
                # 【改進】重試迴圈
                for attempt in range(MAX_RETRIES + 1):
                    try:
                        if attempt > 0:
                            logger.info(f"🔄 RETRY {attempt}/{MAX_RETRIES}: {combo_str}")
                            import time
                            time.sleep(2.0)  # 重試前等待 2 秒
                        
                        results, _, _ = self.execution_service.execute_by_name(
                            ports=self.ports,
                            allocations=self.allocations,
                            scenario_name=scenario_name,
                            allocation_name=allocation_name,
                            progress_callback=worker._on_progress,
                            provided_no_load_data=no_load_data,  # 【改進】傳遞 NO_LOAD
                            load_mode=load_mode,  # 【改進】使用 Device Manager 的設定
                        )
                        all_alloc_results.append((scenario_name, allocation_name, results))
                        success = True
                        logger.info(f"✅ SUCCESS: {combo_str}")
                        break  # 成功則跳出重試迴圈
                        
                    except Exception as exc:
                        last_error = exc
                        if attempt < MAX_RETRIES:
                            worker.error.emit(f"{combo_str}: Attempt {attempt+1} failed: {exc}")
                        else:
                            # 最後一次失敗
                            errors.append(f"{combo_str}: {exc}")
                            worker.error.emit(f"❌ FAILED after {MAX_RETRIES+1} attempts: {exc}")
                
                # 【改進】若全部重試都失敗，記錄失敗結果
                if not success and last_error:
                    error_result = {
                        "scenario": scenario_name,
                        "allocation": allocation_name,
                        "port": "ERROR",
                        "device": "N/A",
                        "profile": "N/A",
                        "pdo_voltage": 0,
                        "pdo_current": 0,
                        "load_pct": 0,
                        "kt002_voltage": 0,
                        "chroma_voltage": 0,
                        "chroma_current": 0,
                        "chroma_power": 0,
                        "wt310_power": 0,
                        "wt310_pf": 0,
                        "error": str(last_error),
                    }
                    all_alloc_results.append((scenario_name, allocation_name, [error_result]))

            # 【改進】統一報告：所有 scenario 在同一個 sheet 內
            from core.services.report_exporter import export_excel, export_csv
            from pathlib import Path
            import datetime
            
            xlsx_path = None
            csv_path = None
            try:
                # CSV：合併所有結果，添加 scenario 欄位
                all_results_flat = []
                for scenario_name_i, allocation_name_i, results_i in all_alloc_results:
                    for r in results_i:
                        # 添加 scenario 資訊到每筆記錄
                        r_copy = dict(r)
                        r_copy["scenario"] = scenario_name_i
                        r_copy["allocation"] = allocation_name_i
                        all_results_flat.append(r_copy)
                
                # 使用第一個 scenario 的名稱作為報告名稱
                primary_scenario = all_jobs[0][0] if all_jobs else "MultiScenario"
                
                csv_path = export_csv(
                    all_results_flat, 
                    primary_scenario,
                    "+".join(a for _, a, _ in all_alloc_results)
                )
                
                # Excel：所有 scenario 的結果，按 scenario 分組在同一 sheet 內
                # 【關鍵】：將 all_allocations 重新組織為包含 scenario 標籤的格式
                # 實際上傳遞給 export_excel 的 all_allocations 應該包含 scenario 名稱
                # 為了實現這一點，我們在每個 allocation 的名稱中加上 scenario 前綴
                
                all_allocations_with_scenario = []
                for scenario_name_i, allocation_name_i, results_i in all_alloc_results:
                    # 添加 scenario 資訊到每筆結果記錄
                    results_with_scenario = []
                    for r in results_i:
                        r_copy = dict(r)
                        r_copy["scenario"] = scenario_name_i
                        results_with_scenario.append(r_copy)
                    
                    # 標籤格式：[scenario] allocation
                    labeled_alloc_name = f"[{scenario_name_i}] {allocation_name_i}"
                    all_allocations_with_scenario.append((labeled_alloc_name, results_with_scenario))
                
                # 傳遞給 export_excel
                if all_alloc_results:
                    xlsx_path = export_excel(
                        results=all_alloc_results[0][2],
                        scenario_name=primary_scenario,
                        allocation_name="AllScenarios",
                        all_allocations=all_allocations_with_scenario,
                    )
            except Exception as exc:
                errors.append(f"Report export failed: {exc}")
                worker.error.emit(f"Report export failed: {exc}")

            # 合併 flat results 用於顯示
            all_results_flat = [r for _, _, rs in all_alloc_results for r in rs]
            worker.finished.emit(all_results_flat, csv_path, xlsx_path)

        from drivers.gui.execution_progress_dialog import ExecutionWorker
        
        # 使用第一個 job 的名稱初始化 worker
        first_scenario, first_alloc = all_jobs[0]
        worker = ExecutionWorker(
            execution_service=self.execution_service,
            ports=self.ports,
            allocations=self.allocations,
            scenario_name=first_scenario,
            allocation_name=first_alloc.get("name", ""),
        )
        
        # 設定 worker 給進度視窗（以便呼叫 request_stop()）
        progress_dlg.set_worker(worker)
        
        # 【新增】後台日誌轉發（使用更安全的方法）
        import logging
        import queue
        
        # 使用 queue 來確保執行緒安全
        log_queue = queue.Queue()
        
        class QtLogHandler(logging.Handler):
            """將日誌轉發到 progress_dlg 的後台日誌區（執行緒安全）。"""
            def __init__(self, log_queue):
                super().__init__()
                self.log_queue = log_queue
            
            def emit(self, record):
                try:
                    msg = self.format(record)
                    self.log_queue.put(msg)
                except Exception:
                    pass
        
        # 註冊日誌處理器
        log_handler = QtLogHandler(log_queue)
        log_handler.setFormatter(
            logging.Formatter('%(asctime)s  %(levelname)-8s  %(message)s')
        )
        
        # 將 handler 加入到 root logger
        root_logger = logging.getLogger()
        old_level = root_logger.level
        root_logger.addHandler(log_handler)
        
        # 【新增】定時器定期從 queue 拉取日誌並更新 UI
        from PyQt6.QtCore import QTimer
        
        def pull_logs():
            """從 queue 拉取日誌並推送到 progress_dlg。"""
            try:
                while True:
                    msg = log_queue.get_nowait()
                    progress_dlg.on_backend_log(msg)
            except queue.Empty:
                pass
        
        log_timer = QTimer()
        log_timer.timeout.connect(pull_logs)
        log_timer.start(100)  # 每 100ms 檢查一次
        
        thread = QThread()
        worker.moveToThread(thread)

        # 覆寫 worker.run 為自定義的多 scenario 版本
        import types
        worker.run = types.MethodType(lambda self: run_all_selected(), worker)

        # 連接 signals
        thread.started.connect(worker.run)
        worker.combo_started.connect(progress_dlg.on_combo_started)
        worker.result_ready.connect(progress_dlg.on_result_ready)
        worker.error.connect(progress_dlg.on_error)
        worker.error.connect(lambda _: thread.quit())

        def on_finished(results, csv_path, xlsx_path):
            progress_dlg.on_finished()
            thread.quit()
            # 【改進】停止日誌定時器並移除日誌處理器
            log_timer.stop()
            root_logger.removeHandler(log_handler)
            root_logger.setLevel(old_level)
            self._show_execution_results(results, csv_path, xlsx_path)

        worker.finished.connect(on_finished)
        thread.finished.connect(thread.deleteLater)

        self._exec_thread = thread
        self._exec_worker = worker

        thread.start()
        progress_dlg.exec()

    def run_all(self):

        if not self.allocations:
            QMessageBox.warning(
                self,
                "DOE6",
                "No allocations defined.",
            )
            return

        # 建立進度視窗
        progress_dlg = ExecutionProgressDialog(self)

        # 蒐集所有 scenario + allocation 組合
        all_jobs = []  # list of (scenario_name, allocation)
        for scenario_name, alloc_list in self.allocations.items():
            for allocation in alloc_list:
                all_jobs.append((scenario_name, allocation))

        total_jobs = len(all_jobs)
        all_alloc_results = []  # list of (alloc_name, results)

        # 建立背景執行緒
        from PyQt6.QtCore import QThread
        import logging
        import queue
        thread = QThread(self)
        
        # 【重要】定義 run_all_jobs 函數（將作為回調傳給 worker）
        def run_all_jobs_callback():
            try:
                all_results_collected = []  # 收集所有執行結果
                
                # 【改進】使用 execution_service 的 logger，而不是本地 logger
                # 這樣 GUI 的日誌才會寫到執行日誌檔案中
                logger = self.execution_service._log
                
                # 【改進】在所有 job 開始前，先抓取一次 NO_LOAD 數據（新方法）
                logger.info("=" * 60)
                logger.info("🔄 Pre-capturing NO_LOAD baseline (once)...")
                logger.info("=" * 60)
                no_load_data = None
                try:
                    no_load_data = self.execution_service._capture_no_load_baseline(
                        ports=self.ports
                    )
                    logger.info(f"✅ NO_LOAD captured: {no_load_data.get('wt310_power', 'N/A')}W")
                except Exception as e:
                    logger.warning(f"NO_LOAD capture failed: {e}, will use default")
                    no_load_data = {
                        "port":          "NO_LOAD",
                        "device":        "N/A",
                        "profile":       "Baseline",
                        "pdo_voltage":   0,
                        "pdo_current":   0,
                        "kt002_voltage": 0,
                        "chroma_voltage": 0,
                        "chroma_current": 0,
                        "load_pct":      0,
                        "wt310_power":   0.0,
                        "wt310_pf":      0.0,
                        "error":         None,
                    }
                
                for job_idx, (scenario_name, allocation) in enumerate(all_jobs):
                    # 【改進】檢查 stop flag
                    if worker._stop_requested:
                        logger.info("🛑 Stop requested by user, aborting...")
                        break
                    
                    allocation_name = allocation.get("name", "")
                    combo_str = f"[{scenario_name}] {allocation_name}"
                    
                    # 【改進】每個 allocation 開始前進行深度硬體清理
                    if job_idx > 0:
                        logger.info(f"🔧 Deep cleanup between jobs (10s)...")
                        import time
                        time.sleep(10.0)
                    
                    success = False
                    last_error = None
                    
                    # 【改進】重試迴圈
                    MAX_RETRIES = 2
                    for attempt in range(MAX_RETRIES + 1):
                        # 【改進】在重試迴圈中也檢查 stop
                        if worker._stop_requested:
                            logger.info("🛑 Stop requested during retry, aborting...")
                            break
                        
                        try:
                            if attempt > 0:
                                logger.info(f"🔄 RETRY {attempt}/{MAX_RETRIES}: {combo_str}")
                                import time
                                time.sleep(2.0)
                            
                            # 【改進】使用預設的 load_mode（無需傳遞）
                            results, _, _ = self.execution_service.execute_by_name(
                                ports=self.ports,
                                allocations=self.allocations,
                                scenario_name=scenario_name,
                                allocation_name=allocation_name,
                                progress_callback=worker._on_progress,
                                provided_no_load_data=no_load_data,  # 【新增】傳遞預先抓取的 NO_LOAD
                                # 【修復】不傳遞 load_mode，使用預設值
                            )
                            all_results_collected.append((scenario_name, allocation_name, results))
                            success = True
                            logger.info(f"✅ SUCCESS: {combo_str}")
                            break
                            
                        except Exception as exc:
                            last_error = exc
                            if attempt < MAX_RETRIES:
                                logger.warning(f"{combo_str}: Attempt {attempt+1} failed: {exc}")
                            else:
                                logger.error(f"❌ FAILED after {MAX_RETRIES+1} attempts: {exc}")
                    
                    # 若全部失敗，記錄錯誤記錄
                    if not success and last_error:
                        error_result = {
                            "scenario": scenario_name,
                            "allocation": allocation_name,
                            "port": "ERROR",
                            "device": "N/A",
                            "profile": "N/A",
                            "pdo_voltage": 0,
                            "pdo_current": 0,
                            "load_pct": 0,
                            "kt002_voltage": 0,
                            "chroma_voltage": 0,
                            "chroma_current": 0,
                            "chroma_power": 0,
                            "wt310_power": 0,
                            "wt310_pf": 0,
                            "error": str(last_error),
                        }
                        all_results_collected.append((scenario_name, allocation_name, [error_result]))
                
                # 【關鍵修復】所有 job 完成後才發出 finished 信號和生成報告
                from core.services.report_exporter import export_excel, export_csv
                
                csv_path = None
                xlsx_path = None
                
                try:
                    # CSV：合併所有結果，添加 scenario 和 allocation 欄位
                    all_results_flat = []
                    for scenario_name_i, allocation_name_i, results_i in all_results_collected:
                        for r in results_i:
                            r_copy = dict(r)
                            # 【修復】scenario 和 allocation 應該來自各自的記錄，不是全局合併
                            r_copy["scenario"] = scenario_name_i
                            r_copy["allocation"] = allocation_name_i
                            all_results_flat.append(r_copy)
                    
                    # 【改進】生成 CSV 時不用拼接所有 allocations
                    # 因為每條記錄都有自己的 allocation 欄位
                    primary_scenario = all_jobs[0][0] if all_jobs else "AllScenarios"
                    
                    # 【修復】allocation_name 應該是簡短的標識符，而非全部組合
                    # 使用 "AllScenarios" 或 "MultiRun" 作為標識符
                    csv_path = export_csv(
                        all_results_flat, 
                        primary_scenario,
                        "AllScenarios"  # 【修復】不再拼接所有 allocations
                    )
                    logger.info(f"✅ CSV report: {csv_path}")
                    
                    # Excel：所有 scenario 在同一 sheet 內疊加
                    all_allocations_with_scenario = []
                    for scenario_name_i, allocation_name_i, results_i in all_results_collected:
                        results_with_scenario = []
                        for r in results_i:
                            r_copy = dict(r)
                            r_copy["scenario"] = scenario_name_i
                            results_with_scenario.append(r_copy)
                        
                        labeled_alloc_name = f"[{scenario_name_i}] {allocation_name_i}"
                        all_allocations_with_scenario.append((labeled_alloc_name, results_with_scenario))
                    
                    # 生成 Excel
                    if all_results_collected:
                        xlsx_path = export_excel(
                            results=all_results_collected[0][2],
                            scenario_name=primary_scenario,
                            allocation_name="AllScenarios",
                            all_allocations=all_allocations_with_scenario,
                        )
                        logger.info(f"✅ Excel report: {xlsx_path}")
                        
                except Exception as exc:
                    logger.error(f"Report export failed: {exc}")
                
                # ✅ 【關鍵】所有 job 和報告生成都完成後，才發出 finished 信號（只發一次）
                # 【改進】將 all_results_collected (tuple 列表) 保持原樣，讓 on_finished 處理
                worker.finished.emit(all_results_collected, csv_path, xlsx_path)
                
            except Exception as exc:
                # 【新增】捕獲所有未預期的異常
                logger = self.execution_service._log
                logger.error(f"🔴 FATAL ERROR in run_all_jobs: {exc}")
                import traceback
                logger.error(traceback.format_exc())
                worker.error.emit(f"Run All failed: {exc}")

        # 【改進】使用新的 run_all_callback 參數
        worker = ExecutionWorker(
            execution_service=self.execution_service,
            ports=self.ports,
            allocations=self.allocations,
            scenario_name="ALL",
            allocation_name="ALL",
            run_all_callback=run_all_jobs_callback,  # 【新增】傳遞回調
        )

        # 【新增】設定 worker 給進度視窗（以便呼叫 request_stop()）
        progress_dlg.set_worker(worker)
        
        # 【新增】後台日誌轉發（使用更安全的方法，與 run_allocation 一致）
        # 使用 queue 來確保執行緒安全
        log_queue = queue.Queue()
        
        class QtLogHandler(logging.Handler):
            """將日誌轉發到 progress_dlg 的後台日誌區（執行緒安全）。"""
            def __init__(self, log_queue):
                super().__init__()
                self.log_queue = log_queue
            
            def emit(self, record):
                try:
                    msg = self.format(record)
                    self.log_queue.put(msg)
                except Exception:
                    pass
        
        # 註冊日誌處理器
        log_handler = QtLogHandler(log_queue)
        log_handler.setFormatter(
            logging.Formatter('%(asctime)s  %(levelname)-8s  %(message)s')
        )
        
        # 將 handler 加入到 root logger
        root_logger = logging.getLogger()
        old_level = root_logger.level
        root_logger.addHandler(log_handler)
        
        # 【新增】定時器定期從 queue 拉取日誌並更新 UI
        from PyQt6.QtCore import QTimer
        
        def pull_logs():
            """從 queue 拉取日誌並推送到 progress_dlg。"""
            try:
                while True:
                    msg = log_queue.get_nowait()
                    progress_dlg.on_backend_log(msg)
            except queue.Empty:
                pass
        
        log_timer = QTimer()
        log_timer.timeout.connect(pull_logs)
        log_timer.start(100)  # 每 100ms 檢查一次

        worker.moveToThread(thread)

        thread.started.connect(worker.run)
        worker.combo_started.connect(progress_dlg.on_combo_started)
        worker.result_ready.connect(progress_dlg.on_result_ready)
        worker.error.connect(progress_dlg.on_error)
        worker.error.connect(lambda _: thread.quit())

        def on_finished(results, csv_path, xlsx_path):
            progress_dlg.on_finished()
            thread.quit()
            # 【改進】停止日誌定時器並移除日誌處理器
            log_timer.stop()
            root_logger.removeHandler(log_handler)
            root_logger.setLevel(old_level)
            # 【修復】Run All 完成後顯示最終結果
            # 【改進】處理 results 是 tuple 列表的情況（來自 run_all）
            if results and isinstance(results[0], tuple):
                # Run All 的情況：results 是 [(scenario, allocation, results), ...]
                msg = f"✅ All scenarios completed!\n\nCSV: {csv_path}\nExcel: {xlsx_path}"
            else:
                # Run Allocation 的情況：results 是 [result_dict, ...]
                msg = f"✅ Execution completed!\n\nCSV: {csv_path}\nExcel: {xlsx_path}"
            
            QMessageBox.information(self, "Execution Complete", msg)

        worker.finished.connect(on_finished)
        thread.finished.connect(thread.deleteLater)

        self._exec_thread = thread
        self._exec_worker = worker

        thread.start()
        progress_dlg.exec()

    def save_yaml(self):

        product_name = (
            self.product_name.text().strip()
        )

        Path("profiles").mkdir(
            exist_ok=True
        )

        data = {
            "product_name": product_name,
            "total_power": int(
                self.total_power.text()
                or 0
            ),
            "ports": [
                {
                    "port_name": name,
                    "protocol": protocol,
                    "max_power": max_power,
                    "profile": profile,
                    "device": device,
                }
                for (
                    name,
                    protocol,
                    max_power,
                    profile,
                    device,
                ) in self.ports
            ],
            "scenarios": [
                self.scenario_list
                .item(i)
                .text()
                for i in range(
                    self.scenario_list.count()
                )
            ],
            "allocations": self.allocations,
        }

        with open(
            f"profiles/{product_name}.yaml",
            "w",
            encoding="utf-8",
        ) as f:

            yaml.safe_dump(
                data,
                f,
                allow_unicode=True,
                sort_keys=False,
            )

    def load_yaml(self):

        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Load",
            "profiles",
            "*.yaml",
        )

        if not filename:
            return

        with open(
            filename,
            "r",
            encoding="utf-8",
        ) as f:

            data = yaml.safe_load(f) or {}

        self.product_name.setText(
            data.get(
                "product_name",
                ""
            )
        )

        self.total_power.setText(
            str(
                data.get(
                    "total_power",
                    0
                )
            )
        )

        self.ports = [
            (
                p["port_name"],
                p["protocol"],
                p.get(
                    "max_power",
                    0
                ),
                p.get(
                    "profile",
                    ""
                ),
                p.get(
                    "device",
                    ""
                ),
            )
            for p in data.get(
                "ports",
                []
            )
        ]

        self.refresh()

        self.scenario_list.clear()

        for scenario in data.get(
            "scenarios",
            []
        ):
            self.scenario_list.addItem(
                str(scenario)
            )

        self.allocations = data.get(
            "allocations",
            {}
        )


def run():

    app = QApplication(sys.argv)

    window = MainWindow()

    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(run())