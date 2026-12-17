import time

from core.repository import DeviceRepository
from drivers.chroma6312 import Chroma6312
from drivers.kt002 import KT002Controller
from drivers.kt002.transport import KT002USBTransport
from tests.test_dual_6312_discovery import discover_loads


TEST_VOLTAGE = 5
TEST_CURRENT = 0.100

SETTING_TOLERANCE = 0.015
MEASURE_CURRENT_TOLERANCE = 0.050
VOLTAGE_MIN = 4.50
VOLTAGE_MAX = 5.50

CHANNEL_MAPPING = {
    "C1": ("KT002_A", "LOAD_A", 1),
    "C2": ("KT002_B", "LOAD_A", 3),
    "A1": ("KT002_C", "LOAD_B", 1),
    "A2": ("KT002_D", "LOAD_B", 3),
}


def select_channel(
    load: Chroma6312,
    channel: int,
) -> None:
    load.write(f"CHAN {channel}")
    time.sleep(0.2)

    selected = load.query("CHAN?").strip()

    if selected != str(channel):
        raise RuntimeError(
            f"Channel selection failed: "
            f"requested={channel}, "
            f"response={selected!r}"
        )


def force_load_off(
    load: Chroma6312,
    channel: int,
) -> None:
    select_channel(load, channel)
    load.load_off()
    time.sleep(0.2)

    if load.get_load_status():
        raise RuntimeError(
            f"CH{channel} remained LOAD ON"
        )


def configure_channel(
    load: Chroma6312,
    channel: int,
) -> float:
    force_load_off(load, channel)

    load.set_mode_cch()
    time.sleep(0.2)

    mode = load.get_mode().strip()

    if mode != "CCH":
        raise RuntimeError(
            f"CH{channel} mode mismatch: {mode!r}"
        )

    load.set_current(TEST_CURRENT)
    time.sleep(0.2)

    readback = load.get_current_setting()

    if abs(readback - TEST_CURRENT) > SETTING_TOLERANCE:
        raise RuntimeError(
            f"CH{channel} current setting mismatch: "
            f"target={TEST_CURRENT:.3f}A, "
            f"readback={readback:.3f}A"
        )

    if load.get_load_status():
        raise RuntimeError(
            f"CH{channel} unexpectedly turned ON"
        )

    return readback


def turn_load_on(
    load: Chroma6312,
    channel: int,
) -> None:
    select_channel(load, channel)
    load.load_on()
    time.sleep(0.3)

    if not load.get_load_status():
        raise RuntimeError(
            f"CH{channel} failed to turn ON"
        )


def measure_channel(
    load: Chroma6312,
    channel: int,
) -> tuple[float, float, float]:
    select_channel(load, channel)

    voltage = load.read_voltage()
    current = load.read_current()
    power = voltage * current

    return voltage, current, power


def create_kt002_controllers() -> dict:
    devices = DeviceRepository.load(
        "profiles/devices.yaml"
    )

    profiles = {
        item["name"]: item
        for item in devices
    }

    controllers = {}

    for device_name in (
        "KT002_A",
        "KT002_B",
        "KT002_C",
        "KT002_D",
    ):
        profile = profiles.get(device_name)

        if profile is None:
            raise RuntimeError(
                f"{device_name} missing from "
                "profiles/devices.yaml"
            )

        transport = KT002USBTransport(
            serial=profile["serial"]
        )

        controllers[device_name] = KT002Controller(
            transport=transport,
            caller_id=1,
        )

    return controllers


def emergency_all_off(
    loads: dict,
) -> None:
    print()
    print("EMERGENCY ALL LOAD OFF")

    for load_name, load in loads.items():
        serial_port = getattr(
            load,
            "ser",
            None,
        )

        is_open = bool(
            serial_port is not None
            and serial_port.is_open
        )

        if is_open:
            continue

        try:
            if load.connect():
                print(
                    f"RECONNECTED {load_name} "
                    "FOR CLEANUP"
                )
        except Exception as exc:
            print(
                f"RECONNECT {load_name} "
                f"FOR CLEANUP ERROR - "
                f"{type(exc).__name__}: {exc}"
            )
    
    for load_name, load in loads.items():
        for channel in (1, 3):
            try:
                select_channel(load, channel)
                load.load_off()
                time.sleep(0.2)

                status = load.get_load_status()

                print(
                    f"{load_name} CH{channel}: "
                    f"{'ON' if status else 'OFF'}"
                )

            except Exception as exc:
                print(
                    f"{load_name} CH{channel}: "
                    f"OFF ERROR - "
                    f"{type(exc).__name__}: {exc}"
                )


