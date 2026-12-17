from drivers.chroma6312 import Chroma6312


LOADS = {
    "LOAD_A": "/dev/ttyUSB0",
    "LOAD_B": "/dev/ttyUSB1",
}


def main() -> None:
    results = {}

    print("=" * 60)
    print("Dual Chroma 6312A Identification Test")
    print("=" * 60)

    for name, port in LOADS.items():
        load = Chroma6312(
            port=port,
            baudrate=9600,
            timeout=1,
        )

        print()
        print(f"CONNECT {name}: {port}")

        try:
            connected = load.connect()

            if not connected:
                print(f"RESULT {name}: FAIL - serial port not opened")
                results[name] = False
                continue

            print(f"CONNECTED {name}")

            identity = load.get_id()

            if identity:
                print(f"IDN {name}: {identity}")
                print(f"RESULT {name}: PASS")
                results[name] = True
            else:
                print(f"IDN {name}: empty response")
                print(f"RESULT {name}: FAIL")
                results[name] = False

        except Exception as exc:
            print(
                f"RESULT {name}: FAIL - "
                f"{type(exc).__name__}: {exc}"
            )
            results[name] = False

        finally:
            load.disconnect()
            print(f"DISCONNECTED {name}")

    print()
    print("=" * 60)
    print("SUMMARY")
    print("=" * 60)

    for name, passed in results.items():
        print(
            f"{name}: "
            f"{'PASS' if passed else 'FAIL'}"
        )

    passed_count = sum(results.values())
    total_count = len(LOADS)

    print()
    print(f"TOTAL: {passed_count}/{total_count} PASS")

    if passed_count != total_count:
        raise SystemExit(1)


if __name__ == "__main__":
    main()