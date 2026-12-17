import sys

from PyQt6.QtWidgets import QApplication

from drivers.gui.power_profile_dialog import (
    PowerProfileDialog,
)


def main():

    app = QApplication(sys.argv)

    profile = {
        "id": "PD100",
        "protocol": "PD",
        "power": 100,
        "outputs": [
            [5, 3],
            [9, 3],
            [12, 3],
            [15, 3],
            [20, 5],
        ],
    }

    dlg = PowerProfileDialog(
        profile=profile
    )

    if dlg.exec():

        print(
            dlg.get_result()
        )


if __name__ == "__main__":
    main()