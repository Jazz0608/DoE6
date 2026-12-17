# 負載模式設定改進方案

## 🎯 核心問題

**現狀**：負載模式選擇只在「Run All」時出現  
**問題**：用戶不能用「Run Allocation」或「Run Scenario」時設定模式  
**需求**：讓用戶能在任何執行方式前設定負載模式

---

## 🏗️ 設計方案比較

### 方案 A：全局設定 + 顯示當前模式（推薦）

#### 位置
1. **主工具欄添加：「⚙️ Load Mode Settings」按鈕**
   - 位置：在「Generate Scenarios」和「Run Allocation」之間
   - 點擊它可以設定全局負載模式
   - 按鈕旁邊顯示當前模式狀態

2. **設定對話框**
   - 彈出非模態對話框（用戶可以不關閉它就進行操作）
   - 顯示兩個 Radio Button
   - 顯示當前選中的模式
   - 有「Apply」按鈕保存設定
   - 有「Close」按鈕

#### 流程圖

```
主界面
│
├─ 【新增】⚙️ Load Mode Settings 按鈕
│  │
│  └─ 點擊 → 彈出模式設定對話框
│     ├─ ◉ Independent Mode
│     ├─ ○ Ramp-up Mode
│     ├─ [Apply] [Close]
│     └─ 當前模式標籤：「Current: Independent Mode」
│
├─ 其他按鈕保持不變
│  ├─ Run Allocation
│  ├─ Run Scenario
│  └─ Run All
│     （都使用全局設定的 self.load_mode）
│
└─ 狀態欄（新增）
   └─ 顯示：「Load Mode: Independent Mode」
```

#### 使用流程

```
1. 點擊「⚙️ Load Mode Settings」
   ↓
2. 看到對話框
   ◉ Independent Mode
   ○ Ramp-up Mode
   [Apply] [Close]
   ↓
3. 選擇模式 → 點擊「Apply」
   ↓
4. 對話框保留開著，主界面顯示「Load Mode: Ramp-up Mode」
   ↓
5. 點擊「Run All」（或其他執行方式）
   → 自動使用已設定的 Ramp-up Mode
   → 【不再彈出選擇對話框】
   ↓
6. 完成測試
```

#### 實施位置

| 項目 | 位置 | 修改內容 |
|------|------|---------|
| **1. 全局變數** | `MainWindow.__init__()` | 添加 `self.load_mode = "independent"` |
| **2. 按鈕** | `MainWindow.__init__()` | 在 button_layout 中添加「⚙️ Load Mode Settings」按鈕 |
| **3. 方法** | `MainWindow` 類末尾 | 添加 `def set_load_mode(self)` 方法 |
| **4. 狀態標籤** | `MainWindow.__init__()` | 添加 `self.load_mode_label = QLabel(...)` 顯示當前模式 |
| **5. 修改執行方法** | `run_allocation()`, `run_scenario()`, `run_all()` | 移除對話框，使用 `self.load_mode` |
| **6. 傳遞參數** | `execute_by_name()` 調用 | 改用 `load_mode=self.load_mode` |

---

### 方案 B：Run 前的預備畫面

#### 位置
1. **每個執行方式前添加一個「預備」對話框**
   - Run Allocation → 預備對話框（選擇模式）
   - Run Scenario → 預備對話框（選擇模式）
   - Run All → 預備對話框（選擇模式）

#### 優缺點
✅ 每次都可以選擇  
❌ 重複操作（每次都要選一遍）  
❌ 用戶容易遺忘之前的選擇

---

### 方案 C：設定菜單

#### 位置
1. **添加菜單欄**
   - File → Load Mode Settings
   - 或在頂部添加「Settings」菜單

#### 優缺點
✅ 專業感  
❌ 用戶可能找不到  
❌ 額外複雜度

---

## 📊 推薦方案：方案 A（全局設定）

### 為什麼選方案 A？

✅ **用戶體驗最好**
- 設定一次，到處使用
- 狀態始終可見

✅ **代碼改動最少**
- 只需 ~100 行新增代碼
- 其他方法改動最小（只改參數傳遞）

✅ **符合用戶習慣**
- 像大多數 IDE 一樣的設定方式
- 用戶熟悉的交互模式

✅ **靈活性高**
- 用戶可以隨時改變全局設定
- 無需重啟應用

---

## 🛠️ 方案 A 的具體實施

### 1️⃣ 修改 MainWindow.__init__()

#### 位置
第 54-62 行

