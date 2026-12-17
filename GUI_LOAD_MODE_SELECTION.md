# GUI 負載模式選擇介面

## ✅ 已實施

是的，GUI 中已經添加了負載模式選擇。

---

## 🖥️ 使用流程

### 步驟 1：點擊 "Run All" 按鈕

在 DoE6 GUI 主視窗中找到 **"Run All"** 按鈕，點擊它。

```
┌─────────────────────────────────────────────────┐
│ DoE6 Main Window                            [X] │
├─────────────────────────────────────────────────┤
│                                                 │
│  Scenarios:  [Scenario 1]  [Scenario 2]  ...   │
│  Allocations: [Alloc 1]  [Alloc 2]  ...        │
│                                                 │
│  Buttons:                                       │
│  [ Run Allocation ]  [ Run Scenario ]           │
│  [ Run All ]  ← 點擊這裡                        │
│                                                 │
└─────────────────────────────────────────────────┘
```

---

### 步驟 2：選擇負載測試模式

點擊 "Run All" 後，會彈出一個對話框：

```
╔═══════════════════════════════════════════════╗
║ Load Test Mode Selection                      ║
╠═══════════════════════════════════════════════╣
║                                               ║
║ Select Load Test Mode:                        ║
║                                               ║
║ ◉ Independent Mode                            ║
║   (25%→卸載→50%→卸載→75%→卸載→100%)          ║
║                                               ║
║ ○ Ramp-up Mode                                ║
║   (25%→保持→50%→保持→75%→保持→100%)          ║
║                                               ║
║               [ OK ]                          ║
║                                               ║
╚═══════════════════════════════════════════════╝
```

---

### 步驟 3：選擇模式並點擊 OK

#### 選項 1：獨立測試模式（推薦新手）

```
◉ Independent Mode (25%→卸載→50%→卸載→75%→卸載→100%)
  ✓ 每個載點獨立測試
  ✓ 測試結果穩定一致
  ✓ 容易定位問題
```

#### 選項 2：漸進式負載模式（高級用戶）

```
○ Ramp-up Mode (25%→保持→50%→保持→75%→保持→100%)
  ✓ 模擬實際使用場景
  ✓ 測試熱穩定性
  ✓ 測試時間快
```

然後點擊 **OK** 按鈕。

---

## 📊 兩種模式的 GUI 表示

### 模式 1：Independent Mode 流程圖

```
開始
  ↓
電流: 0A ──→ 加載 25% ──→ 讀取 ──→ 卸載 ↓
              (3.5s)              (0.5s)
電流: 0A ──→ 加載 50% ──→ 讀取 ──→ 卸載 ↓
              (3.5s)              (0.5s)
電流: 0A ──→ 加載 75% ──→ 讀取 ──→ 卸載 ↓
              (3.5s)              (0.5s)
電流: 0A ──→ 加載100% ──→ 讀取 ──→ 卸載 ↓
              (3.5s)              (0.5s)
結束
```

**總時間**：14s / PDO 組合

---

### 模式 2：Ramp-up Mode 流程圖

```
開始
  ↓
電流: 0A ──→ 加載到 25% ──→ 讀取 ──→ 保持 25% ↓
             (3.0s)              (不卸載)
電流: 25%A ──→ 加載到 50% ──→ 讀取 ──→ 保持 50% ↓
              (增量 3.0s)          (不卸載)
電流: 50%A ──→ 加載到 75% ──→ 讀取 ──→ 保持 75% ↓
              (增量 3.0s)          (不卸載)
電流: 75%A ──→ 加載到100% ──→ 讀取 ──→ 卸載 ↓
              (增量 3.0s)          (測試結束)
結束
```

**總時間**：12.5s / PDO 組合（快 10%）

---

## 🎯 選擇建議

### 選 Independent Mode 當：

✅ **第一次使用 DoE6**
- 界面清晰易懂
- 結果容易理解

✅ **快速定位問題**
- 每個載點獨立
- 失敗點明確

✅ **標準化測試**
- 生產驗收
- 質量檢查

✅ **結果需要重複性**
- 多次運行結果一致
- 便於對比

---

### 選 Ramp-up Mode 當：

✅ **深度可靠性測試**
- 測試熱穩定性
- 長期運行可靠性

✅ **模擬實際使用**
- 用戶從 0 開始，逐步提高負載
- 更接近真實場景

✅ **測試熱應力**
- 觀察系統在漸進升溫下的表現
- 發現溫度相關問題

