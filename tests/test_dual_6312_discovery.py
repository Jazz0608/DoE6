from glob import glob

from drivers.chroma6312 import Chroma6312


def identify_load(identity: str) -> str | None:
    normalized = identity.strip().upper()

    # 必須先判斷 6312A，避免被 6312 提前匹配。
    if normalized.startswith("CHROMA,6312A,"):
        return "LOAD_A"

    if normalized.startswith("CHROMA,6312,"):
        return "LOAD_B"

    return None


def discover_loads() -> dict[str, dict[str, str]]:
    discovered = {}

    ports = sorted(
        glob("/dev/ttyUSB*")
    )

    print("=" * 60)
    print("Dual Chroma 6312/6312A Discovery Test")
    print("=" * 60)

    if not ports:
        raise RuntimeError(
            "No /dev/ttyUSB* devices were found"
        )

    for port in ports:
        load = Chroma6312(
            port=port,
            baudrate=9600,
            timeout=1,
        )

        print()
        print(f"PROBE {port}")

        try:
            if not load.connect():
                print("RESULT: serial port open failed")
                continue

            identity = load.get_id()

            print(f"IDN: {identity!r}")

            load_name = identify_load(
                identity
            )

            if load_name is None:
                print("RESULT: UNKNOWN DEVICE")
                continue

            if load_name in discovered:
                previous_port = discovered[
                    load_name
                ]["port"]

                raise RuntimeError(
                    f"Duplicate {load_name}: "
                    f"{previous_port} and {port}"
                )

            discovered[load_name] = {
                "port": port,
                "identity": identity,
            }

            print(
                f"RESULT: {load_name}"
            )

        except Exception as exc:
            print(
                f"ERROR: {type(exc).__name__}: "
                f"{exc}"
            )

        finally:
            load.disconnect()

    return discovered


def main() -> None:
    discovered = discover_loads()

    print()
    print("=" * 60)
    print("DISCOVERY SUMMARY")
    print("=" * 60)

    for load_name in (
        "LOAD_A",
        "LOAD_B",
    ):
        information = discovered.get(
            load_name
        )

        if information is None:
            print(
                f"{load_name}: NOT FOUND"
            )
            continue

        print(
            f"{load_name}: "
            f"{information['port']} | "
            f"{information['identity']}"
        )

    expected = {
        "LOAD_A",
        "LOAD_B",
    }

    if set(discovered) != expected:
        missing = sorted(
            expected - set(discovered)
        )

        raise SystemExit(
            "FAIL: missing "
            + ", ".join(missing)
        )

    print()
    print("TOTAL: 2/2 DISCOVERED")
    print("RESULT: PASS")


if __name__ == "__main__":
    main()