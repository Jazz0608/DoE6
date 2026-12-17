# GUI 執行流程詳解

## 核心問題答案

| 問題 | 答案 |
|------|------|
| **只有按 RUN ALL 才會彈出選擇嗎?** | ✅ 是 |
| **選了會不會就開始測試?** | ✅ 是 |

---

## 完整流程圖

```
用戶界面
│
├─ 點擊 "Run All" 按鈕
│  │
│  └─ 檢查是否有 allocations
│     ├─ 無 → 警告訊息 → 返回（不執行）
│     └─ 有 ↓
│
├─ 彈出「Load Test Mode Selection」對話框
│  │  ┌────────────────────────────┐
│  │  │ Select Load Test Mode:     │
│  │  │ ◉ Independent Mode         │
│  │  │ ○ Ramp-up Mode             │
│  │  │        [OK]                │
│  │  └────────────────────────────┘
│  │
│  ├─ 用戶取消 → 返回（不執行）
│  └─ 用戶選擇 + 點擊 OK ↓
│
├─ 建立進度視窗
│  │  ┌────────────────────────────┐
│  │  │ Execution Progress         │
│  │  │ [測試進行中...]            │
│  │  └────────────────────────────┘
│  │
│  └─ 【立即顯示】進度視窗 ↓
│
├─ 開始後臺執行線程
│  │
│  ├─ 預先捕獲 NO_LOAD 基準數據
│  │  │
│  │  ├─ 連接 KT002
│  │  ├─ 連接 Chroma
│  │  ├─ 連接 WT310
│  │  └─ 讀取空載功率
│  │
│  ├─ 【迴圈】執行每個 scenario + allocation
│  │  │
│  │  ├─ 顯示進度（更新 GUI）
│  │  │
│  │  ├─ 根據 load_mode 執行測試
│  │  │  ├─ load_mode="independent": 每個載點前後卸載
│  │  │  └─ load_mode="ramp_up": 電流逐步累加
│  │  │
│  │  ├─ 收集結果
│  │  │
│  │  └─ 【清理】hardware cleanup（allocation 間隔 10s）
│  │
│  ├─ 生成報表
│  │  ├─ 導出 CSV
│  │  └─ 導出 Excel
│  │
│  └─ 完成測試 ↓
│
├─ 更新進度視窗：「測試完成」
│
└─ 顯示最終結果（結果表格）
```

---

## 🎬 時間線

### T0：用戶點擊 "Run All"

```
時間戳：用戶操作
事件：點擊 GUI 中的 "Run All" 按鈕
狀態：主 UI 仍然響應
```

### T0+100ms：檢查 allocations

```
時間戳：T0 + 100ms
事件：檢查是否有可執行的 allocations
結果：
  ✓ 有 → 繼續
  ✗ 無 → 警告訊息 + 返回
```

### T0+200ms：彈出模式選擇對話框

```
時間戳：T0 + 200ms
事件：彈出「Load Test Mode Selection」對話框
UI 狀態：對話框【模態】（主 UI 被凍結，無法操作）
```

### T0+300ms：用戶選擇

```
時間戳：T0 + 300ms ~ T0 + N秒
事件：用戶選擇模式 + 點擊 OK（或取消）
選項：
  ✓ 選擇 + OK → 繼續
  ✗ 取消 → 返回到主 UI
```

### T0+1000ms：進度視窗【立即顯示】

```
時間戳：T0 + 1000ms（點擊 OK 後立即）
事件：進度視窗彈出並【立即可見】
UI 狀態：進度視窗【非模態】（用戶可以拖動、縮小窗口）

此時【後臺線程已經啟動】，測試開始執行
```

### T0+1100ms ~ T0+?：後臺執行

```
時間戳：T0 + 1100ms ~ 完成
事件：後臺線程執行測試
UI 更新：進度視窗即時顯示進度
  - 預先捕獲 NO_LOAD
  - 執行每個 combo
  - 更新進度條
  - 顯示日誌
```

### T0+N秒：測試完成

