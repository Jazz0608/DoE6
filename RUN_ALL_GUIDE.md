# Run All 執行指南 - 是否需要先選擇 Scenario?

## ❓ 問題：執行 Run All 前需要先選擇 Scenario 嗎?

## ✅ 答案：**不需要**

### 原因分析

#### Run All 的邏輯 (從代碼看)
```python
def run_all(self):
    if not self.allocations:
        QMessageBox.warning(self, "DOE6", "No allocations defined.")
        return

    # 【關鍵】自動蒐集所有 scenario + allocation 組合
    all_jobs = []
    for scenario_name, alloc_list in self.allocations.items():
        for allocation in alloc_list:
            all_jobs.append((scenario_name, allocation))
    
    # 自動執行所有組合，無需手動選擇
```

#### 核心特點
- ✅ **自動遍歷**: 系統自動收集所有已定義的 scenario 和 allocation
- ✅ **無需選擇**: 不需要在 GUI 中提前勾選或選中任何項目
- ✅ **全量執行**: 執行所有配置的 scenario × allocation 組合

---

## 🎯 三種執行模式對比

### 模式 1: Run Allocation (需要選擇)
```
操作步驟:
1. ✅ 【必須】在 Scenario 列表中選中 1 個 scenario
2. ✅ 【必須】在 Allocation 列表中選中 1 個 allocation
3. 點擊 "Run Allocation" 按鈕
4. 執行單個 allocation

選擇要求: 【強制】必須選擇 scenario 和 allocation
執行範圍: 1 個 scenario × 1 個 allocation
時間: 30-60 分鐘
```

### 模式 2: Run Scenario (需要選擇 Scenario)
```
操作步驟:
1. ✅ 【必須】在 Scenario 列表中選中 1 個 scenario
2. 點擊 "Run Scenario" 按鈕
3. 執行該 scenario 下的所有 allocation

選擇要求: 【強制】必須選擇 scenario (不用選 allocation)
執行範圍: 1 個 scenario × N 個 allocations
時間: 1-2 小時
```

### 模式 3: Run All (無需選擇) ⭐ **最簡單**
```
操作步驟:
1. ❌ 【無需選擇】無需在 GUI 中選中任何項目
2. 點擊 "Run All" 按鈕
3. 自動執行所有 scenario × allocation 組合

選擇要求: 【無需】直接點擊即可
執行範圍: 所有 scenarios × 所有 allocations
時間: 2-3 小時 (完整測試)
```

---

## 💻 GUI 操作指南

### 推薦方式 (最簡單)

```
GUI 主窗口:
┌─────────────────────────────────────────────┐
│ DoE6 Main Window                            │
├─────────────────────────────────────────────┤
│                                             │
│ Scenario List          Allocation Editor   │
│ ├─ kt002_phase6a      ├─ allocation_1    │
│ ├─ scenario_2         ├─ allocation_2    │
│ └─ scenario_3         └─ allocation_3    │
│                                             │
│ 【按鈕】                                    │
│ [Run Allocation]  ← 需要選擇               │
│ [Run Scenario]    ← 需要選擇               │
│ [Run All]         ← ⭐ 無需選擇, 直接點  │
│                                             │
└─────────────────────────────────────────────┘
```

### 步驟 1: 什麼都不選，直接點
```
1. 打開 GUI: python3 run_gui.py
2. ❌ 無需點擊 Scenario 列表
3. ❌ 無需點擊 Allocation 列表
4. ✅ 直接點擊 "Run All" 按鈕
5. 系統會自動遍歷所有配置的 scenario 和 allocation
```

### 步驟 2: 監控執行進度
```
日誌中會看到:
  🔄 Pre-capturing NO_LOAD baseline (once)...
  ✅ NO_LOAD captured: 10.5W
  
  For job_idx in all_jobs:
      [kt002_phase6a] allocation_1 → ✅ SUCCESS
      [kt002_phase6a] allocation_2 → ✅ SUCCESS
      [scenario_2] allocation_1 → ✅ SUCCESS
      ...
  
  ✅ All scenarios completed!
  ✅ CSV report: reports/...csv
  ✅ Excel report: reports/...xlsx
```

---

## 📊 執行流程圖

```
用戶點擊 "Run All"
        ↓
Run All 按鈕檢查 allocations 是否存在
        ↓
【自動】遍歷所有已定義的 scenario:
    for scenario_name in self.allocations.keys():
        for allocation in allocations[scenario_name]:
            # 建立 job: (scenario_name, allocation)
        ↓
【自動】執行所有 jobs (無需手動選擇):
    for job in all_jobs:
        1. 預抓 NO_LOAD 數據 (第一次)
        2. 建立進度對話框
        3. 建立背景執行緒
        4. 執行該 job
        5. 失敗自動重試 (最多 2 次)
        6. 記錄結果
        ↓
【自動】生成合併報告:
    - CSV: 合併所有結果
    - Excel: 所有 scenario 在同一 sheet
        ↓
【顯示】結果摘要視窗
```

