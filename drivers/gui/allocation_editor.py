from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QComboBox,
    QPushButton,
    QListWidget,
    QHBoxLayout,
    QApplication,
)


class AllocationEditor(QWidget):

    allocation_selected = pyqtSignal(str)

    def __init__(self, parent=None):

        super().__init__(parent)

        self.inputs = {}          # port_name -> QComboBox
        self.allocations = {}
        self._profile_names = []  # 可用的 power profile 名稱清單

        self.main_layout = QVBoxLayout(self)

        # Allocation List
        self.main_layout.addWidget(QLabel("Allocations"))

        self.allocation_list = QListWidget()
        self.main_layout.addWidget(self.allocation_list)

        self.allocation_list.currentTextChanged.connect(
            self.allocation_selected.emit
        )

        # Buttons
        self.delete_button = QPushButton("Delete Allocation")
        self.new_button    = QPushButton("New Allocation")
        self.main_layout.addWidget(self.delete_button)
        self.main_layout.addWidget(self.new_button)

        # Dynamic Editor Area
        self.editor_layout = QVBoxLayout()
        self.main_layout.addLayout(self.editor_layout)

        # Save
        self.save_button = QPushButton("Save Allocation")
        self.main_layout.addWidget(self.save_button)

    # ------------------------------------------------------------------
    # Power profile list（由 main_window 注入）
    # ------------------------------------------------------------------

    def set_profile_names(self, names: list) -> None:
        """Set available power profile names for the combo boxes."""
        self._profile_names = list(names)
        # 如果 editor 已展開，重建 combo
        self._rebuild_combos()

    def _rebuild_combos(self) -> None:
        """Repopulate all existing combos with updated profile list."""
        for port_name, combo in self.inputs.items():
            current = combo.currentText()
            combo.clear()
            combo.addItems(self._profile_names)
            idx = combo.findText(current)
            if idx >= 0:
                combo.setCurrentIndex(idx)

    # ------------------------------------------------------------------
    # Editor
    # ------------------------------------------------------------------

    def clear_editor(self):
        while self.editor_layout.count():
            item = self.editor_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                layout = item.layout()
                while layout.count():
                    child = layout.takeAt(0)
                    if child.widget():
                        child.widget().deleteLater()
        self.inputs = {}

    def load_ports(self, ports, values=None):
        """Build one combo row per active port.

        ports  : list of (port_name, profile_name) or plain port_name strings
        values : dict of {port_name: profile_name} for pre-selection
        """
        values = values or {}
        self.clear_editor()

        for port_info in ports:

            if isinstance(port_info, tuple):
                port_name   = port_info[0]
                port_profile = port_info[1]
                display_text = f"{port_name} [{port_profile}]"
            else:
                port_name    = port_info
                port_profile = ""
                display_text = str(port_info)

            row = QHBoxLayout()
            row.addWidget(QLabel(display_text))

            combo = QComboBox()
            combo.addItems(self._profile_names)
            combo.setEditable(True)  # 可搜尋輸入
            combo.setMaxVisibleItems(8)  # 最多顯示 8 項，不會超出畫面

            # Pre-select: 優先用 values 裡的值，其次用 port 本身的 profile
            preset = values.get(port_name, port_profile)
            idx = combo.findText(str(preset))
            if idx >= 0:
                combo.setCurrentIndex(idx)

            row.addWidget(combo)
            self.editor_layout.addLayout(row)
            self.inputs[port_name] = combo

    # ------------------------------------------------------------------
    # Allocations list
    # ------------------------------------------------------------------

    def load_allocations(self, allocations):
        self.allocation_list.clear()
        self.allocations = allocations or []
        for allocation in self.allocations:
            self.allocation_list.addItem(
                allocation.get("name", "Unnamed")
            )

    # ------------------------------------------------------------------
    # Read values
    # ------------------------------------------------------------------

    def get_allocations(self) -> dict:
        """Return {port_name: profile_name} from current combo selections."""
        return {
            port: combo.currentText()
            for port, combo in self.inputs.items()
        }

    def make_allocation_name(self) -> str:
        """Return a '+'-joined string of selected profile names."""
        return "+".join(self.get_allocations().values())