```
時間戳：T0 + N秒（取決於 combo 數量）
事件：所有測試完成，生成報表
UI 更新：
  - 進度視窗顯示「完成」
  - 自動彈出結果表格
  - 生成報表位置提示
```

---

## 代碼流程分析

### 位置 1：Load Test Mode Selection 對話框

**代碼**（main_window.py 第 886-915 行）：

```python
load_mode_dialog = QDialog(self)
load_mode_dialog.setWindowTitle("Load Test Mode Selection")
load_mode_dialog.setModal(True)  # ← 對話框是【模態】的

# ... 創建 Radio Button ...

if load_mode_dialog.exec_() == QDialog.Accepted:
    selected_mode = "independent" if button_group.checkedId() == 0 else "ramp_up"
else:
    return  # 用戶取消，不執行
```

**特點**：
- `setModal(True)` 表示對話框【模態】
- `exec_()` 會阻止用戶操作其他 UI 元素
- 用戶必須選擇 + 點擊 OK 或取消

---

### 位置 2：進度視窗建立 + 顯示

**代碼**（main_window.py 第 918 行）：

```python
# 建立進度視窗
progress_dlg = ExecutionProgressDialog(self)

# ... 其他初始化 ...

thread.start()  # ← 【後臺線程啟動】
progress_dlg.exec()  # ← 進度視窗【立即顯示】並【開始接收更新】
```

**特點**：
- 進度視窗建立後【立即顯示】
- `thread.start()` 啟動後臺執行線程
- 後臺線程開始執行測試
- 進度視窗實時顯示進度（非阻塞）

---

### 位置 3：後臺線程開始執行

**代碼**（main_window.py 第 1120-1130 行）：

```python
def run_all_jobs():
    logger = self.execution_service._log
    
    # 【第一步】預先捕獲 NO_LOAD
    no_load_data = self.execution_service._capture_no_load_baseline(ports=self.ports)
    
    # 【第二步】開始執行測試
    for job_idx, (scenario_name, allocation) in enumerate(all_jobs):
        # 【關鍵】傳遞 load_mode 到執行服務
        results, _, _ = self.execution_service.execute_by_name(
            ports=self.ports,
            allocations=self.allocations,
            scenario_name=scenario_name,
            allocation_name=allocation_name,
            progress_callback=worker._on_progress,  # ← 實時更新進度
            load_mode=getattr(worker, '_load_mode', 'independent'),  # ← 【根據用戶選擇】
        )
```

**特點**：
- 後臺線程【立即開始執行】
- 通過 `progress_callback` 實時更新 GUI
- `load_mode` 根據用戶選擇動態設置

---

## 🎯 關鍵時間點

| 時間 | 事件 | UI 狀態 |
|------|------|--------|
| T0 | 點擊 Run All | 主 UI 響應 |
| T0+200ms | 模式選擇對話框彈出 | 對話框【模態】，主 UI 凍結 |
| T0+1000ms | 點擊 OK | 進度視窗彈出，測試【立即開始】 |
| T0+1100ms | 後臺測試開始 | 進度視窗實時更新 |
| T0+?秒 | 測試完成 | 結果表格彈出 |

---

## ⚡ 重要細節

### 1. 對話框是【模態】的

```
模態（Modal）= 用戶必須完成對話框操作才能返回主 UI

flow:
  用戶選擇模式 → 點擊 OK → 對話框關閉 → 程序繼續
              or 點擊取消 → 對話框關閉 → 程序返回（不執行）
```

### 2. 進度視窗是【非模態】的

```
非模態（Non-Modal）= 用戶可以自由操作其他 UI 元素

flow:
  進度視窗顯示 → 用戶可以拖動、縮小、移動窗口
  → 後臺線程繼續執行測試
  → 進度視窗實時更新
  → 完成後自動關閉並彈出結果
```

### 3. 選了就開始測試

```python
thread.start()           # ← 【立即啟動後臺線程】
progress_dlg.exec()      # ← 進度視窗【立即顯示】

# 【沒有】"確認" 或 "準備開始" 的額外步驟
# 測試【馬上開始】
```

