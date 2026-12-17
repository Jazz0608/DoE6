#!/usr/bin/env python3

from drivers.kt002 import KT002Controller
from drivers.kt002.transport import KT002USBTransport


def main():

    controllers = {}

    try:

        for index, name in enumerate(
            [
                "KT002_A",
                "KT002_B",
             ]
        ):

            print(
                f"CONNECT {name}"
            )

            SERIALS = {
                "KT002_A": "5A5AA5A6001D003D5547500120353332",
                "KT002_B": "5A5AA5A60042002A3036511236383539",
            }

            controller = KT002Controller(
                transport=KT002USBTransport(
                    serial=SERIALS[name]
                )
            )

            controller.connect()

            print(
                f"CONNECTED {name}"
            )

            controllers[name] = controller

        print()

        print(
            "REGISTER MISO START"
        )

        controllers[
            "KT002_A"
        ].register_lua_miso()

        print(
            "REGISTER MISO DONE"
        )

        print()

        print(
            "SEND PING START"
        )

        result = (
            controllers[
                "KT002_A"
            ].send_command(
                "PING"
            )
        )

        print(
            "SEND PING DONE"
        )

        print(result)
        
    finally:

        for name, controller in controllers.items():

            try:

                print(
                    f"CLOSE {name}"
                )

                controller.close()

            except Exception as exc:

                print(
                    f"CLOSE ERROR {name}: {exc}"
                )


if __name__ == "__main__":
    main()