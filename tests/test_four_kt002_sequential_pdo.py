import time

from core.repository import DeviceRepository
from drivers.kt002 import KT002Controller
from drivers.kt002.transport import KT002USBTransport


KT002_NAMES = (
    "KT002_A",
    "KT002_B",
    "KT002_C",
    "KT002_D",
)

# 每個裝置 close() 後的額外等待時間（秒）
# transport.py 的 POST_CLOSE_SETTLE_S 已處理 USB 子系統層，
# 這裡額外等待讓 KT002 PD 狀態機完全回到 idle
INTER_DEVICE_SETTLE_S = 0.5


def run_once(profiles: dict) -> dict:
    results = {}

    for name in KT002_NAMES:
        profile = profiles.get(name)

        if profile is None:
            raise RuntimeError(
                f"{name} missing from profiles/devices.yaml"
            )

        controller = KT002Controller(
            transport=KT002USBTransport(
                serial=profile["serial"],
            ),
            caller_id=1,
        )

        print()
        print(f"CONNECT {name}")

        try:
            controller.connect()
            print(f"CONNECTED {name}")

            print(f"SET 5V START {name}")

            result = controller.set_voltage_result(5)

            results[name] = result

            print(
                f"SET 5V DONE {name}: "
                f"{result.measured_voltage:.3f}V, "
                f"PDO={result.pdo_index}, "
                f"success={result.success}"
            )

            if not result.success:
                raise RuntimeError(
                    f"{name} 5V command failed"
                )

        finally:
            print(f"CLOSE {name}")
            controller.close()
            print(f"CLOSED {name}")
            # transport.py 的 close() 已有 POST_CLOSE_SETTLE_S，
            # 這裡額外等待確保 PD 狀態機完全穩定後再進行下一個裝置
            time.sleep(INTER_DEVICE_SETTLE_S)

    return results


def main() -> None:
    devices = DeviceRepository.load(
        "profiles/devices.yaml"
    )

    profiles = {
        device["name"]: device
        for device in devices
    }

    print("=" * 70)
    print("Four KT002 Sequential PDO Test")
    print("=" * 70)

    results = run_once(profiles)

    print()
    print("=" * 70)
    print("SUMMARY")
    print("=" * 70)

    for name in KT002_NAMES:
        result = results[name]

        print(
            f"{name}: "
            f"{result.measured_voltage:.3f}V, "
            f"PDO={result.pdo_index}, "
            f"success={result.success}"
        )

    print()
    print(f"TOTAL: {len(results)}/4 PASS")
    print("RESULT: PASS")


if __name__ == "__main__":
    main()
