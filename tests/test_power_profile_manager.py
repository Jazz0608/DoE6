import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PyQt6.QtWidgets import QApplication

from drivers.gui.power_profile_manager import (
    PowerProfileManager,
)


def main():

    app = QApplication(sys.argv)

    w = PowerProfileManager()

    w.show()

    app.exec()

    print(
        w.get_profiles()
    )


if __name__ == "__main__":
    main()