#### 新增內容

```python
def __init__(self):
    super().__init__()

    self.execution_service = ExecutionService()
    
    self.ports = []
    self.allocations = {}
    
    # 【新增】全局負載模式設定
    self.load_mode = "independent"  # 預設值
    
    # ... 其他初始化代碼 ...
    
    # 【新增】狀態欄
    self.status_load_mode = QLabel("Load Mode: Independent")
    # 將其添加到底部狀態欄
```

---

### 2️⃣ 添加工具欄按鈕

#### 位置
第 93-110 行（button_layout 部分）

#### 新增內容

```python
for text, func in [
    ("Add Port", self.add_port),
    # ... 其他按鈕 ...
    ("🔍 Check Device Status", self.check_device_status),
    
    # 【新增】負載模式設定按鈕
    ("⚙️ Load Mode Settings", self.set_load_mode),
    
    ("Generate Scenarios", self.gen),
    ("Run Allocation", self.run_allocation),
    # ...
]:
```

---

### 3️⃣ 添加 set_load_mode() 方法

#### 位置
`MainWindow` 類末尾（在所有其他方法之後）

#### 新增內容

```python
def set_load_mode(self):
    """【新增】全局設定負載模式（彈出非模態對話框）"""
    from PyQt6.QtWidgets import QDialog, QVBoxLayout, QRadioButton, QButtonGroup, QPushButton, QLabel
    
    load_mode_dialog = QDialog(self)
    load_mode_dialog.setWindowTitle("Load Mode Settings")
    load_mode_dialog.setModal(False)  # ← 非模態（用戶可以不關閉它）
    
    layout = QVBoxLayout()
    
    title_label = QLabel("Select Global Load Test Mode:")
    layout.addWidget(title_label)
    
    button_group = QButtonGroup()
    
    radio_independent = QRadioButton("Independent Mode (25%→卸載→50%→卸載→75%→卸載→100%)")
    radio_independent.setChecked(self.load_mode == "independent")
    button_group.addButton(radio_independent, 0)
    layout.addWidget(radio_independent)
    
    radio_ramp_up = QRadioButton("Ramp-up Mode (25%→保持→50%→保持→75%→保持→100%)")
    radio_ramp_up.setChecked(self.load_mode == "ramp_up")
    button_group.addButton(radio_ramp_up, 1)
    layout.addWidget(radio_ramp_up)
    
    def apply_mode():
        self.load_mode = "independent" if button_group.checkedId() == 0 else "ramp_up"
        self.status_load_mode.setText(f"Load Mode: {self.load_mode.replace('_', '-').title()}")
        load_mode_dialog.accept()
    
    btn_apply = QPushButton("Apply")
    btn_apply.clicked.connect(apply_mode)
    layout.addWidget(btn_apply)
    
    btn_close = QPushButton("Close")
    btn_close.clicked.connect(load_mode_dialog.reject)
    layout.addWidget(btn_close)
    
    load_mode_dialog.setLayout(layout)
    load_mode_dialog.exec()
```

---

### 4️⃣ 修改 run_allocation(), run_scenario(), run_all()

#### 當前狀況

```python
# 現在每個方法內部都有
load_mode_dialog = QDialog(...)  # ← 彈出對話框讓用戶選擇
if load_mode_dialog.exec_() == QDialog.Accepted:
    selected_mode = "independent" if button_group.checkedId() == 0 else "ramp_up"
```

#### 改為

```python
# 直接使用全局設定
selected_mode = self.load_mode
```

#### 具體位置

| 方法 | 行號範圍 | 修改內容 |
|------|---------|---------|
| `run_allocation()` | ~683-760 | 移除模式選擇對話框，使用 `self.load_mode` |
| `run_scenario()` | ~761-850 | 移除模式選擇對話框，使用 `self.load_mode` |
| `run_all()` | ~1155-1300 | 移除模式選擇對話框，使用 `self.load_mode` |

---

### 5️⃣ 傳遞參數

#### 在所有 `execute_by_name()` 調用處

**改前**：
```python
results, _, _ = self.execution_service.execute_by_name(
    ports=self.ports,
    allocations=self.allocations,
    scenario_name=scenario_name,
    allocation_name=allocation_name,
    progress_callback=worker._on_progress,
    provided_no_load_data=no_load_data,
    load_mode=getattr(worker, '_load_mode', 'independent'),
)
```

