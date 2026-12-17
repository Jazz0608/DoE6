from drivers.chroma6312 import Chroma6312
from tests.test_dual_6312_discovery import discover_loads


READ_ONLY_COMMANDS = (
    ("IDN", "*IDN?"),
    ("MODE", "MODE?"),
    ("LOAD_STATUS", "LOAD?"),
    ("VOLTAGE", "MEAS:VOLT?"),
    ("CURRENT", "MEAS:CURR?"),
)


def test_load(load_name: str, port: str) -> dict[str, bool]:
    load = Chroma6312(
        port=port,
        baudrate=9600,
        timeout=1,
    )

    results = {}

    print()
    print("=" * 60)
    print(f"TEST {load_name}: {port}")
    print("=" * 60)

    try:
        if not load.connect():
            print("CONNECT: FAIL")
            return {
                name: False
                for name, _ in READ_ONLY_COMMANDS
            }

        print("CONNECT: PASS")

        for name, command in READ_ONLY_COMMANDS:
            try:
                response = load.query(command)

                if response:
                    print(
                        f"{name}: PASS | "
                        f"{command} -> {response!r}"
                    )
                    results[name] = True
                else:
                    print(
                        f"{name}: FAIL | "
                        f"{command} -> empty response"
                    )
                    results[name] = False

            except Exception as exc:
                print(
                    f"{name}: FAIL | "
                    f"{command} -> "
                    f"{type(exc).__name__}: {exc}"
                )
                results[name] = False

    finally:
        load.disconnect()
        print("DISCONNECT: DONE")

    return results


def main() -> None:
    print("=" * 60)
    print("Dual Chroma 6312/6312A Read-Only Test")
    print("=" * 60)

    discovered = discover_loads()

    expected = {
        "LOAD_A",
        "LOAD_B",
    }

    if set(discovered) != expected:
        missing = sorted(
            expected - set(discovered)
        )

        print()
        print(
            "RESULT: FAIL - missing "
            + ", ".join(missing)
        )
        raise SystemExit(1)

    all_results = {}

    for load_name in ("LOAD_A", "LOAD_B"):
        port = discovered[load_name]["port"]

        all_results[load_name] = test_load(
            load_name,
            port,
        )

    print()
    print("=" * 60)
    print("SUMMARY")
    print("=" * 60)

    total_passed = 0
    total_tests = 0

    for load_name, results in all_results.items():
        passed = sum(results.values())
        total = len(results)

        total_passed += passed
        total_tests += total

        print(f"{load_name}: {passed}/{total} PASS")

        for name, success in results.items():
            result_text = "PASS" if success else "FAIL"
            print(f"  {name}: {result_text}")

    print()
    print(f"TOTAL: {total_passed}/{total_tests} PASS")

    if total_passed != total_tests:
        print("RESULT: PARTIAL OR FAIL")
        raise SystemExit(1)

    print("RESULT: PASS")


if __name__ == "__main__":
    main()