✅ **時間有限**
- 測試時間快 10%
- 多 combo 時節省時間

---

## 📝 實施代碼位置

**文件**：`drivers/gui/main_window.py`  
**方法**：`run_all()`  
**行號**：約 880-920

```python
# 【新增】負載模式選擇對話框
load_mode_dialog = QDialog(self)
load_mode_dialog.setWindowTitle("Load Test Mode Selection")
load_mode_dialog.setModal(True)

# 創建 Radio Button
radio_independent = QRadioButton("Independent Mode ...")
radio_ramp_up = QRadioButton("Ramp-up Mode ...")

# 顯示對話框
if load_mode_dialog.exec_() == QDialog.Accepted:
    selected_mode = "independent" if button_group.checkedId() == 0 else "ramp_up"
```

---

## 🔄 執行流程

```
GUI 點擊 "Run All"
         ↓
   ┌─────────────────────────────────┐
   │ 彈出負載模式選擇對話框           │
   │ ○ Independent Mode              │
   │ ○ Ramp-up Mode                  │
   └─────────────────────────────────┘
         ↓ 用戶選擇 + OK
         ↓
   selected_mode = "independent" 或 "ramp_up"
         ↓
   worker._load_mode = selected_mode
         ↓
   execute_by_name(..., load_mode=selected_mode)
         ↓
   execution_service.execute(..., load_mode=selected_mode)
         ↓
   【根據 load_mode 執行不同邏輯】
         ↓
   生成報表（CSV / Excel）
```

---

## ✨ GUI 特性

| 特性 | 實現 |
|------|------|
| **對話框** | ✅ QDialog（模態） |
| **選擇方式** | ✅ Radio Button（單選） |
| **預設選項** | ✅ Independent（選中） |
| **取消按鈕** | ✅ 支援（返回不執行） |
| **OK 按鈕** | ✅ 支援 |
| **視覺化說明** | ✅ 每個模式顯示流程 |

---

## 📸 GUI 位置示意

```
Main Window
│
├─ Menu Bar
│  └─ File, Edit, View, ...
│
├─ Toolbar
│  └─ [ Check Device ]  [ Generate Scenarios ]
│     [ Run Allocation ]  [ Run Scenario ]
│     [ Run All ] ← 點擊這裡
│
├─ Left Panel
│  ├─ Scenarios Tree
│  └─ Allocations List
│
├─ Center Panel
│  └─ Combo View
│
└─ Right Panel
   └─ Output Logs
```

---

## 🚀 完整使用範例

### 完整流程

1. **啟動 DoE6**
   ```
   python main.py
   ```

2. **準備測試**
   - 加載 scenarios.yaml
   - 加載 devices.yaml
   - 連接硬體（KT002, Chroma, WT310）

3. **點擊 Run All**
   ```
   【彈出負載模式選擇對話框】
   ```

4. **選擇模式**
   ```
   選擇：○ Ramp-up Mode （用於深度測試）
   點擊：[ OK ]
   ```

5. **自動執行**
   ```
   進度視窗顯示：
   - 預先捕獲 NO_LOAD
   - 執行所有 scenarios
   - 生成 CSV / Excel 報表
   ```

6. **查看結果**
   ```
   報表位置：reports/execution_*.xlsx
   ```

---

## ❓ 常見問題

### Q: 如果取消對話框會怎樣？

A: 測試不會執行，GUI 返回到主視窗。

```python
if load_mode_dialog.exec_() == QDialog.Accepted:
    selected_mode = ...
else:
    return  # 用戶取消，不執行
```

---

### Q: 可以在測試中途改變模式嗎？

A: 不可以。模式在點擊 OK 後就固定了。如果想改變，需要重新點擊 "Run All"。

---

### Q: 報表會標記是哪種模式嗎？

A: 目前不會自動標記。可以通過執行日誌看到 "LOAD_MODE: independent" 或 "LOAD_MODE: ramp_up"。

**改進建議**：在報表文件名中添加模式後綴
```
execution_20261112_103000_[Independent].xlsx
execution_20261112_103500_[Ramp-up].xlsx
```

---

## 📌 總結

✅ **已實施**：GUI 中添加了負載模式選擇  
✅ **方式**：彈出式對話框（QDialog）  
✅ **選項**：
- Independent Mode（冷狀態測試）
- Ramp-up Mode（熱狀態測試）  
✅ **流程**：Run All → 選擇模式 → OK → 執行

用戶現在可以根據測試需求選擇最合適的負載模式！
