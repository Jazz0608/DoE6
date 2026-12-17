from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QListWidget,
    QPushButton,
)

from core.repository import (
    PowerProfileRepository,
)

from drivers.gui.power_profile_dialog import (
    PowerProfileDialog,
)


class PowerProfileManager(QDialog):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.profiles = []

        layout = QVBoxLayout(self)

        self.profile_list = QListWidget()

        layout.addWidget(
            self.profile_list
        )

        btn_layout = QHBoxLayout()

        self.btn_add = QPushButton(
            "Add"
        )
        self.btn_edit = QPushButton(
            "Edit"
        )
        self.btn_delete = QPushButton(
            "Delete"
        )

        btn_layout.addWidget(
            self.btn_add
        )

        btn_layout.addWidget(
            self.btn_edit
        )

        btn_layout.addWidget(
            self.btn_delete
        )

        layout.addLayout(
            btn_layout
        )

        self.btn_add.clicked.connect(
            self.add_profile
        )

        self.btn_edit.clicked.connect(
            self.edit_profile
        )

        self.btn_delete.clicked.connect(
            self.delete_profile
        )
        try:

            self.profiles = (
                PowerProfileRepository.load(
                    "profiles/power_profiles.yaml"
                )
            )

        except Exception as e:

            print(
                f"Load Profile Error: {e}"
            )

            self.profiles = []

        self.refresh()
        
    def refresh(self):

        self.profile_list.clear()

        for profile in self.profiles:

            self.profile_list.addItem(
                f"{profile['name']} "
                f"({profile['max_power']}W)"
            )
    
    def save_profiles(self):

        PowerProfileRepository.save(
            "profiles/power_profiles.yaml",
            self.profiles,
        )
        
    def add_profile(self):
        
        print("add_profile")
        
        dlg = PowerProfileDialog()

        if dlg.exec():

            self.profiles.append(
                dlg.get_result()
            )

            self.save_profiles()
            
            self.refresh()

    def edit_profile(self):
        
        print("edit_profile")
        
        row = (
            self.profile_list.currentRow()
        )

        if row < 0:
            return

        dlg = PowerProfileDialog(
            profile=self.profiles[row]
        )

        if dlg.exec():

            self.profiles[row] = (
                dlg.get_result()
            )
            
            self.save_profiles()
            
            self.refresh()

    def delete_profile(self):

        # print("delete_profile")

        row = (
            self.profile_list.currentRow()
        )

        if row < 0:
            return

        del self.profiles[row]

        self.save_profiles()

        self.refresh()

    def get_profiles(self):

        return self.profiles

    def set_profiles(
        self,
        profiles,
    ):

        self.profiles = profiles
        
        self.save_profiles()
        
        self.refresh()