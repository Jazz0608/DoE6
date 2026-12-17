from drivers.chroma6312 import Chroma6312
from tests.test_dual_6312_discovery import discover_loads


CHANNELS = (1, 2, 3, 4)


def normalize_status(value: str) -> bool:
    normalized = value.strip().upper()

    return normalized in (
        "1",
        "ON",
    )


def main() -> None:
    discovered = discover_loads()

    total_detected = 0
    total_off = 0
    errors = []

    for load_name in ("LOAD_A", "LOAD_B"):
        information = discovered.get(load_name)

        if information is None:
            errors.append(
                f"{load_name}: device not found"
            )
            continue

        port = information["port"]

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
            if not load.connect():
                errors.append(
                    f"{load_name}: connection failed"
                )
                continue

            for channel in CHANNELS:
                print()
                print(
                    f"SELECT {load_name} CH{channel}"
                )

                try:
                    load.write(
                        f"CHAN {channel}"
                    )

                    selected = load.query(
                        "CHAN?"
                    )

                    if not selected:
                        print(
                            f"{load_name} CH{channel}: "
                            "NOT DETECTED "
                            "(empty CHAN? response)"
                        )
                        continue

                    print(
                        f"CHANNEL RESPONSE: "
                        f"{selected!r}"
                    )

                    selected_text = (
                        selected.strip()
                    )

                    if selected_text != str(channel):
                        print(
                            f"{load_name} CH{channel}: "
                            "NOT AVAILABLE OR "
                            "SELECTION MISMATCH"
                        )
                        continue

                    total_detected += 1

                    before = load.query(
                        "LOAD?"
                    )

                    if not before:
                        print(
                            f"{load_name} CH{channel}: "
                            "LOAD? returned empty"
                        )
                        errors.append(
                            f"{load_name} CH{channel}: "
                            "empty LOAD? response"
                        )
                        continue

                    before_on = normalize_status(
                        before
                    )

                    print(
                        f"BEFORE: "
                        f"{'ON' if before_on else 'OFF'}"
                    )

                    if before_on:
                        print(
                            "COMMAND: LOAD OFF"
                        )

                        load.write(
                            "LOAD OFF"
                        )

                    after = load.query(
                        "LOAD?"
                    )

                    after_on = normalize_status(
                        after
                    )

                    print(
                        f"AFTER: "
                        f"{'ON' if after_on else 'OFF'}"
                    )

                    if after_on:
                        print(
                            f"RESULT {load_name} "
                            f"CH{channel}: FAIL"
                        )

                        errors.append(
                            f"{load_name} CH{channel}: "
                            "remained LOAD ON"
                        )
                    else:
                        print(
                            f"RESULT {load_name} "
                            f"CH{channel}: PASS"
                        )

                        total_off += 1

                except Exception as exc:
                    print(
                        f"{load_name} CH{channel}: "
                        f"NOT AVAILABLE OR ERROR - "
                        f"{type(exc).__name__}: {exc}"
                    )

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
        f"DETECTED CHANNELS: "
        f"{total_detected}"
    )
    print(
        f"CONFIRMED LOAD OFF: "
        f"{total_off}"
    )

    if errors:
        print()
        print("ERRORS:")

        for error in errors:
            print(f"- {error}")

        print()
        print("RESULT: FAIL")
        raise SystemExit(1)

    if total_detected == 0:
        print("RESULT: FAIL - no channels detected")
        raise SystemExit(1)

    if total_off != total_detected:
        print("RESULT: FAIL - not all channels are OFF")
        raise SystemExit(1)

    print("RESULT: PASS")


if __name__ == "__main__":
    main()