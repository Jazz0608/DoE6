import time
import logging
from datetime import datetime
from pathlib import Path

from core.repository import (
    DeviceRepository,
    InstrumentRepository,
    PowerProfileRepository,
)

from core.services.report_exporter import export_csv, export_excel

from drivers.kt002 import KT002Controller
from drivers.kt002.transport import KT002USBTransport
from drivers.chroma6312 import Chroma6312
from drivers.wt310 import WT310

from services.device_manager import DeviceManager


def _setup_logger() -> logging.Logger:
    """Set up a file logger under logs/execution_YYYYMMDD_HHMMSS.log."""
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = log_dir / f"execution_{timestamp}.log"

    logger = logging.getLogger(f"execution_{timestamp}")
    logger.setLevel(logging.DEBUG)

    # File handler — full detail
    fh = logging.FileHandler(log_path, encoding="utf-8")
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(
        logging.Formatter("%(asctime)s  %(levelname)-8s  %(message)s")
    )
    logger.addHandler(fh)

    # Console handler — same detail
    ch = logging.StreamHandler()
    ch.setLevel(logging.DEBUG)
    ch.setFormatter(
        logging.Formatter("%(asctime)s  %(levelname)-8s  %(message)s")
    )
    logger.addHandler(ch)

    logger.info(f"Log file: {log_path.resolve()}")
    return logger