---

## 📊 執行狀態圖

```
           ┌─────────────────────────┐
           │  用戶點擊 Run All       │
           └────────────┬────────────┘
                        │
                        ▼
           ┌─────────────────────────┐
           │ 檢查 allocations        │
           │ (有效 ✓ / 無效 ✗)      │
           └────────────┬────────────┘
                        │
              ┌─────────┴─────────┐
              ▼                   ▼
         ✓ 有有效              ✗ 無
              │               allocation
              ▼                  │
         ┌─────────────────────┐ │
         │ 彈出模式選擇對話框   │ │
         │ 【阻塞】主 UI       │ │
         └────────────┬────────┘ │
                      │          │
            ┌─────────┴─────────┐ │
            ▼                   ▼ ▼
       ✓ OK                  ✗ 取消/警告
            │                   │
            ▼                   ▼
      ┌────────────────┐   ┌─────────────┐
      │ 建立進度視窗    │   │ 返回主 UI   │
      │ 啟動後臺線程    │   └─────────────┘
      │ 【非阻塞】      │
      └────────┬───────┘
               │
               ▼
      ┌────────────────────────┐
      │ 【立即開始執行測試】     │
      │ - 預先捕獲 NO_LOAD      │
      │ - 執行 scenario 迴圈    │
      │ - 生成報表              │
      └────────┬───────────────┘
               │
               ▼ (實時更新進度)
      ┌────────────────────────┐
      │ 進度視窗更新             │
      │ 顯示進度、日誌           │
      └────────┬───────────────┘
               │
               ▼ (測試完成)
      ┌────────────────────────┐
      │ 結果表格彈出             │
      │ 報表生成完成             │
      └────────────────────────┘
```

---

## ✨ 用戶體驗流程

### 快速流程（用戶視角）

```
1. 點擊「Run All」
   ↓ [~200ms]
2. 看到「Load Test Mode Selection」對話框
   ↓ [用戶選擇 ~1000ms]
3. 點擊「OK」
   ↓ [立即]
4. 看到「Execution Progress」窗口彈出
   ↓ [實時更新進度]
5. 窗口【自動關閉】，看到結果表格
   ↓
6. 完成！
```

### 完整時間（估計）

```
選擇對話框等待時間：~0-60秒（取決於用戶速度）
  + 後臺執行時間：~30-300秒（取決於 combo 數量和模式）
  = 總耗時：~30-360秒（1-6 分鐘）
```

---

## 🔧 技術細節

### 後臺線程 vs GUI 線程

```python
# GUI 線程（主線程）
click_run_all()
    ↓
show_dialog()      # ← 阻塞等待用戶選擇
    ↓
create_progress()  # ← 建立進度視窗
    ↓
thread.start()     # ← 啟動後臺線程
    ↓
progress_dlg.exec()  # ← GUI 線程進入事件迴圈

# 後臺線程
execute_tests()    # ← 並行執行
    ↓
emit_signal()      # ← 發送信號給 GUI 線程
    ↓
progress_callback()  # ← GUI 線程接收並更新
```

### 信號流

```python
worker.result_ready.connect(progress_dlg.on_result_ready)
# 後臺線程：worker.result_ready.emit(result)
#    ↓ 信號傳遞
# GUI 線程：progress_dlg.on_result_ready(result)
#    ↓
# 進度視窗更新
```

---

## 📌 總結

✅ **只有按 Run All 才會彈出選擇** ← 是的  
✅ **選了會不會就開始測試** ← 是的，立即開始  

具體流程：
1. 點擊「Run All」→ 彈出模式選擇對話框【模態】
2. 選擇模式 + 點擊「OK」→ 進度視窗【立即彈出】
3. 後臺線程【立即開始執行】根據選定的 load_mode
4. 進度視窗【實時更新】進度
5. 測試完成 → 自動彈出結果表格

**沒有**「確認開始」或「準備開始」的額外步驟。選了就直接開始！