def main() -> None:
    loads = {}
    controllers = {}
    results = {}

    try:
        print("=" * 70)
        print(
            "Dual Chroma Four-Channel "
            "5V / 0.100A Load Test"
        )
        print("=" * 70)

        discovered = discover_loads()

        if set(discovered) != {
            "LOAD_A",
            "LOAD_B",
        }:
            raise RuntimeError(
                "LOAD_A or LOAD_B was not discovered"
            )

        for load_name in (
            "LOAD_A",
            "LOAD_B",
        ):
            port = discovered[load_name]["port"]

            load = Chroma6312(
                port=port,
                baudrate=9600,
                timeout=1,
            )

            if not load.connect():
                raise RuntimeError(
                    f"{load_name} connection failed"
                )

            loads[load_name] = load

            print(
                f"CONNECTED {load_name}: {port}"
            )

        print()
        print("INITIAL ALL LOAD OFF")

        for load_name, load in loads.items():
            for channel in (1, 3):
                force_load_off(load, channel)

                print(
                    f"{load_name} CH{channel}: OFF"
                )

        print()
        print("DISCONNECT LOADS BEFORE KT002 PDO")

        for load_name, load in loads.items():
            load.disconnect()
            print(f"DISCONNECTED {load_name}")


        controllers = create_kt002_controllers()

        print()
        print("SET FOUR KT002 UNITS TO 5V SEQUENTIALLY")

        for device_name, controller in controllers.items():
            print(f"CONNECT {device_name}")

            try:
                controller.connect()
                print(f"CONNECTED {device_name}")

                result = controller.set_voltage_result(
                    TEST_VOLTAGE
                )

                if not result.success:
                    raise RuntimeError(
                        f"{device_name} "
                        f"{TEST_VOLTAGE}V command failed"
                    )

                print(
                    f"{device_name}: "
                    f"{result.measured_voltage:.3f}V, "
                    f"PDO={result.pdo_index}, "
                    f"success={result.success}"
                )

            finally:
                print(f"CLOSE {device_name}")
                controller.close()
                print(f"CLOSED {device_name}")

        print()
        print("RECONNECT LOADS AFTER KT002 PDO")

        for load_name, load in loads.items():
            if not load.connect():
                raise RuntimeError(
                    f"{load_name} reconnect failed"
                )

            print(f"RECONNECTED {load_name}")

        print()
        print("CONFIGURE FOUR LOAD CHANNELS")

        for port_name, mapping in CHANNEL_MAPPING.items():
            device_name, load_name, channel = mapping

            readback = configure_channel(
                loads[load_name],
                channel,
            )

            print(
                f"{port_name} / {device_name} / "
                f"{load_name} CH{channel}: "
                f"CCH {readback:.3f}A, OFF"
            )

        print()
        print("TURN FOUR LOAD CHANNELS ON")

        for port_name, mapping in CHANNEL_MAPPING.items():
            device_name, load_name, channel = mapping

            turn_load_on(
                loads[load_name],
                channel,
            )

            print(
                f"{port_name} / {device_name} / "
                f"{load_name} CH{channel}: ON"
            )

        time.sleep(1.0)

        print()
        print("MEASURE FOUR CHANNELS")

        passed_count = 0

        for port_name, mapping in CHANNEL_MAPPING.items():
            device_name, load_name, channel = mapping

            voltage, current, power = measure_channel(
                loads[load_name],
                channel,
            )

            voltage_ok = (
                VOLTAGE_MIN
                <= voltage
                <= VOLTAGE_MAX
            )

            current_ok = (
                abs(current - TEST_CURRENT)
                <= MEASURE_CURRENT_TOLERANCE
            )

            passed = voltage_ok and current_ok

            if passed:
                passed_count += 1

            results[port_name] = {
                "voltage": voltage,
                "current": current,
                "power": power,
                "passed": passed,
            }

            print(
                f"{port_name} / {device_name} / "
                f"{load_name} CH{channel}: "
                f"{voltage:.3f}V, "
                f"{current:.3f}A, "
                f"{power:.3f}W, "
                f"{'PASS' if passed else 'FAIL'}"
            )

        print()
        print("=" * 70)
        print("SUMMARY")
        print("=" * 70)

        for port_name in (
            "C1",
            "C2",
            "A1",
            "A2",
        ):
            result = results[port_name]

            print(
                f"{port_name}: "
                f"{result['voltage']:.3f}V, "
                f"{result['current']:.3f}A, "
                f"{result['power']:.3f}W, "
                f"{'PASS' if result['passed'] else 'FAIL'}"
            )

        print()
        print(f"TOTAL: {passed_count}/4 PASS")

        if passed_count != 4:
            raise RuntimeError(
                "One or more channels failed limits"
            )

        print("RESULT: PASS")

    finally:
        if loads:
            emergency_all_off(loads)

        print()
        print("FINAL LOAD STATUS")

        final_off = 0
        final_total = 0

        for load_name, load in loads.items():
            for channel in (1, 3):
                final_total += 1

                try:
                    select_channel(load, channel)
                    status = load.get_load_status()

                    print(
                        f"{load_name} CH{channel}: "
                        f"{'ON' if status else 'OFF'}"
                    )

                    if not status:
                        final_off += 1

                except Exception as exc:
                    print(
                        f"{load_name} CH{channel}: "
                        f"VERIFY ERROR - "
                        f"{type(exc).__name__}: {exc}"
                    )

        print(
            f"FINAL LOAD OFF: "
            f"{final_off}/{final_total}"
        )

        for device_name, controller in controllers.items():
            try:
                controller.close()
                print(f"CLOSED {device_name}")
            except Exception as exc:
                print(
                    f"CLOSE {device_name} ERROR: "
                    f"{type(exc).__name__}: {exc}"
                )

        for load_name, load in loads.items():
            try:
                load.disconnect()
                print(f"DISCONNECTED {load_name}")
            except Exception as exc:
                print(
                    f"DISCONNECT {load_name} ERROR: "
                    f"{type(exc).__name__}: {exc}"
                )


if __name__ == "__main__":
    main()