---

## ✅ 完整執行命令

### 一鍵執行 (推薦)
```bash
cd /home/pi/Documents/github/DoE6

# 1. 驗證改進已應用
python3 tests/verify_improvements.py

# 2. 啟動 GUI
python3 run_gui.py

# 3. 在 GUI 中:
#    直接點擊 "Run All" 按鈕
#    ✅ 無需先選擇 scenario 或 allocation
#    ✅ 系統會自動遍歷所有配置的組合

# 4. 監控日誌 (另一個終端)
tail -f logs/execution_latest.log | grep -E "Periodic Lua Reset|ERROR|✅"
```

---

## 🔍 源代碼確認

### Run All 的關鍵代碼片段

```python
def run_all(self):
    # 【重點 1】不檢查 scenario_list.currentItem()
    # 不檢查 allocation_list.currentItem()
    
    # 【重點 2】只檢查 self.allocations 是否存在
    if not self.allocations:
        QMessageBox.warning(self, "DOE6", "No allocations defined.")
        return
    
    # 【重點 3】自動遍歷所有 scenario 和 allocation
    all_jobs = []
    for scenario_name, alloc_list in self.allocations.items():
        for allocation in alloc_list:
            all_jobs.append((scenario_name, allocation))
    
    # 【重點 4】無條件執行所有 jobs
    # 無需檢查當前選中的項目
```

### vs Run Allocation (對比)

```python
def run_allocation(self):
    # 【必須選擇】檢查 scenario_list.currentItem()
    scenario_item = self.scenario_list.currentItem()
    if scenario_item is None:
        QMessageBox.warning(self, "DOE6", "No Scenario Selected")
        return
    
    # 【必須選擇】檢查 allocation_list.currentItem()
    allocation_item = self.alloc_editor.allocation_list.currentItem()
    if allocation_item is None:
        QMessageBox.warning(self, "DOE6", "No Allocation Selected")
        return
    
    # 【只執行】當前選中的 1 個 allocation
```

---

## 📋 常見疑問解答

### Q: 點擊 "Run All" 後會執行什麼?
**A**: 
- 自動執行 **所有已定義的 scenario** 下的 **所有 allocation**
- 例如: 如果有 8 個 scenario，每個 2 個 allocation
- 則會執行: 8 × 2 = 16 個 job，逐一執行

### Q: 如何只執行特定的 scenario?
**A**: 
- 使用 "Run Scenario" 模式:
  1. 選擇 1 個 scenario
  2. 點擊 "Run Scenario"
  3. 該 scenario 下的所有 allocation 都會執行

### Q: 如何只執行 1 個特定的 allocation?
**A**: 
- 使用 "Run Allocation" 模式:
  1. 選擇 1 個 scenario
  2. 選擇 1 個 allocation
  3. 點擊 "Run Allocation"
  4. 只執行該 allocation

### Q: Run All 會不會覆蓋之前的結果?
**A**: 
- 不會覆蓋，每次執行生成新的報告檔案:
  ```
  reports/DoE6_scenario_AllScenarios_20261217_140446.csv
  reports/DoE6_scenario_AllScenarios_20261217_140447.xlsx
  ...
  ```

### Q: Run All 可以中途停止嗎?
**A**: 
- 可以，進度視窗有 "Stop" 按鈕
- 點擊後當前 job 完成後會停止

---

## 🎯 建議操作流程

### 快速驗證改進 (1-2 小時)
```
1. python3 run_gui.py
2. 選擇單個 scenario "kt002_phase6a"
3. 點擊 "Run Allocation"
4. 監控 "[Periodic Lua Reset]" 日誌
5. 檢查成功率 >= 85%
```

### 完整驗證改進 (2-3 小時) ⭐ **推薦**
```
1. python3 run_gui.py
2. ❌ 無需選擇任何項目
3. ✅ 直接點擊 "Run All" 按鈕
4. 監控日誌中的 "[Periodic Lua Reset]" 消息
5. 等待所有 scenario 完成
6. 檢查最終成功率 >= 85%
7. 查看生成的 CSV/Excel 報告
```

---

## 📌 最終結論

| 按鈕 | 是否需要選擇 | 執行範圍 | 適用場景 |
|------|------------|--------|---------|
| Run Allocation | ✅ 【必須】選 1 個 scenario + 1 個 allocation | 1 × 1 | 快速測試單個組合 |
| Run Scenario | ✅ 【必須】選 1 個 scenario | 1 × N | 測試單個 scenario |
| **Run All** | **❌ 【無需】無需選擇** | **所有 × 所有** | **完整驗證改進** ⭐ |

---

**結論**: 執行 Run All 時 **無需提前選擇任何 scenario 或 allocation**，直接點擊按鈕即可自動執行所有組合！

