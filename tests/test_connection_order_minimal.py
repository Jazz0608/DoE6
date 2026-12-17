import time

from core.repository import DeviceRepository
from drivers.chroma6312 import Chroma6312
from drivers.kt002 import KT002Controller
from drivers.kt002.transport import KT002USBTransport
from tests.test_dual_6312_discovery import discover_loads


KT002_NAMES = (
    "KT002_A",
    "KT002_B",
    "KT002_C",
    "KT002_D",
)

LOAD_CHANNELS = {
    "LOAD_A": (1, 3),
    "LOAD_B": (1, 3),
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


def create_kt002_controllers() -> dict:
    devices = DeviceRepository.load(
        "profiles/devices.yaml"
    )

    profiles = {
        device["name"]: device
        for device in devices
    }

    controllers = {}

    for name in KT002_NAMES:
        profile = profiles.get(name)

        if profile is None:
            raise RuntimeError(
                f"{name} is missing from "
                "profiles/devices.yaml"
            )

        transport = KT002USBTransport(
            serial=profile["serial"]
        )

        controllers[name] = KT002Controller(
            transport=transport,
            caller_id=1,
        )

    return controllers


def main() -> None:
    loads = {}
    controllers = {}

    print("=" * 70)
    print("Minimal Load-to-KT002 Connection Order Test")
    print("=" * 70)
    print("This test does not execute LOAD ON.")

    try:
        #
        # Stage 1: discover and open both loads.
        #
        print()
        print("STAGE 1: DISCOVER LOADS")

        discovered = discover_loads()

        if set(discovered) != {
            "LOAD_A",
            "LOAD_B",
        }:
            raise RuntimeError(
                "LOAD_A or LOAD_B was not discovered"
            )

        print()
        print("STAGE 2: CONNECT LOADS")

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

        #
        # Stage 2: verify channels and force LOAD OFF.
        #
        print()
        print("STAGE 3: VERIFY LOAD CHANNELS")

        for load_name, channels in LOAD_CHANNELS.items():
            load = loads[load_name]

            for channel in channels:
                select_channel(
                    load,
                    channel,
                )

                load.load_off()
                time.sleep(0.2)

                status = load.get_load_status()

                print(
                    f"{load_name} CH{channel}: "
                    f"{'ON' if status else 'OFF'}"
                )

                if status:
                    raise RuntimeError(
                        f"{load_name} CH{channel} "
                        "remained LOAD ON"
                    )

        #
        # Critical test condition:
        # close both serial handles before KT002 activity.
        #
        print()
        print(
            "STAGE 4: DISCONNECT LOADS "
            "BEFORE KT002 PDO"
        )

        for load_name, load in loads.items():
            load.disconnect()
            print(f"DISCONNECTED {load_name}")

        print("WAIT 5 SECONDS AFTER LOAD DISCONNECT")
        time.sleep(5.0)
        
        #
        # Stage 3: connect all four KT002 units.
        #
        print()
        print("STAGE 5: CONNECT FOUR KT002")

        controllers = create_kt002_controllers()

        for name in KT002_NAMES:
            print(f"CONNECT {name}")
            controllers[name].connect()
            print(f"CONNECTED {name}")

        #
        # Stage 4: test only KT002_A PDO command.
        #
        print()
        print("STAGE 6: KT002_A SET 15V")

        result = controllers[
            "KT002_A"
        ].set_voltage_result(15)

        print(
            "KT002_A RESULT: "
            f"{result.measured_voltage:.3f}V, "
            f"PDO={result.pdo_index}, "
            f"success={result.success}"
        )

        if not result.success:
            raise RuntimeError(
                "KT002_A 5V command failed"
            )

        print()
        print("RESULT: PASS")

    finally:
        print()
        print("CLEANUP")

        for name, controller in controllers.items():
            try:
                print(f"CLOSE {name}")
                controller.close()
                print(f"CLOSED {name}")
            except Exception as exc:
                print(
                    f"CLOSE {name} ERROR: "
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