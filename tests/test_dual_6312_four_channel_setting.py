import time

from drivers.chroma6312 import Chroma6312
from tests.test_dual_6312_discovery import discover_loads


CHANNELS = (1, 3)
TEST_CURRENT = 0.500
CURRENT_TOLERANCE = 0.015


def select_channel(
    load: Chroma6312,
    channel: int,
) -> bool:
    load.write(
        f"CHAN {channel}"
    )

    time.sleep(0.2)

    selected = load.query(
        "CHAN?"
    )

    print(
        f"CHANNEL REQUEST: {channel}"
    )
    print(
        f"CHANNEL RESPONSE: {selected!r}"
    )

    return selected.strip() == str(channel)


def test_channel(
    load_name: str,
    load: Chroma6312,
    channel: int,
) -> bool:
    print()
    print("-" * 60)
    print(
        f"TEST {load_name} CH{channel}"
    )
    print("-" * 60)

    if not select_channel(
        load,
        channel,
    ):
        print(
            f"RESULT {load_name} "
            f"CH{channel}: FAIL - "
            "channel selection mismatch"
        )
        return False

    load.load_off()

    status_before = (
        load.get_load_status()
    )

    print(
        "LOAD STATUS BEFORE: "
        f"{status_before}"
    )

    if status_before:
        print(
            f"RESULT {load_name} "
            f"CH{channel}: FAIL - "
            "LOAD remained ON"
        )
        return False

    load.set_mode_cch()

    time.sleep(0.2)

    mode = load.get_mode()

    print(
        f"MODE: {mode!r}"
    )

    load.set_current(
        TEST_CURRENT
    )

    time.sleep(0.2)

    current_readback = (
        load.get_current_setting()
    )

    print(
        "TARGET CURRENT: "
        f"{TEST_CURRENT:.3f} A"
    )

    print(
        "READBACK CURRENT: "
        f"{current_readback:.3f} A"
    )

    status_after = (
        load.get_load_status()
    )

    print(
        "LOAD STATUS AFTER: "
        f"{status_after}"
    )

    current_ok = (
        abs(
            current_readback
            - TEST_CURRENT
        )
        <= CURRENT_TOLERANCE
    )

    passed = (
        mode == "CCH"
        and current_ok
        and not status_after
    )

    if passed:
        print(
            f"RESULT {load_name} "
            f"CH{channel}: PASS"
        )
    else:
        print(
            f"RESULT {load_name} "
            f"CH{channel}: FAIL"
        )

    return passed


def main() -> None:
    discovered = discover_loads()

    expected = {
        "LOAD_A",
        "LOAD_B",
    }

    if set(discovered) != expected:
        missing = sorted(
            expected - set(discovered)
        )

        print(
            "FAIL: missing "
            + ", ".join(missing)
        )

        raise SystemExit(1)

    total_passed = 0
    total_tests = 0

    for load_name in (
        "LOAD_A",
        "LOAD_B",
    ):
        port = (
            discovered[
                load_name
            ]["port"]
        )

        load = Chroma6312(
            port=port,
            baudrate=9600,
            timeout=1,
        )

        print()
        print("=" * 60)
        print(
            f"CONNECT {load_name}: "
            f"{port}"
        )
        print("=" * 60)

        try:
            if not load.connect():
                print(
                    f"{load_name}: "
                    "CONNECT FAIL"
                )
                continue

            print(
                f"{load_name}: "
                "CONNECT PASS"
            )

            for channel in CHANNELS:
                total_tests += 1

                try:
                    passed = test_channel(
                        load_name,
                        load,
                        channel,
                    )

                    if passed:
                        total_passed += 1

                except Exception as exc:
                    print(
                        f"RESULT {load_name} "
                        f"CH{channel}: FAIL - "
                        f"{type(exc).__name__}: "
                        f"{exc}"
                    )

                finally:
                    try:
                        select_channel(
                            load,
                            channel,
                        )
                        load.load_off()
                    except Exception:
                        pass

        finally:
            try:
                load.disconnect()
            except Exception:
                pass

            print(
                f"DISCONNECTED {load_name}"
            )

    print()
    print("=" * 60)
    print("SUMMARY")
    print("=" * 60)

    print(
        f"TOTAL: "
        f"{total_passed}/"
        f"{total_tests} PASS"
    )

    if (
        total_tests != 4
        or total_passed != 4
    ):
        print("RESULT: FAIL")
        raise SystemExit(1)

    print("RESULT: PASS")


if __name__ == "__main__":
    main()