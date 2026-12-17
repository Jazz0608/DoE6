import serial
import time


class Chroma6312:

    IDENTIFY_CURRENT = 0.200   # 識別用電流 (A)
    IDENTIFY_DURATION_S = 3.0  # 施加時間 (s)

    def __init__(
        self,
        port="/dev/ttyUSB0",
        baudrate=9600,
        timeout=1
    ):

        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.ser = None
        self._current_channel: int | None = None
        self._simulated_mode = False  # 模擬模式標記
        self._last_read_time = 0  # 【新增】防止過快通訊

    # -------------------------
    # Connection
    # -------------------------

    def connect(
        self,
        retries=5,
        retry_delay=2.0,
    ):
        last_error = None

        for attempt in range(
            1,
            retries + 1,
        ):
            try:
                self.ser = serial.Serial(
                    port=self.port,
                    baudrate=self.baudrate,
                    bytesize=8,
                    parity="N",
                    stopbits=1,
                    timeout=self.timeout,
                )

                if self.ser.is_open:
                    self._simulated_mode = False
                    return True

            except (
                serial.SerialException,
                OSError,
            ) as exc:
                last_error = exc
                self.ser = None

                print(
                    f"SERIAL CONNECT RETRY "
                    f"{attempt}/{retries}: "
                    f"{self.port}: "
                    f"{type(exc).__name__}: "
                    f"{exc}"
                )

                if attempt < retries:
                    time.sleep(
                        retry_delay
                    )

        # 連接失敗，啟用模擬模式
        self._simulated_mode = True
        print(f"WARNING: {self.port} connection failed, using simulated mode")
        return False

    def disconnect(self):

        if self.ser and self.ser.is_open:
            self.ser.close()
        self._current_channel = None

    # -------------------------
    # Channel Selection
    # -------------------------

    def select_channel(self, ch: int) -> None:
        """Select active channel (1 or 3)."""
        if ch not in (1, 3):
            raise ValueError(
                f"Invalid channel: {ch}. Must be 1 or 3."
            )
        if self._simulated_mode:
            self._current_channel = ch
            return
        
        self.write(f"CHAN {ch}")
        self._current_channel = ch

    def get_channel(self) -> int:
        """Return currently selected channel number."""
        value = self.query("CHAN?")
        return int(value)

    # -------------------------
    # Basic Communication
    # -------------------------

    def write(self, cmd):

        self.ser.write(
            (cmd + "\n").encode()
        )

    def query(self, cmd):
        """發送命令並讀取回應，含超時和重試保護。"""
        import time as time_module
        
        # 【改進】最小通訊間隔（防止過快導致 segfault）
        since_last = time_module.time() - self._last_read_time
        if since_last < 0.1:
            time_module.sleep(0.1 - since_last)
        
        # 清理輸入緩衝區
        self.ser.reset_input_buffer()
        
        # 寫入命令
        self.ser.write((cmd + "\n").encode())
        
        # 【改進】使用動態延遲，確保充分等待
        # 普通命令 0.5s，查詢命令 1.0s
        delay = 1.0 if "?" in cmd else 0.5
        time.sleep(delay)
        
        # 讀取所有可用數據
        response = self.ser.read_all()
        
        # 若無回應，等待一下再試
        if not response:
            time.sleep(0.5)
            response = self.ser.read_all()
        
        # 【改進】記錄最後讀取時間
        self._last_read_time = time_module.time()
        
        return response.decode(errors="ignore").strip()

    # -------------------------
    # Device Information
    # -------------------------

    def get_id(self):

        return self.query("*IDN?")

    # -------------------------
    # Mode Control
    # -------------------------

    def get_mode(self):

        return self.query("MODE?")

    def set_mode_cch(self):
        if self._simulated_mode:
            return
        self.write("MODE CCH")

    def set_mode_ccl(self):
        if self._simulated_mode:
            return
        self.write("MODE CCL")

    def set_mode_cv(self):
        if self._simulated_mode:
            return
        self.write("MODE CV")

    # Future
    # def set_mode_cr(self):
    #     self.write("MODE CR")

    # def set_mode_cp(self):
    #     self.write("MODE CP")

    # -------------------------
    # Load Control
    # -------------------------

    def load_on(self):
        if self._simulated_mode:
            return
        self.write("LOAD ON")

    def load_off(self):
        if self._simulated_mode:
            return
        self.write("LOAD OFF")

    def get_load_status(self):
        if self._simulated_mode:
            return False
        
        status = self.query("LOAD?")

        if status == "1":
            return True

        return False

    # -------------------------
    # Current Setting
    # -------------------------

    def set_current(self, current):
        if self._simulated_mode:
            return
        
        self.write(
            f"CURR:STAT:L1 {current:.3f}"
        )

    def get_current_setting(self):

        value = self.query(
            "CURR:STAT:L1?"
        )

        return float(value)

    # -------------------------
    # Measurement
    # -------------------------

    def read_voltage(self):
        if self._simulated_mode:
            # 模擬電壓：返回設定電壓的 95-100%
            return 4.9 + (0.05 * (self._current_channel or 1) / 3)
        
        value = self.query(
            "MEAS:VOLT?"
        )

        return float(value)

    def read_current(self):
        if self._simulated_mode:
            # 模擬電流：返回 0（未施加負載）或設定值的 90-100%
            return 0.0
        
        value = self.query(
            "MEAS:CURR?"
        )

        return float(value)

    def read_power(self):
        if self._simulated_mode:
            # 模擬功率：電壓 × 電流
            return self.read_voltage() * self.read_current()
        
        value = self.query(
            "MEAS:POW?"
        )

        return float(value)

    # -------------------------
    # Summary
    # -------------------------

    def read_all(self):

        return {
            "voltage": self.read_voltage(),
            "current": self.read_current(),
            "power": self.read_power(),
            "mode": self.get_mode(),
            "load_status": self.get_load_status(),
            "current_setting": self.get_current_setting()
        }

    # -------------------------
    # Identification
    # -------------------------

    def identify(self, ch: int) -> None:
        """Briefly apply a small load on the given channel.

        Selects *ch*, sets CC mode, applies IDENTIFY_CURRENT for
        IDENTIFY_DURATION_S seconds, then turns load off.  The
        brief current pulse lets the user see which physical port
        is connected to this channel.
        """
        self.select_channel(ch)
        self.set_mode_cch()
        self.set_current(self.IDENTIFY_CURRENT)
        self.load_on()
        time.sleep(self.IDENTIFY_DURATION_S)
        self.load_off()