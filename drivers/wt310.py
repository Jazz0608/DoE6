"""WT310 Power Meter driver.

支援兩種連接方式：
  - USB TMC：/dev/usbtmc*（Linux USB 測量儀器核心驅動）
  - RS-232：/dev/ttyUSB*（USB 轉串口）

使用 auto_connect() 自動偵測，或指定 interface 和 port 手動連接。
"""

import os
import glob
import time


class WT310:

    def __init__(self):
        self._interface = None  # "usbtmc" or "rs232"
        self._port = None
        self.fd  = None         # usbtmc file descriptor
        self.ser = None         # serial.Serial instance

    # ------------------------------------------------------------------
    # Connection
    # ------------------------------------------------------------------

    def connect_usbtmc(self, device: str = "/dev/usbtmc0") -> None:
        """Connect via USB TMC."""
        self.fd = os.open(device, os.O_RDWR)
        self._interface = "usbtmc"
        self._port = device

    def connect_rs232(
        self,
        port: str,
        baudrate: int = 9600,
        timeout: float = 2.0,
    ) -> None:
        """Connect via RS-232 (USB-to-serial adapter)."""
        import serial
        self.ser = serial.Serial(
            port=port,
            baudrate=baudrate,
            bytesize=8,
            parity="N",
            stopbits=1,
            timeout=timeout,
        )
        self._interface = "rs232"
        self._port = port

    def auto_connect(self) -> str:
        """Auto-detect and connect to WT310.

        Detection order:
          1. USB TMC (/dev/usbtmc*)
          2. RS-232  (/dev/ttyUSB*)

        Returns the connected port string, raises RuntimeError if not found.
        """

        # --- 1. USB TMC ---
        usbtmc_devices = sorted(glob.glob("/dev/usbtmc*"))
        for dev in usbtmc_devices:
            try:
                self.connect_usbtmc(dev)
                idn = self.get_id()
                if "WT310" in idn or "WT300" in idn or "Yokogawa" in idn:
                    return dev
                # 不是 WT310，斷開再試下一個
                self.disconnect()
            except Exception:
                self.disconnect()

        # --- 2. RS-232 ---
        rs232_devices = sorted(glob.glob("/dev/ttyUSB*"))
        for dev in rs232_devices:
            try:
                self.connect_rs232(dev)
                idn = self.get_id()
                if "WT310" in idn or "WT300" in idn or "Yokogawa" in idn:
                    return dev
                self.disconnect()
            except Exception:
                self.disconnect()

        raise RuntimeError(
            "WT310 not found. "
            "Checked USB TMC: "
            f"{usbtmc_devices or 'none'}, "
            f"RS-232: {rs232_devices or 'none'}"
        )

    def disconnect(self) -> None:
        if self.fd is not None:
            try:
                os.close(self.fd)
            except Exception:
                pass
            self.fd = None

        if self.ser is not None:
            try:
                self.ser.close()
            except Exception:
                pass
            self.ser = None

        self._interface = None

    # ------------------------------------------------------------------
    # Communication
    # ------------------------------------------------------------------

    def write(self, cmd: str) -> None:
        if self._interface == "usbtmc":
            os.write(self.fd, f"{cmd}\n".encode())
        elif self._interface == "rs232":
            self.ser.reset_input_buffer()
            self.ser.write(f"{cmd}\n".encode())
        else:
            raise RuntimeError("WT310 not connected")

    def is_connected(self) -> bool:
        """檢查 WT310 是否仍連接"""
        if self._interface is None:
            return False
        
        try:
            if self._interface == "usbtmc":
                # 嘗試簡單的 query 測試連接
                os.write(self.fd, b"*OPC?\n")
                data = os.read(self.fd, 32)
                return len(data) > 0
            elif self._interface == "rs232":
                if self.ser is None or not self.ser.is_open:
                    return False
                self.ser.reset_input_buffer()
                self.ser.write(b"*OPC?\n")
                time.sleep(0.05)
                data = self.ser.read_all()
                return len(data) > 0
        except Exception:
            return False
        
        return False

    def query(self, cmd: str) -> str:
        if self._interface == "usbtmc":
            os.write(self.fd, f"{cmd}\n".encode())
            data = os.read(self.fd, 1024)
            return data.decode().strip()
        elif self._interface == "rs232":
            self.ser.reset_input_buffer()
            self.ser.write(f"{cmd}\n".encode())
            time.sleep(0.1)
            data = self.ser.read_all()
            return data.decode(errors="ignore").strip()
        else:
            raise RuntimeError("WT310 not connected")

    # ------------------------------------------------------------------
    # Instrument commands
    # ------------------------------------------------------------------

    def get_id(self) -> str:
        return self.query("*IDN?")

    def read_raw(self) -> str:
        return self.query(":NUMERIC:NORMAL:VALUE?")

    def read_all(self) -> dict:
        raw = self.query(":NUMERIC:NORMAL:VALUE?")
        values = [float(v) for v in raw.split(",")]
        return {
            "voltage":        values[0],
            "current":        values[1],
            "power":          values[2],
            "apparent_power": values[3],
            "reactive_power": values[4],
            "power_factor":   values[5],
            "frequency":      values[7],
        }

    def read_voltage(self) -> float:
        return self.read_all()["voltage"]

    def read_current(self) -> float:
        return self.read_all()["current"]

    def read_power(self) -> float:
        return self.read_all()["power"]

    def read_power_factor(self) -> float:
        return self.read_all()["power_factor"]

    # ------------------------------------------------------------------
    # Context manager
    # ------------------------------------------------------------------

    def __enter__(self) -> "WT310":
        self.auto_connect()
        return self

    def __exit__(self, *_) -> None:
        self.disconnect()
