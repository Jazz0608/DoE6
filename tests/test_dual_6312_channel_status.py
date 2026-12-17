from drivers.chroma6312 import Chroma6312
from tests.test_dual_6312_discovery import discover_loads


CHANNELS = (1, 2)


def main() -> None:
    discovered = discover_loads()
    on_channels = []

    for load_name in ("LOAD_A", "LOAD_B"):
        port = discovered[load_name]["port"]
        load = Chroma6312(
            port=port,
            baudrate=9600,
            timeout=1,
        )

        print()
        print("=" * 60)
        print(f"CHECK {load_name}: {port}")
        print("=" * 60)

        try:
            load.connect()

            for channel in CHANNELS:
                load.write(f"CHAN {channel}")

                selected = load.query("CHAN?")
                status = load.query("LOAD?")

                is_on = status.strip() == "1"

                print(
                    f"{load_name} CH{channel}: "
                    f"selected={selected!r}, "
                    f"load={'ON' if is_on else 'OFF'}"
                )

                if is_on:
                    on_channels.append(
                        f"{load_name}_CH{channel}"
                    )

        except Exception as exc:
            print(
                f"{load_name}: ERROR - "
                f"{type(exc).__name__}: {exc}"
            )

        finally:
            load.disconnect()

    print()
    print("=" * 60)
    print("SUMMARY")
    print("=" * 60)

    if on_channels:
        print(
            "LOAD ON CHANNELS: "
            + ", ".join(on_channels)
        )
    else:
        print("ALL CHANNELS LOAD OFF")


if __name__ == "__main__":
    main()