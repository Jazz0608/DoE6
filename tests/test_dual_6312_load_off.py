from drivers.chroma6312 import Chroma6312
from tests.test_dual_6312_discovery import discover_loads


def main() -> None:
    discovered = discover_loads()

    for load_name in ("LOAD_A", "LOAD_B"):
        port = discovered[load_name]["port"]
        load = Chroma6312(port=port)

        print()
        print(f"CONNECT {load_name}: {port}")

        try:
            load.connect()

            before = load.get_load_status()
            print(f"BEFORE {load_name}: {before}")

            load.load_off()

            after = load.get_load_status()
            print(f"AFTER {load_name}: {after}")

            if after:
                raise RuntimeError(
                    f"{load_name} remained LOAD ON"
                )

            print(f"RESULT {load_name}: PASS")

        finally:
            load.disconnect()

    print()
    print("TOTAL: 2/2 LOAD OFF")
    print("RESULT: PASS")


if __name__ == "__main__":
    main()