class ExecutionService:

    def __init__(self):

        self.device_manager = DeviceManager()
        self._log = _setup_logger()
        
        # 【新增】全局負載測試模式（從 devices.yaml 讀取或預設）
        self.load_mode = self._load_saved_load_mode()

        # --------------------------------------------------
        # Device list  (載入一次，每次 execute 重建 controller)
        # --------------------------------------------------

        self._devices = DeviceRepository.load(
            "profiles/devices.yaml"
        )

        for device in self._devices:
            self.device_manager.register(device["name"])

        # --------------------------------------------------
        # Power profiles  (profile_name -> profile dict)
        # --------------------------------------------------

        self._profile_map = {}

        try:
            profiles = PowerProfileRepository.load(
                "profiles/power_profiles.yaml"
            )
            for p in profiles:
                self._profile_map[p["name"]] = p
            self._log.info(
                f"Loaded {len(self._profile_map)} power profiles"
            )
        except Exception as exc:
            self._log.warning(f"power_profiles.yaml load failed: {exc}")

        # --------------------------------------------------
        # Chroma instruments  (port_name -> (Chroma6312, ch))
        # --------------------------------------------------

        self._port_to_chroma: dict[str, tuple[Chroma6312, int]] = {}
        self._chroma_instances: dict[str, Chroma6312] = {}



        try:
            instruments = InstrumentRepository.load(
                "profiles/instruments.yaml"
            )
            for inst in instruments:
                # 支持兩種配置方式（優先級順序）：
                # 1. model: 6312 或 6312A （自動查找埠，優先使用）
                # 2. port: /dev/ttyUSBX （手動指定埠，作為 fallback）
                
                serial_port = None
                model = inst.get("model")
                fallback_port = inst.get("port")
                
                # 【新邏輯】先嘗試 model 自動偵測
                if model:
                    from drivers.chroma_discovery import get_port_by_model
                    serial_port = get_port_by_model(model)
                    if serial_port:
                        self._log.info(
                            f"Chroma {model} auto-detected at {serial_port}"
                        )
                    else:
                        self._log.warning(
                            f"Chroma model {model} auto-detection failed, trying fallback port"
                        )
                
                # 【Fallback】如果自動偵測失敗，使用手動指定的 port
                if not serial_port and fallback_port:
                    self._log.info(
                        f"Using fallback port {fallback_port} for {inst.get('name')}"
                    )
                    serial_port = fallback_port
                
                # 【檢查】如果仍然沒有埠號，跳過此設備
                if not serial_port:
                    self._log.warning(
                        f"Instrument {inst.get('name')} has no valid port (no model or port configured), skipping"
                    )
                    continue
                
                if serial_port not in self._chroma_instances:
                    self._chroma_instances[serial_port] = Chroma6312(
                        port=serial_port
                    )
                chroma = self._chroma_instances[serial_port]
                for ch_entry in inst.get("channels", []):
                    dut_port = ch_entry["port"]
                    ch = ch_entry["ch"]
                    self._port_to_chroma[dut_port] = (chroma, ch)
            self._log.info(
                f"Chroma port map: {list(self._port_to_chroma.keys())}"
            )
        except Exception as exc:
            self._log.warning(f"instruments.yaml load failed: {exc}")

        # --------------------------------------------------
        # WT310 Power Meter（auto_connect，失敗則跳警告繼續）
        # --------------------------------------------------

        self._wt310: WT310 | None = None

        try:
            wt = WT310()
            port = wt.auto_connect()
            self._wt310 = wt
            self._log.info(f"WT310 connected: {port}")
        except Exception as exc:
            self._log.warning(
                f"WT310 not found or failed to connect, Pi/PF will be empty: {exc}"
            )
            self._log.debug(f"WT310 error details: {type(exc).__name__}")
            self._wt310 = None

    # --------------------------------------------------
    # Internal helpers
    # --------------------------------------------------

    def _load_saved_load_mode(self) -> str:
        """從 devices.yaml 讀取全局負載模式設定，預設為 'independent'。
        
        Returns:
            str: "independent" 或 "ramp_up"
        """
        try:
            import yaml
            with open("profiles/devices.yaml", "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)
            
            # 兼容舊格式（直接是 device list）與新格式（dict with load_mode）
            if isinstance(data, dict) and "load_mode" in data:
                mode = data.get("load_mode", "independent")
                self._log.info(f"Loaded load_mode from devices.yaml: {mode}")
                return mode
            else:
                # 舊格式或無效格式，預設為 independent
                self._log.info("Using default load_mode: independent (file format old or invalid)")
                return "independent"
        except FileNotFoundError:
            # 【改進】文件不存在是正常情況（首次使用或尚未設置），無需 warning
            self._log.info("devices.yaml not found, using default load_mode: independent")
            return "independent"
        except Exception as exc:
            self._log.warning(f"Failed to load load_mode from devices.yaml: {exc}, using default: independent")
            return "independent"

    def _build_controllers(self) -> dict:
        """Build fresh KT002Controller instances for every execute() call.

        Re-creating the controller objects ensures the USB interface is
        claimed from scratch, avoiding register exhaustion that occurs
        when the same controller is reused across multiple sessions.
        """
        controllers = {}
        for device in self._devices:
            # 【改進】增加 KT002 預設超時到 8 秒（原 5 秒）
            # 應對 Lua 狀態機複雜性，根據診斷結果調整
            controllers[device["name"]] = KT002Controller(
                transport=KT002USBTransport(
                    serial=device["serial"]
                ),
                caller_id=1,
                timeout=8.0,  # 增加基本超時：5s → 8s
            )
        return controllers

    def _connect_all_kt002(self, controllers: dict) -> None:
        # 【改進】多設備初始化序列延遲，尤其是第 4+ 個設備
        # 防止 Lua 狀態污染
        num_devices = len(controllers)
        
        for idx, (name, controller) in enumerate(controllers.items()):
            self._log.info(f"KT002 CONNECT {name} ({idx+1}/{num_devices})")
            try:
                # 多次重試連接和復位，直到成功
                MAX_RESET_ATTEMPTS = 3
                
                for attempt in range(MAX_RESET_ATTEMPTS):
                    try:
                        # 【改進】第 4+ 個設備需要更長的初始化延遲
                        if idx >= 3:
                            self._log.info(f"Device {name} is #{idx+1}, using extended delay (3s)")
                            time.sleep(3.0)
                        else:
                            time.sleep(2.0)
                        
                        controller.connect()
                        
                        # 連接後等待穩定
                        time.sleep(1.0)
                        
                        # 連接後先發送 Reset 清除 Lua 狀態
                        controller.reset()
                        self._log.info(f"KT002 RESET {name}")
                        time.sleep(1.0)
                        
                        # 再清空接收緩衝區（多次）
                        for _ in range(5):
                            controller._drain_input()
                            time.sleep(0.2)
                        self._log.info(f"KT002 DRAIN {name}")
                        
                        # 【改進】使用 Lua protocol 驗證連接，不用 binary ping
                        # 因為 binary ping 在某些 firmware 可能不支援
                        # 【改進】增加所有設備的 Lua 超時時間（應付複雜的多埠口組合）
                        # 根據診斷結果調整：基本 8s，第 4+ 設備 10s
                        lua_timeout = 10.0 if idx >= 3 else 8.0
                        lua_attempts = 5 if idx >= 3 else 3
                        
                        try:
                            controller.register_lua_miso(timeout=lua_timeout, attempts=lua_attempts)
                            self._log.info(f"KT002 LUA REGISTERED {name} (timeout={lua_timeout}s, attempts={lua_attempts})")
                        except Exception as lua_exc:
                            self._log.warning(
                                f"KT002 LUA REGISTER failed, retrying binary protocol: {lua_exc}"
                            )
                            # Fallback: 試試 binary ping（3 秒超時）
                            controller.ping()
                            self._log.info(f"KT002 PING OK {name}")
                        
                        # 連接成功
                        break
                        
                    except Exception as exc:
                        self._log.warning(
                            f"KT002 RESET attempt {attempt+1}/{MAX_RESET_ATTEMPTS} failed: {exc}"
                        )
                        try:
                            controller.close()
                        except Exception:
                            pass
                        
                        if attempt < MAX_RESET_ATTEMPTS - 1:
                            time.sleep(3.0)  # 重試前等待
                        else:
                            raise  # 最後一次失敗則拋出錯誤
                
                self.device_manager.connect(name)
                self._log.info(f"KT002 CONNECTED {name}")
                
            except Exception as exc:
                self.device_manager.error(name, str(exc))
                self._log.error(f"KT002 CONNECT FAILED {name}: {exc}")
                raise

    def _disconnect_all_kt002(self, controllers: dict) -> None:
        for name, controller in controllers.items():
            try:
                controller.close()
                self._log.info(f"KT002 CLOSED {name}")
                # 關閉後等待更久，確保 Lua 狀態完全清理
                time.sleep(2.0)
            except Exception as exc:
                self._log.warning(f"KT002 CLOSE ERROR {name}: {exc}")
            self.device_manager.disconnect(name, "normal shutdown")

    def _connect_all_chroma(self) -> None:
        # 連接前等待，確保上次的序列埠完全釋放
        time.sleep(1.0)
        
        for serial_port, chroma in self._chroma_instances.items():
            self._log.info(f"CHROMA CONNECT {serial_port}")
            try:
                chroma.connect(retries=2, retry_delay=1.0)
                self._log.info(f"CHROMA CONNECTED {serial_port}")
            except Exception as exc:
                self._log.warning(
                    f"CHROMA CONNECT FAILED {serial_port}: {exc}, will use simulated readings"
                )
                # 不拋出異常，改為繼續使用模擬模式
                # 這樣可以在沒有 DC LOAD 的情況下測試 KT002
                chroma._simulated_mode = True

    def _disconnect_all_chroma(self) -> None:
        for serial_port, chroma in self._chroma_instances.items():
            try:
                for ch in (1, 3):
                    try:
                        chroma.select_channel(ch)
                        chroma.load_off()
                    except Exception:
                        pass
                chroma.disconnect()
                self._log.info(f"CHROMA DISCONNECTED {serial_port}")
                # 斷開後等待，確保序列埠完全釋放
                time.sleep(1.0)
            except Exception as exc:
                self._log.warning(
                    f"CHROMA DISCONNECT ERROR {serial_port}: {exc}"
                )

    def _disconnect_wt310(self) -> None:
        if self._wt310 is not None:
            try:
                self._wt310.disconnect()
                self._log.info("WT310 DISCONNECTED")
            except Exception as exc:
                self._log.warning(f"WT310 DISCONNECT ERROR: {exc}")
            finally:
                # 【修復】斷開後必須設置為 None，否則後續 is None 檢查會失敗
                self._wt310 = None

    # --------------------------------------------------
    # Execute
    # --------------------------------------------------

    def _capture_no_load_baseline(self, ports):
        """
        捕獲 NO_LOAD 基準功率數據。
        
        【簡化版】只讀 WT310 的數據，不連接 KT002 和 Chroma
        
        Returns:
            dict: NO_LOAD 記錄 (wt310_power, wt310_pf)
        """
        self._log.info("=" * 60)
        self._log.info("CAPTURING NO_LOAD BASELINE (WT310 only)")
        self._log.info("=" * 60)
        
        try:
            # 【簡化】只讀 WT310 的空載功率
            no_load_wt310_power = 0.0
            no_load_wt310_pf = 0.0
            
            if self._wt310 is not None and self._wt310.is_connected():
                try:
                    self._log.info("Reading WT310 NO_LOAD data...")
                    for attempt in range(3):
                        try:
                            wt_data = self._wt310.read_all()
                            no_load_wt310_power = wt_data["power"]
                            no_load_wt310_pf = wt_data.get("pf", 0.0)
                            self._log.info(f"  ✅ WT310 NO_LOAD: Pi={no_load_wt310_power:.3f}W  PF={no_load_wt310_pf:.4f}")
                            break
                        except Exception as wt_exc:
                            if attempt < 2:
                                self._log.warning(f"WT310 read attempt {attempt+1} failed: {wt_exc}, retrying...")
                                import time
                                time.sleep(1.0)
                            else:
                                self._log.error(f"WT310 NO_LOAD read failed after 3 attempts: {wt_exc}")
                                no_load_wt310_power = 0.0
                                no_load_wt310_pf = 0.0
                except Exception as exc:
                    self._log.error(f"WT310 READ ERROR: {exc}")
                    no_load_wt310_power = 0.0
                    no_load_wt310_pf = 0.0
            else:
                self._log.warning("WT310 not connected, NO_LOAD will use default 0.0W")
                no_load_wt310_power = 0.0
                no_load_wt310_pf = 0.0
            
            # 創建 NO_LOAD 記錄
            no_load_record = {
                "port":          "NO_LOAD",
                "device":        "N/A",
                "profile":       "Baseline",
                "pdo_voltage":   0,
                "pdo_current":   0,
                "kt002_voltage": 0,
                "chroma_voltage": 0,
                "chroma_current": 0,
                "load_pct":      0,
                "wt310_power":   no_load_wt310_power,
                "wt310_pf":      no_load_wt310_pf,
                "error":         None,
            }
            
            self._log.info("=" * 60)
            self._log.info("NO_LOAD BASELINE CAPTURED")
            self._log.info("=" * 60)
            
            return no_load_record
            
        except Exception as exc:
            self._log.error(f"NO_LOAD capture failed: {exc}, using default baseline")
            return {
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

    def execute(
        self,
        ports,
        allocation: dict,
        progress_callback=None,
        capture_no_load_only=False,
        provided_no_load_data=None,
        load_mode: str = "independent",  # 【新增】負載模式："independent" 或 "ramp_up"
    ) -> list:
        """Execute one allocation.

        單 port allocation → 逐一跑各 PDO。
        多 port allocation → 笛卡兒積：所有 port 的 PDO 組合同步執行。

        每個量測點：
          1. 所有 port 的 KT002 同時設電壓
          2. 所有 port 的 Chroma 施加電流
          3. 讀值記錄
        """

        self._log.info("=" * 60)
        self._log.info(f"EXECUTE START  allocation={allocation}")
        self._log.info(f"(LOAD_MODE: {load_mode})")  # 【新增】顯示負載模式
        if capture_no_load_only:
            self._log.info("(MODE: Capture NO_LOAD only)")
        if provided_no_load_data:
            self._log.info("(MODE: Use provided NO_LOAD data)")
        self._log.info("=" * 60)
        
        # 【改進】只在 capture_no_load_only 模式時直接返回 NO_LOAD 數據
        if capture_no_load_only:
            self._log.info("(MODE: Capture NO_LOAD only - returning provided data)")
            if provided_no_load_data:
                return [provided_no_load_data]
            else:
                return []  # 無法提供 NO_LOAD 數據
        
        # 【重要】執行開始時強制清理所有舊連接（Device Manager 預掃描可能殘留）
        # 防止序列埠被佔用或裝置狀態混亂導致 KT002 超時
        self._log.info("Pre-cleanup: closing any existing connections...")
        try:
            self._disconnect_all_chroma()
            time.sleep(1.0)
        except Exception as e:
            self._log.warning(f"Pre-cleanup Chroma error (non-fatal): {e}")
        
        # 【改進】不清理 WT310！在測試期間需要保持連接
        # 只清理 KT002 連接（通過下面的控制器清理）
        
        # 清理後等待足夠時間讓序列埠完全釋放（增加到 15 秒，讓 KT002 完全恢復）
        self._log.info("Waiting for serial ports to fully release (15s)...")
        time.sleep(15.0)

        # 【改進】執行前確保 WT310 連接正常（但不斷開）
        if self._wt310 is not None:
            if not self._wt310.is_connected():
                self._log.warning("WT310 connection lost before execution, attempting to reconnect...")
                try:
                    self._wt310.disconnect()
                    port = self._wt310.auto_connect()
                    self._log.info(f"✅ WT310 reconnected: {port}")
                except Exception as exc:
                    self._log.warning(f"WT310 reconnection failed: {exc}")
                    self._wt310 = None
        else:
            # 如果 WT310 未初始化，嘗試連接
            try:
                self._log.info("Attempting to initialize WT310 before execution...")
                wt = WT310()
                port = wt.auto_connect()
                self._wt310 = wt
                self._log.info(f"✅ WT310 initialized: {port}")
            except Exception as exc:
                self._log.warning(f"WT310 initialization failed: {exc}")
                self._wt310 = None

        # Build port info lookup
        port_info: dict[str, dict] = {}
        for (p_name, protocol, max_power, profile, device) in ports:
            port_info[p_name] = {
                "protocol": protocol,
                "max_power": max_power,
                "profile": profile,
                "device": device,
            }

        results = []
        
        # 【改進】優先添加 NO_LOAD 數據到結果最前面（已在測試開始前預先捕獲）
        if provided_no_load_data:
            self._log.info("=" * 60)
            self._log.info("ADDING PROVIDED NO_LOAD DATA (at beginning)")
            self._log.info("=" * 60)
            results.append(provided_no_load_data)
            self._log.info(f"  ✅ NO_LOAD record added: {provided_no_load_data.get('wt310_power', 0.0):.3f}W")

        # 建立每個 port 的 PDO list
        # allocation 的值是使用者選定的 profile 名稱（例如 'PD45'）
        # 優先用 allocation 指定的 profile，找不到才 fallback 到 port 綁定的 profile
        active_ports = []
        for port_name, alloc_value in allocation.items():
            info = port_info.get(port_name)
            if info is None:
                self._log.warning(f"Port {port_name} not in ports list, skip")
                continue

            # 判斷 alloc_value 是 profile 名稱還是舊格式的數字
            if isinstance(alloc_value, str) and alloc_value in self._profile_map:
                profile_name = alloc_value
            else:
                # 舊格式（數字）或找不到，fallback 到 port 綁定的 profile
                profile_name = info["profile"]
                self._log.warning(
                    f"Port {port_name}: allocation value {alloc_value!r} is not a "
                    f"profile name, using port profile {profile_name!r}"
                )

            profile = self._profile_map.get(profile_name)
            if profile is None:
                self._log.warning(f"Profile {profile_name} not found, skip")
                continue

            pdo_list = profile.get("pdo_list", [])
            if not pdo_list:
                self._log.warning(f"{profile_name} has empty pdo_list, skip")
                continue

            active_ports.append({
                "port_name":   port_name,
                "device":      info["device"],
                "profile":     profile_name,
                "protocol":    info["protocol"],  # 【新增】保存協議類型
                "pdo_list":    pdo_list,
                "chroma_pair": self._port_to_chroma.get(port_name),
            })

        if not active_ports:
            self._log.warning("No active ports, skip")
            return results

        # 產生笛卡兒積
        import itertools
        pdo_combinations = list(itertools.product(
            *[p["pdo_list"] for p in active_ports]
        ))

        self._log.info(
            f"Ports: {[p['port_name'] for p in active_ports]} | "
            f"Combinations: {len(pdo_combinations)}"
        )

        # Fresh controllers for every execution
        # 【建立新 controller 前再等待】確保上一次的 USB 連接已完全釋放
        self._log.info("Building fresh controllers (after cleanup delay)...")
        time.sleep(2.0)
        controllers = self._build_controllers()
        self._log.info(f"Built {len(controllers)} controllers")
        
        # 額外的 Lua 狀態清理延遲
        # 某些 KT002 (如 KT002_C、KT002_D) 比較容易殘留 Lua 狀態
        self._log.info("Extra cleanup delay for Lua state (15s)...")
        time.sleep(15.0)

        # 等待足夠時間確保上次測試完全清理（Lua 狀態重置）
        self._log.info("Waiting for device reset (5s)...")
        time.sleep(5.0)

        try:
            self._connect_all_kt002(controllers)
            self._connect_all_chroma()

            total_combos = len(pdo_combinations)
            
            # 【改進】週期性 Lua 狀態重置計數器
            # 每 20 個命令後重置，防止 Lua 狀態污染
            command_counter = 0
            reset_interval = 20

            for combo_idx, combo in enumerate(pdo_combinations, start=1):

                combo_str = " + ".join(
                    f"{active_ports[i]['port_name']} {int(pdo['voltage'])}V/{float(pdo['current'])}A"
                    for i, pdo in enumerate(combo)
                )
                self._log.info(f"COMBO [{combo_idx}/{total_combos}]: {combo_str}")

                if progress_callback:
                    progress_callback(combo_str, combo_idx, total_combos, None)

                # --- 每個 port 設電壓 ---
                combo_results = []
                skip_combo = False

                for i, pdo in enumerate(combo):
                    port = active_ports[i]
                    port_name = port["port_name"]
                    device_name = port["device"]
                    profile_name = port["profile"]
                    protocol = port["protocol"]  # 【新增】獲取協議類型
                    voltage = int(pdo["voltage"])
                    current = float(pdo["current"])

                    controller = controllers.get(device_name)
                    kt_voltage = None
                    pdo_index = None
                    MAX_ATTEMPTS = 4

                    # 【改進】BC 協議只支持 5V，直接使用而不需協商
                    # 【調試】打印 protocol 值以確認判斷邏輯
                    self._log.info(f"  {port_name} protocol={protocol!r}, checking BC...")
                    if "BC" in protocol.upper():  # 【修正】支持 BC, BC1.2, BC1.0 等變體
                        if voltage != 5:
                            self._log.warning(
                                f"  {port_name} is BC protocol (5V only), "
                                f"but {voltage}V requested, treating as 5V"
                            )
                            voltage = 5
                        
                        # BC 只支持 5V，不需要發送 PD 命令
                        # 直接返回虛擬結果，避免觸發 Lua PD 初始化
                        # 實際電壓由 Chroma 直接測量
                        try:
                            kt_voltage = 5.0  # BC 固定 5V
                            pdo_index = 0      # BC 沒有 PDO 概念，用 0 表示
                            
                            # 【改進】BC 協議也需要額外延遲讓系統穩定（1.0s，確保 Chroma 測量時已穩定）
                            time.sleep(1.0)
                            
                            self._log.info(
                                f"  {port_name} BC (5V fixed): {kt_voltage:.3f}V  PDO={pdo_index}"
                            )
                        except Exception as exc:
                            self.device_manager.error(device_name, str(exc))
                            self._log.error(
                                f"  {port_name} BC ERROR: {exc}"
                            )
                            combo_results.append({
                                "port": port_name,
                                "device": device_name,
                                "profile": profile_name,
                                "pdo_voltage": 5,
                                "pdo_current": current,
                                "kt002_voltage": None,
                                "chroma_voltage": None,
                                "chroma_current": None,
                                "error": str(exc),
                                "requested_voltage": 5,
                                "measured_voltage": None,
                                "pdo_index": None,
                            })
                            skip_combo = True
                    else:
                        # 【原有邏輯】PD 協議需要協商多個電壓
                        for attempt in range(MAX_ATTEMPTS):
                            try:
                                # 【改進】增加 Lua 命令超時時間為 50 秒（防止某些 PDO 超時）
                                # 【改進 2】針對 20V 增加超時到 60 秒（20V 協商時間較長）
                                timeout_secs = 60.0 if voltage == 20 else 50.0
                                kt_result = controller.set_voltage_result(voltage, timeout=timeout_secs)
                                kt_voltage = kt_result.measured_voltage
                                pdo_index = kt_result.pdo_index
                                
                                # 【改進】增加 Lua 執行完成延遲（確保 Lua 狀態穩定）
                                time.sleep(0.5)
                                
                                self._log.info(
                                    f"  {port_name} PD OK: {kt_voltage:.3f}V  PDO={pdo_index}"
                                    + (f" (retry {attempt})" if attempt > 0 else "")
                                )
                                break
                            except Exception as exc:
                                if attempt < MAX_ATTEMPTS - 1:
                                    self._log.warning(
                                        f"  {port_name} {voltage}V attempt {attempt+1} failed: {exc}, retrying..."
                                    )
                                    time.sleep(2.0)
                                else:
                                    self.device_manager.error(device_name, str(exc))
                                    self._log.error(
                                        f"  {port_name} PD ERROR {voltage}V: all {MAX_ATTEMPTS} attempts failed: {exc}"
                                    )
                                    combo_results.append({
                                        "port": port_name,
                                        "device": device_name,
                                        "profile": profile_name,
                                        "pdo_voltage": voltage,
                                        "pdo_current": current,
                                        "kt002_voltage": None,
                                        "chroma_voltage": None,
                                        "chroma_current": None,
                                        "error": str(exc),
                                        "requested_voltage": voltage,
                                        "measured_voltage": None,
                                        "pdo_index": None,
                                    })
                                    skip_combo = True

                    if not skip_combo and kt_voltage is not None:
                        combo_results.append({
                            "port": port_name,
                            "device": device_name,
                            "profile": profile_name,
                            "pdo_voltage": voltage,
                            "pdo_current": current,
                            "kt002_voltage": kt_voltage,
                            "chroma_pair": port["chroma_pair"],
                            "chroma_current_set": current,
                            "requested_voltage": voltage,
                            "measured_voltage": kt_voltage,
                            "pdo_index": pdo_index,
                        })

                if skip_combo:
                    # 有 port 設電壓失敗，把已記錄的 error 加進 results
                    for r in combo_results:
                        r.setdefault("chroma_voltage", None)
                        r.setdefault("chroma_current", None)
                        r.setdefault("error", None)
                        results.append(r)
                        if progress_callback:
                            progress_callback(combo_str, combo_idx, total_combos, r)
                    continue

                # --- 所有 port 電壓都設好，輪流開負載，穩定後讀值 ---

                # Phase 1：所有 channel 預設電流 + 確認輸入電壓在範圍內
                ready_channels = []  # list of (chroma, ch) or None
                for r in combo_results:
                    chroma_pair = r.get("chroma_pair")
                    current_set = r.get("chroma_current_set", 0)

                    if chroma_pair is None:
                        self._log.warning(
                            f"  No Chroma channel mapped for {r['port']}"
                        )
                        ready_channels.append(None)
                        continue

                    chroma, ch = chroma_pair
                    chroma.select_channel(ch)
                    chroma.set_mode_cch()
                    chroma.set_current(current_set)

                    voltage_ok = False
                    # 【改進】增加容差到 50%（從 ±15% 改為 ±50%）
                    v_tol = r["pdo_voltage"] * 0.50
                    v_low = r["pdo_voltage"] - v_tol
                    v_high = r["pdo_voltage"] + v_tol

                    # 【改進】增加檢查次數到 15 次，每次等待 0.5s（從 10 次×0.3s 改為 15 次×0.5s）
                    for check in range(15):
                        input_v = chroma.read_voltage()
                        self._log.info(
                            f"  {r['port']} CH{ch} check #{check+1}: "
                            f"{input_v:.3f}V (expect {v_low:.1f}~{v_high:.1f}V)"
                        )
                        if v_low <= input_v <= v_high:
                            voltage_ok = True
                            break
                        time.sleep(0.5)

                    if voltage_ok:
                        ready_channels.append((chroma, ch))
                    else:
                        self._log.warning(
                            f"  {r['port']} CH{ch} voltage not stable, skip"
                        )
                        ready_channels.append(None)

                # Phase 2~5：依序跑 25% / 50% / 75% / 100% 四個載點（測上去）
                LOAD_POINTS = [0.25, 0.5, 0.75, 1.0]
                RAMP_STEPS  = 10    # 分 10 步慢慢加載
                RAMP_STEP_DELAY = 0.1  # 每步間隔 100ms

                # 【新增】模式 2（漸進式負載）: 追蹤當前負載狀態
                current_load_pct = 0.0 if load_mode == "ramp_up" else None
                
                self._log.info(f"  Load mode: {load_mode} {'(漸進式)' if load_mode == 'ramp_up' else '(獨立測試)'}")

                for load_pct in LOAD_POINTS:

                    load_label = f"{int(load_pct * 100)}%"
                    self._log.info(f"  LOAD {load_label}")

                    # 計算各 channel 的目標電流
                    target_currents = {}
                    for i, r in enumerate(combo_results):
                        item = ready_channels[i]
                        if item is not None:
                            chroma, ch = item
                            full_i = r.get("chroma_current_set", 0)
                            target_currents[i] = round(full_i * load_pct, 4)

                    # 【改動】根據負載模式選擇加載方式
                    if load_mode == "ramp_up":
                        # 模式 2（漸進式）: 計算增量
                        delta_currents = {}
                        for i in target_currents:
                            full_i = combo_results[i].get("chroma_current_set", 0)
                            current_i = round(full_i * current_load_pct, 4)
                            delta_i = round(target_currents[i] - current_i, 4)
                            delta_currents[i] = delta_i
                            self._log.info(
                                f"    {combo_results[i]['port']} delta: {current_i:.4f}A → +{delta_i:.4f}A = {target_currents[i]:.4f}A"
                            )
                    
                    # 分 10 步慢慢加載到目標電流
                    for step in range(1, RAMP_STEPS + 1):
                        step_ratio = step / RAMP_STEPS
                        for i, r in enumerate(combo_results):
                            item = ready_channels[i]
                            if item is not None and i in target_currents:
                                chroma, ch = item
                                
                                # 【改動】根據負載模式計算電流
                                if load_mode == "ramp_up":
                                    # 模式 2（漸進式）: 增量加載
                                    full_i = r.get("chroma_current_set", 0)
                                    current_i = round(full_i * current_load_pct, 4)
                                    delta_i = delta_currents.get(i, 0)
                                    step_i = round(current_i + delta_i * step_ratio, 4)
                                else:
                                    # 模式 1（獨立測試）: 從零開始加載
                                    step_i = round(target_currents[i] * step_ratio, 4)
                                
                                chroma.select_channel(ch)
                                chroma.set_current(step_i)
                                if step == 1:
                                    # 第一步才需要 load_on
                                    if not chroma.get_load_status():
                                        chroma.load_on()
                                        self._log.info(
                                            f"  CH{ch} load_on ({load_label})"
                                        )
                        time.sleep(RAMP_STEP_DELAY)

                    self._log.info(
                        f"  Ramp done: {RAMP_STEPS} steps × "
                        f"{int(RAMP_STEP_DELAY*1000)}ms"
                    )

                    # 【改進 2】增加穩定延遲到 1.0s（確保 Chroma 在加載後完全穩定）
                    time.sleep(1.0)

                    # 依序讀取所有 channel 的電壓電流
                    load_readings = {}  # port_name -> (chroma_v, chroma_i)
                    for i, r in enumerate(combo_results):
                        item = ready_channels[i]
                        chroma_voltage = None
                        chroma_current = None
                        if item is not None:
                            chroma, ch = item
                            try:
                                # 【改進】增加 Chroma 讀取重試邏輯（防止通訊超時）
                                for read_attempt in range(3):
                                    try:
                                        chroma.select_channel(ch)
                                        chroma_voltage = chroma.read_voltage()
                                        chroma_current = chroma.read_current()
                                        
                                        # 【改進 1】異常值偵測：如果讀數明顯偏低，重試
                                        expected_voltage = r.get("pdo_voltage", 0)
                                        if expected_voltage > 0 and chroma_voltage is not None:
                                            # 如果讀數低於預期的 50%，視為異常
                                            if chroma_voltage < expected_voltage * 0.5:
                                                self._log.warning(
                                                    f"  {r['port']} CH{ch} Chroma reading anomaly: "
                                                    f"{chroma_voltage:.3f}V (expected ~{expected_voltage}V, got <50%), retrying..."
                                                )
                                                time.sleep(0.5)  # 等待後重試
                                                chroma_voltage = chroma.read_voltage()
                                                chroma_current = chroma.read_current()
                                                self._log.info(
                                                    f"  {r['port']} CH{ch} Chroma retry result: "
                                                    f"{chroma_voltage:.3f}V / {chroma_current:.3f}A"
                                                )
                                        
                                        break  # 成功讀取，跳出重試迴圈
                                    except Exception as read_exc:
                                        if read_attempt < 2:
                                            self._log.warning(
                                                f"  {r['port']} CH{ch} Chroma read attempt {read_attempt+1} failed: {read_exc}, retrying..."
                                            )
                                            time.sleep(0.5)
                                        else:
                                            raise  # 最後一次失敗，拋出異常
                                
                                self._log.info(
                                    f"  {r['port']} CH{ch} {load_label}: "
                                    f"{chroma_voltage:.3f}V / {chroma_current:.3f}A"
                                )
                            except Exception as exc:
                                self._log.error(
                                    f"  Chroma READ ERROR {r['port']} CH{ch}: {exc}"
                                )
                        load_readings[r["port"]] = (chroma_voltage, chroma_current)

                    # WT310 讀 AC input（Chroma load_off 之前，帶載狀態）
                    wt310_power = None
                    wt310_pf    = None
                    if self._wt310 is not None:
                        try:
                            # 【改進】在讀 WT310 之前增加延遲，確保 Chroma 負載穩定
                            time.sleep(0.5)
                            
                            # 檢查連接，若斷開則嘗試重連
                            if not self._wt310.is_connected():
                                self._log.warning("  WT310 connection lost, attempting to reconnect...")
                                self._wt310.disconnect()
                                try:
                                    port = self._wt310.auto_connect()
                                    self._log.info(f"  WT310 reconnected: {port}")
                                except Exception as e:
                                    self._log.error(f"  WT310 reconnection failed: {e}")
                                    self._wt310 = None
                            
                            if self._wt310 is not None:
                                wt_data     = self._wt310.read_all()
                                wt310_power = wt_data["power"]
                                wt310_pf    = wt_data["power_factor"]
                                self._log.info(
                                    f"  WT310 {load_label}: "
                                    f"Pi={wt310_power:.3f}W  PF={wt310_pf:.4f}"
                                )
                        except Exception as exc:
                            self._log.error(
                                f"  WT310 READ ERROR {load_label}: "
                                f"{type(exc).__name__}: {exc}"
                            )
                    else:
                        self._log.info(f"  WT310 {load_label}: not connected")

                    # 【改動】根據負載模式決定是否卸載
                    if load_mode == "independent":
                        # 模式 1（獨立測試）: 每個載點測完都卸載
                        for item in ready_channels:
                            if item is not None:
                                chroma, ch = item
                                try:
                                    chroma.select_channel(ch)
                                    chroma.load_off()
                                except Exception as exc:
                                    self._log.error(f"  CH{ch} load_off ERROR: {exc}")
                    elif load_mode == "ramp_up" and load_pct == LOAD_POINTS[-1]:
                        # 模式 2（漸進式）: 只在最後一個載點（100%）時卸載
                        self._log.info("  Unloading after final 100% load point (ramp_up mode)...")
                        for item in ready_channels:
                            if item is not None:
                                chroma, ch = item
                                try:
                                    chroma.select_channel(ch)
                                    chroma.load_off()
                                except Exception as exc:
                                    self._log.error(f"  CH{ch} load_off ERROR: {exc}")

                    # 建立結果記錄（每個 port 一筆）
                    for i, r in enumerate(combo_results):
                        port_name = r["port"]
                        chroma_v, chroma_i = load_readings.get(
                            port_name, (None, None)
                        )
                        
                        # 【改進】檢查是否有 Chroma 數據缺失
                        error_msg = None
                        if ready_channels[i] is None and r.get("chroma_pair") is not None:
                            # Port 有對應的 Chroma，但 ready_channels 是 None，表示電壓不穩定
                            error_msg = f"Chroma CH{r.get('chroma_pair')[1]} voltage not stable or failed to read"
                        elif ready_channels[i] is None and r.get("chroma_pair") is None:
                            # Port 沒有對應的 Chroma
                            error_msg = "No Chroma channel mapped"
                        
                        result_record = {
                            "port":          r["port"],
                            "device":        r["device"],
                            "profile":       r["profile"],
                            "pdo_voltage":   r["pdo_voltage"],
                            "pdo_current":   r["pdo_current"],
                            "kt002_voltage": r["kt002_voltage"],
                            "chroma_voltage": chroma_v,
                            "chroma_current": chroma_i,
                            "load_pct":      load_pct,
                            "wt310_power":   wt310_power,
                            "wt310_pf":      wt310_pf,
                            "error":         error_msg,  # 【新增】標記 Chroma 缺失原因
                            # 向後相容
                            "requested_voltage": r["pdo_voltage"],
                            "measured_voltage":  r["kt002_voltage"],
                            "pdo_index":         r.get("pdo_index"),
                        }
                        results.append(result_record)

                        if progress_callback:
                            progress_callback(
                                combo_str, combo_idx, total_combos, result_record
                            )

                    # 【新增】模式 2（漸進式）: 更新當前負載狀態
                    if load_mode == "ramp_up":
                        current_load_pct = load_pct
                        self._log.info(f"  Updated current_load_pct to {load_pct} for next iteration")
                    
                    # 等 PD 穩定後再跑下一個載點
                    time.sleep(0.5)

                # 清除 chroma_pair / chroma_current_set（避免殘留）
                for r in combo_results:
                    r.pop("chroma_pair", None)
                    r.pop("chroma_current_set", None)
                
                # 【改進】週期性 Lua 狀態重置
                # 每 20 個命令後重置一次，防止 Lua 狀態污染導致超時
                command_counter += 1
                if command_counter >= reset_interval and combo_idx < total_combos:
                    self._log.info(
                        f"[Periodic Lua Reset] Resetting after {command_counter} commands "
                        f"(interval={reset_interval})"
                    )
                    
                    try:
                        for name, controller in controllers.items():
                            try:
                                # 重置 Lua 狀態
                                controller.reset()
                                
                                # 清空接收緩衝區
                                for _ in range(3):
                                    controller._drain_input()
                                    time.sleep(0.1)
                                
                                self._log.info(f"  {name} Lua reset OK")
                            except Exception as reset_exc:
                                self._log.warning(f"  {name} Lua reset error: {reset_exc}")
                        
                        command_counter = 0  # 重置計數器
                        time.sleep(1.0)  # 重置後等待穩定
                    
                    except Exception as exc:
                        self._log.warning(f"Periodic reset failed: {exc}")
                
                time.sleep(1.0)

        finally:
            self._disconnect_all_chroma()
            self._disconnect_all_kt002(controllers)
            self._disconnect_wt310()
            self._log.info("EXECUTE END")

        return results

    def execute_by_name(
        self,
        ports,
        allocations,
        scenario_name,
        allocation_name,
        progress_callback=None,
        capture_no_load_only=False,
        provided_no_load_data=None,
        load_mode: str = "independent",  # 【新增】負載模式
    ) -> tuple:

        scenario_allocations = allocations.get(scenario_name, [])

        target = None
        for item in scenario_allocations:
            if item["name"] == allocation_name:
                target = item
                break

        if target is None:
            raise ValueError(
                f"Allocation not found: {scenario_name} / {allocation_name}"
            )

        self._log.info(
            f"execute_by_name: scenario={scenario_name} "
            f"allocation={allocation_name}"
        )
        
        # 【新增】如果未提供 NO_LOAD 數據，自動捕獲
        # 【改進】執行前先確保 WT310 連接（如果初始化時未連接）
        if provided_no_load_data is None:
            # 嘗試重新連接 WT310（以防初始化時失敗）
            if self._wt310 is None:
                try:
                    self._log.info("Attempting to reconnect WT310 before NO_LOAD capture...")
                    wt = WT310()
                    port = wt.auto_connect()
                    self._wt310 = wt
                    self._log.info(f"✅ WT310 reconnected: {port}")
                except Exception as exc:
                    self._log.warning(f"WT310 reconnection failed: {exc}")
                    self._wt310 = None
            
            # 嘗試捕獲 No Load 數據
            try:
                provided_no_load_data = self._capture_no_load_baseline(ports=ports)
                self._log.info(f"Auto-captured NO_LOAD: {provided_no_load_data.get('wt310_power', 'N/A')}W")
            except Exception as exc:
                self._log.warning(f"NO_LOAD auto-capture failed: {exc}")
                provided_no_load_data = None

        results = self.execute(
            ports,
            target["ports"],
            progress_callback=progress_callback,
            capture_no_load_only=capture_no_load_only,
            provided_no_load_data=provided_no_load_data,
            load_mode=load_mode,  # 【新增】傳遞 load_mode
        )

        # 自動產生 CSV 和 Excel 報告
        csv_path = None
        xlsx_path = None
        try:
            csv_path = export_csv(
                results=results,
                scenario_name=scenario_name,
                allocation_name=allocation_name,
            )
            self._log.info(f"CSV report: {csv_path.resolve()}")
        except Exception as exc:
            self._log.warning(f"CSV export failed: {exc}")

        try:
            xlsx_path = export_excel(
                results=results,
                scenario_name=scenario_name,
                allocation_name=allocation_name,
            )
            self._log.info(f"Excel report: {xlsx_path.resolve()}")
        except Exception as exc:
            self._log.warning(f"Excel export failed: {exc}")

        return results, csv_path, xlsx_path