**改後**：
```python
results, _, _ = self.execution_service.execute_by_name(
    ports=self.ports,
    allocations=self.allocations,
    scenario_name=scenario_name,
    allocation_name=allocation_name,
    progress_callback=worker._on_progress,
    provided_no_load_data=no_load_data,
    load_mode=self.load_mode,  # ← 直接使用全局設定
)
```

---

## 📝 修改清單

### 新增文件
- 無

### 修改文件
- `drivers/gui/main_window.py` 只需修改

### 修改項目

| # | 位置 | 類型 | 修改內容 | 行數 |
|---|------|------|---------|------|
| 1 | `__init__()` 開始 | 新增 | 添加 `self.load_mode = "independent"` | +1 |
| 2 | `__init__()` button_layout | 新增 | 添加「⚙️ Load Mode Settings」按鈕 | +1 |
| 3 | `__init__()` 末尾 | 新增 | 添加 `self.status_load_mode` 標籤 | +2 |
| 4 | `run_allocation()` | 移除 | 刪除模式選擇對話框邏輯 | -40 |
| 5 | `run_scenario()` | 移除 | 刪除模式選擇對話框邏輯 | -40 |
| 6 | `run_all()` | 移除 | 刪除模式選擇對話框邏輯 | -40 |
| 7 | 所有 execute_by_name() | 修改 | 改用 `self.load_mode` 傳遞 | +3 |
| 8 | 類末尾 | 新增 | 添加 `def set_load_mode()` 方法 | +50 |
| **合計** | | | | **~130 行** |

---

## 🎨 UI 效果預覽

### 主界面（改進後）

```
┌─────────────────────────────────────────────────────────┐
│ DOE6                                                 [_][□][X] │
├─────────────────────────────────────────────────────────┤
│                                                         │
│ Product Name: [____________]                           │
│ Total Power:  [90__________]                           │
│                                                         │
│ Ports: [Port List]                                     │
│ [ Add Port ] [ Edit Port ] [ Delete Port ]             │
│ [ Manage Power Profiles ] [ Manage Devices ]           │
│ [ 🔍 Check Device Status ]                            │
│ [ ⚙️ Load Mode Settings ] ← 【新增】                 │
│ [ Generate Scenarios ] [ Run Allocation ]             │
│ [ Run Scenario ] [ Run All ]                          │
│                                                         │
│ ┌─ Scenarios ───────────┐  ┌─ Allocations ──────────┐ │
│ │ [Scenario 1]          │  │ [Alloc 1]              │ │
│ │ [Scenario 2]          │  │ [Alloc 2]              │ │
│ └───────────────────────┘  └────────────────────────┘ │
│                                                         │
├─────────────────────────────────────────────────────────┤
│ Load Mode: Independent Mode ← 【新增】狀態顯示        │
└─────────────────────────────────────────────────────────┘
```

### 設定對話框（點擊「⚙️ Load Mode Settings」後）

```
┌────────────────────────────────────────┐
│ Load Mode Settings                 [X] │
├────────────────────────────────────────┤
│                                        │
│ Select Global Load Test Mode:          │
│                                        │
│ ◉ Independent Mode                     │
│   (25%→卸載→50%→卸載→75%→卸載→100%) │
│                                        │
│ ○ Ramp-up Mode                        │
│   (25%→保持→50%→保持→75%→保持→100%)│
│                                        │
│        [ Apply ]  [ Close ]            │
│                                        │
│ Current: Independent Mode              │
│                                        │
└────────────────────────────────────────┘
```

---

## ✅ 優勢總結

| 優勢 | 說明 |
|------|------|
| **一次設定，到處使用** | 設定一次全局模式，所有執行方式都用 |
| **用戶體驗好** | 狀態始終可見，不會遺忘 |
| **代碼改動少** | 只需 ~130 行改動 |
| **向下相容** | 不影響現有功能 |
| **靈活可調** | 任何時候可以改變設定 |

---

## ❓ 您同意這個方案嗎？

如果同意，我會按以下順序執行：

1. ✏️ 修改 `MainWindow.__init__()`：添加全局變數和按鈕
2. ✏️ 修改 `run_allocation()`：移除模式對話框
3. ✏️ 修改 `run_scenario()`：移除模式對話框
4. ✏️ 修改 `run_all()`：移除模式對話框
5. ✏️ 添加 `set_load_mode()` 方法
6. ✏️ 修改所有 `execute_by_name()` 調用：使用全局設定
7. ✅ 驗證編譯
8. ✅ 測試執行流程

**請確認或建議修改！**
