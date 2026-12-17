"""High-level controller for the POWER-Z KT002 direct-USB driver.

Phase 3 integrates the Lua MISO parser and exposes structured high-level
results while preserving the verified Phase 1 and Phase 2 APIs.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable, Iterator

import usb.core

from drivers.kt002.constants import (
    KT002_ALLOWED_FIXED_VOLTAGES,
    KT002_USB_EP_IN,
    KT002_USB_EP_OUT,
    KT002_USB_INTERFACE,
    KT002_USB_PIDS,
    KT002_USB_READ_SIZE,
    KT002_USB_VID,
    SHIZUKU_FRAME_END,
    SHIZUKU_FRAME_START,
    SHIZUKU_LUA_MOSI_ACK_HEADER,
    SHIZUKU_MAX_PAYLOAD_SIZE,
    SHIZUKU_PING_REPLY_HEADER,
    SHIZUKU_REQUEST_LUA_MOSI,
    SHIZUKU_REQUEST_MARKER,
    SHIZUKU_REQUEST_PING,
    SHIZUKU_REQUEST_RESET,
)
from drivers.kt002.exceptions import KT002TimeoutError, KT002USBError
from drivers.kt002.models import (
    KT002CommandResult,
    KT002PDOResult,
    KT002Reply,
)
from drivers.kt002.parser import parse_lua_result, raise_for_lua_error
from drivers.kt002.protocol import extract_frames, pack_lua_mosi, pack_request
from drivers.kt002.transport import KT002USBTransport


class KT002Controller:
    """Direct-USB controller for a POWER-Z KT002.

    Phase 1 methods return protocol acknowledgements. Phase 2 methods ending in
    ``_wait_result`` return the matching Lua MISO text line. Phase 3 methods
    ending in ``_result`` return structured models and raise typed exceptions.
    """

    VID = KT002_USB_VID
    VALID_PIDS = KT002_USB_PIDS
    INTERFACE = KT002_USB_INTERFACE
    EP_OUT = KT002_USB_EP_OUT
    EP_IN = KT002_USB_EP_IN
    READ_SIZE = KT002_USB_READ_SIZE

    FRAME_START = SHIZUKU_FRAME_START
    FRAME_END = SHIZUKU_FRAME_END
    MAX_PAYLOAD = SHIZUKU_MAX_PAYLOAD_SIZE

    REQUEST_MARKER = SHIZUKU_REQUEST_MARKER
    REQUEST_RESET = SHIZUKU_REQUEST_RESET
    REQUEST_PING = SHIZUKU_REQUEST_PING
    REQUEST_LUA_MOSI = SHIZUKU_REQUEST_LUA_MOSI
    PING_REPLY_HEADER = SHIZUKU_PING_REPLY_HEADER
    LUA_MOSI_ACK_HEADER = SHIZUKU_LUA_MOSI_ACK_HEADER
    ALLOWED_VOLTAGES = KT002_ALLOWED_FIXED_VOLTAGES

    LUA_PUTCHAR_SETUP_REQUEST = 0x10
    LUA_PUTCHAR_CALLER_ID = 1
    LUA_PUTCHAR_SETUP_ACK = 0x80010003
    LUA_TEXT_REPORT_TYPE = 0x10

    def __init__(
        self,
        *,
        timeout: float = 3.0,
        caller_id: int = 0,
        auto_connect: bool = False,
        transport: KT002USBTransport | None = None,
    ) -> None:
        if timeout <= 0:
            raise ValueError("timeout must be greater than zero")
        if not 0 <= caller_id <= 0xFFFF:
            raise ValueError("caller_id must be within 0..65535")

        self.timeout = float(timeout)
        self.caller_id = caller_id
        self._transport = KT002USBTransport() if transport is None else transport
        self._rx_buffer = bytearray()
        self._lock = threading.RLock()
        self._lua_miso_registered = False

        if auto_connect:
            self.connect()

    @property
    def connected(self) -> bool:
        return self._transport.connected

    @property
    def pid(self) -> int | None:
        return self._transport.pid

    @property
    def transport(self) -> KT002USBTransport:
        return self._transport

    @property
    def lua_miso_registered(self) -> bool:
        return self._lua_miso_registered

    def _pack_request(self, request_type: int, arguments: bytes = b"") -> bytes:
        return pack_request(
            caller_id=self.caller_id,
            request_type=request_type,
            arguments=arguments,
        )

    def _pack_lua_mosi(self, content: bytes) -> bytes:
        return pack_lua_mosi(content=content, caller_id=self.caller_id)

    def connect(self) -> "KT002Controller":
        with self._lock:
            self._transport.connect()
            self._rx_buffer.clear()

            self._lua_miso_registered = False

            # 呼叫 Reset 清除 KT002 韌體狀態
            # C# ShizukuProtocol.dll 在每次連接後都會這樣做
            try:
                self.reset()
            except Exception:
                pass

            return self

    def close(self) -> None:
        with self._lock:
            self._transport.close()
            self._rx_buffer.clear()

            self._lua_miso_registered = False


    def __enter__(self) -> "KT002Controller":
        return self.connect()

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.close()

    def _require_connected(self) -> None:
        if not self.connected:
            raise KT002USBError("KT002 is not connected")

    def _drain_input(self) -> None:
        self._require_connected()
        self._rx_buffer.clear()
        self._transport.drain_input()

    def _extract_frames(self) -> list[KT002Reply]:
        return extract_frames(self._rx_buffer)

    def _read_frames_until(self, deadline: float) -> Iterator[KT002Reply]:
        while time.monotonic() < deadline:
            remaining_ms = max(1, int((deadline - time.monotonic()) * 1000))
            try:
                chunk = self._transport.read(
                    timeout_ms=min(250, remaining_ms),
                )
                self._rx_buffer.extend(chunk)
            except usb.core.USBTimeoutError:
                continue

            yield from self._extract_frames()

    def _write_and_wait_ack(
        self,
        packet: bytes,
        *,
        expected_header: int,
        timeout: float | None = None,
    ) -> KT002Reply:
        """Write a request and wait for the exact expected ACK Header."""

        self._require_connected()
        effective_timeout = self.timeout if timeout is None else float(timeout)
        if effective_timeout <= 0:
            raise ValueError("timeout must be greater than zero")
        if not isinstance(expected_header, int):
            raise TypeError("expected_header must be an integer")
        if not 0 <= expected_header <= 0xFFFFFFFF:
            raise ValueError("expected_header must be within 0..0xFFFFFFFF")

        self._transport.write(packet)
        deadline = time.monotonic() + effective_timeout

        for reply in self._read_frames_until(deadline):

            print(
                f"RX HEADER = 0x{reply.header:08X}, "
                f"caller_id={reply.caller_id}, "
                f"type={reply.message_type}, "
                f"raw={reply.raw.hex()}"
            )

            if reply.header == expected_header:
                return reply

        raise KT002TimeoutError(
            "expected KT002 acknowledgement "
            f"0x{expected_header:08X} was not received before timeout"
        )

    @classmethod
    def decode_lua_miso_text(cls, reply: KT002Reply) -> str | None:
        """Decode one Lua text Report.

        KT002 delivers Lua text via two frame types:
          - type=0x10 (Lua putchar channel, registered via LUA_PUTCHAR_SETUP_REQUEST)
          - type=0x00 (tcp.write() channel, delivered without registration)

        Both are valid sources for Lua MISO result lines.  The payload layout
        is the same: 4-byte header followed by UTF-8 text.
        """

        if reply.message_type not in (cls.LUA_TEXT_REPORT_TYPE, 0x00, 0x0A):
            return None
        if len(reply.payload) < 4:
            return None
        text = reply.payload[4:].decode("utf-8", errors="replace")
        # type=0x00 frames sometimes contain internal debug lines (e.g. "RX: PD_5V")
        # mixed in with the actual result.  Return the full text; the caller
        # already splits on newlines and skips empty lines.
        return text if text else None

    def register_lua_miso(
        self,
        *,
        timeout: float = 3.0,
        attempts: int = 5,
        retry_delay: float = 1.0,
    ) -> KT002Reply:
        """Register Lua putchar Reports with bounded retries."""

        if timeout <= 0:
            raise ValueError(
                "timeout must be greater than zero"
            )

        if attempts <= 0:
            raise ValueError(
                "attempts must be greater than zero"
            )

        if retry_delay < 0:
            raise ValueError(
                "retry_delay must not be negative"
            )

        with self._lock:
            self._require_connected()

            recent_headers: list[int] = []

            packet = pack_request(
                caller_id=self.caller_id,
                request_type=(
                    self.LUA_PUTCHAR_SETUP_REQUEST
                ),
            )

            for attempt in range(
                1,
                attempts + 1,
            ):
                self._drain_input()

                print(
                    "REGISTER_MISO_PACKET =",
                    packet.hex(),
                )

                print(
                    "REGISTER_MISO_CALLER_ID =",
                    self.caller_id,
                )

                print(
                    "REGISTER_MISO_ATTEMPT =",
                    f"{attempt}/{attempts}",
                )

                self._transport.write(
                    packet
                )

                deadline = (
                    time.monotonic()
                    + timeout
                )

                for reply in self._read_frames_until(
                    deadline
                ):
                    recent_headers.append(
                        reply.header
                    )

                    print(
                        f"REGISTER HEADER="
                        f"0x{reply.header:08X} "
                        f"caller_id={reply.caller_id} "
                        f"type={reply.message_type} "
                        f"raw={reply.raw.hex()}"
                    )

                    if reply.header in (
                        0x80010003,
                        0x80000003,
                    ):
                        self._lua_miso_registered = True

                        print(
                            "REGISTER_MISO_ACK RECEIVED "
                            f"ON ATTEMPT {attempt}"
                        )

                        return reply

                    # KT002 Lua 正在處理前一個命令，等待後重試
                    text = self.decode_lua_miso_text(reply)
                    if text and "ERROR:BUSY" in text:
                        print(
                            "REGISTER_MISO: KT002 BUSY, "
                            "waiting before retry"
                        )
                        time.sleep(2.0)
                        break

                if attempt < attempts:
                    print(
                        "REGISTER_MISO_ACK TIMEOUT; "
                        "RETRYING"
                    )

                    time.sleep(
                        retry_delay
                    )

            headers_text = ", ".join(
                f"0x{header:08X}"
                for header in recent_headers[-10:]
            )

            raise KT002TimeoutError(
                "Lua putchar setup ACK "
                "0x80010003 was not received "
                f"after {attempts} attempts; "
                f"recent_headers=[{headers_text}]"
            )

    def _send_command_wait_line(
        self,
        command: str,
        *,
        accept: Callable[[str], bool],
        timeout: float,
    ) -> str:
        """Send a command and wait for ACK plus an accepted Lua result line.

        Complete ERROR lines are immediately converted to typed Phase 3
        exceptions. Periodic non-text Reports are ignored.
        """

        if not isinstance(command, str):
            raise TypeError("command must be a string")
        if not callable(accept):
            raise TypeError("accept must be callable")
        if timeout <= 0:
            raise ValueError("timeout must be greater than zero")

        normalized = command.strip().upper()
        if not normalized:
            raise ValueError("command must not be empty")

        with self._lock:
            self._require_connected()
            if not self._lua_miso_registered:
                print(
                    "CALL register_lua_miso()"
                )

                try:
                    self.register_lua_miso()

                    print(
                        "REGISTER_MISO OK"
                    )

                except KT002TimeoutError as exc:
                    print(
                        f"REGISTER_MISO ERROR: {exc}"
                    )
                    raise

            print(
                "DRAIN INPUT START"
            )

            self._drain_input()

            print(
                "DRAIN INPUT DONE"
            )

            packet = self._pack_lua_mosi(
                normalized.encode("utf-8")
            )

            print(
                "LUA_MOSI_PACKET =",
                packet.hex(),
            )

            print(
                "LUA_MOSI WRITE START"
            )

            self._transport.write(packet)

            print(
                "LUA_MOSI WRITE DONE"
            )
            ack_received = False
            accepted_line: str | None = None
            pending_text = ""
            deadline = time.monotonic() + timeout

            for reply in self._read_frames_until(deadline):

                print(
                    f"WAIT_LINE HEADER=0x{reply.header:08X} "
                    f"caller_id={reply.caller_id} "
                    f"type={reply.message_type} "
                    f"raw={reply.raw.hex()}"
                )

                if reply.header == self.LUA_MOSI_ACK_HEADER:
                    ack_received = True
                    if accepted_line is not None:
                        return accepted_line
                    continue

                text = self.decode_lua_miso_text(reply)
                if text is None:
                    continue

                pending_text += text
                while "\n" in pending_text:
                    line, pending_text = pending_text.split("\n", 1)
                    line = line.rstrip("\r").strip()
                    if not line:
                        continue

                    raise_for_lua_error(line, command=normalized)
                    if accept(line):
                        accepted_line = line
                        if ack_received:
                            return accepted_line

            trailing_line = pending_text.rstrip("\r").strip()
            if trailing_line:
                raise_for_lua_error(trailing_line, command=normalized)
                if accept(trailing_line) and ack_received:
                    return trailing_line

            if not ack_received:
                raise KT002TimeoutError(
                    "Lua_MOSI ACK 0x80000000 was not received"
                )
            raise KT002TimeoutError(
                f"No accepted Lua MISO result for {normalized!r} before timeout"
            )
    
    def send_command_wait_result(
        self,
        command: str,
        *,
        expected: str,
        timeout: float = 5.0,
    ) -> str:
        """Phase 2 API: return the text line containing ``expected``."""

        if not isinstance(expected, str):
            raise TypeError("expected must be a string")
        if not expected:
            raise ValueError("expected must not be empty")

        return self._send_command_wait_line(
            command,
            accept=lambda line: expected in line,
            timeout=timeout,
        )

    def send_command_result(
        self,
        command: str,
        *,
        accept: Callable[[str], bool],
        timeout: float = 5.0,
    ) -> KT002CommandResult | KT002PDOResult:
        """Phase 3 API: return a structured result for a completed command."""

        line = self._send_command_wait_line(
            command,
            accept=accept,
            timeout=timeout,
        )
        return parse_lua_result(line, command=command)

    def reset(self) -> KT002Reply:
        """Send a Reset command to the KT002.
        
        This clears the KT002's internal state. The C# ShizukuProtocol.dll
        sends this after every connection to ensure a clean start.
        """
        import time
        
        with self._lock:
            self._drain_input()
            
            # Reset 命令直接寫，不等待特定回應
            self._transport.write(
                self._pack_request(self.REQUEST_RESET)
            )
            
            # 設備復位需要更長時間，尤其在重複測試時
            # Lua 狀態清理需要至少 1 秒
            time.sleep(1.0)
            
            # 連續多次清空接收緩衝區，確保 Lua 狀態徹底清空
            for _ in range(5):
                self._drain_input()
                time.sleep(0.3)
            
            # 返回一個完整的 reply
            return KT002Reply(
                raw=b"",
                payload=b"",
                header=0,
                caller_id=0,
                message_type=0,
                low_byte=0
            )

    def ping(self) -> KT002Reply:
        with self._lock:
            self._drain_input()
            return self._write_and_wait_ack(
                self._pack_request(self.REQUEST_PING),
                expected_header=self.PING_REPLY_HEADER,
            )

    def send_command(
        self,
        command: str,
        *,
        newline: bool = False,
    ) -> KT002Reply:
        """Phase 1 API: send Lua_MOSI and return its exact protocol ACK."""

        if not isinstance(command, str):
            raise TypeError("command must be a string")

        normalized = command.strip()
        if not normalized:
            raise ValueError("command must not be empty")

        content = (normalized + ("\n" if newline else "")).encode("utf-8")
        with self._lock:
            self._drain_input()
            return self._write_and_wait_ack(
                self._pack_lua_mosi(content),
                expected_header=self.LUA_MOSI_ACK_HEADER,
            )

    def lua_ping(self) -> KT002Reply:
        return self.send_command("PING")

    def lua_ping_wait_result(self, *, timeout: float = 5.0) -> str:
        return self.send_command_wait_result(
            "PING",
            expected="PONG:KT002",
            timeout=timeout,
        )

    def lua_ping_result(self, *, timeout: float = 5.0) -> KT002CommandResult:
        """Return a structured PING result."""

        result = self.send_command_result(
            "PING",
            accept=lambda line: line == "PONG:KT002",
            timeout=timeout,
        )
        if not isinstance(result, KT002CommandResult):
            raise TypeError("PING did not produce KT002CommandResult")
        return result

    def initialize_pd(self) -> KT002Reply:
        return self.send_command("INIT")

    def request_capabilities(self) -> KT002Reply:
        return self.send_command("CAPS")

    def request_status(self) -> KT002Reply:
        return self.send_command("STATUS")

    def set_voltage(self, voltage: int) -> KT002Reply:
        self._validate_voltage(voltage)
        return self.send_command(f"PD_{voltage}V")

    def set_voltage_wait_result(
        self,
        voltage: int,
        *,
        timeout: float = 8.0,
    ) -> str:
        """Phase 2 API: return the successful PDO result text line."""

        self._validate_voltage(voltage)
        return self.send_command_wait_result(
            f"PD_{voltage}V",
            expected=f"OK:PD_{voltage}V:",
            timeout=timeout,
        )

    def set_voltage_result(
        self,
        voltage: int,
        *,
        timeout: float = 30.0,
    ) -> KT002PDOResult:
        """Phase 3 API: request a Fixed PDO and return structured data."""

        self._validate_voltage(voltage)
        command = f"PD_{voltage}V"

        # accept() は完整格式才算：OK:PD_5V:5.089V:PDO=0
        # 防止接受到被 tcp.write() 和 print() 混在同一個 frame 裡的截斷行
        import re as _re
        _pdo_ok_re = _re.compile(
            rf"OK:PD_{voltage}V:[0-9]+(?:\.[0-9]+)?V:PDO=[0-9]+"
        )

        result = self.send_command_result(
            command,
            accept=lambda line: (
                bool(_pdo_ok_re.fullmatch(line))
                or line.startswith("ERROR:")
            ),
            timeout=timeout,
        )
        if not isinstance(result, KT002PDOResult):
            raise TypeError("PDO request did not produce KT002PDOResult")
        return result

    def _validate_voltage(self, voltage: int) -> None:
        if voltage not in self.ALLOWED_VOLTAGES:
            allowed = ", ".join(str(value) for value in self.ALLOWED_VOLTAGES)
            raise ValueError(
                f"unsupported voltage {voltage}; allowed: {allowed}"
            )

    def release(self) -> KT002Reply:
        return self.send_command("RELEASE")

    def clear_display(self) -> KT002Reply:
        return self.send_command("CLEAR")


KT002 = KT002Controller


__all__ = [
    "KT002",
    "KT002Controller",
]
