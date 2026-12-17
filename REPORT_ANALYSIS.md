# 測試報告分析

**測試時間**: 2026-12-15 12:55:57  
**測試組合**: C1+C2+C3+A1 (PD30+PD20+BC5v1.5A+BC5v1.5A)

## 1️⃣ 為什麼產出兩份報告？

### 根本原因
導出邏輯被執行了**兩次**：
1. **execute_by_name() 內部導出** (line 1095-1119)
   - 生成第一份 CSV/Excel
2. **main_window.run_all() 再次導出** (line 985-1013)  
   - 生成第二份 CSV/Excel

### 文件清單
```
✅ 20261215_125557_C1_C2_C3_A1_PD30_PD20_BC5v1.5A_BC5v1.5A.csv    ← 第1份 (execute_by_name)
✅ 20261215_125557_C1_C2_C3_A1_PD30_PD20_BC5v1.5A_BC5v1.5A.xlsx   ← 第1份 (execute_by_name)
✅ 20261215_125558_C1_C2_C3_A1_AllScenarios.xlsx                    ← 第2份 (run_all)
✅ 20261215_125558_C1_C2_C3_A1_PD30_PD20_BC5v1.5A_BC5v1.5A.csv    ← 第2份 (run_all)
```

### 修復方案

**選項 A：移除 execute_by_name 中的導出**
```python
# 在 execute_by_name() 中刪除導出邏輯
# 只在 main_window 中導出
# 優點：避免重複
# 缺點：execute_by_name 變得不完整
```

**選項 B：移除 main_window 中的導出**
```python
# 在 run_all() 中刪除導出邏輯
# 只使用 execute_by_name 的結果
# 優點：execute_by_name 自給自足
# 缺點：無法做多 scenario 合併報告
```

**選項 C：檢查條件避免重複** (推薦)
```python
# 在 main_window 中判斷：
# 如果是 run_all，才執行導出
# 如果是 run_scenario/run_allocation，不導出（已在 execute_by_name 完成）
```

---

## 2️⃣ 為什麼沒有 NO_LOAD 數據？

### 根本原因
**你執行的是 "Run Scenario" 或 "Run Allocation"，而不是 "Run All"**

日誌分析：
```
✅ Using load mode: ramp_up              ← execute_by_name 層級
✅ execute_by_name: scenario=...         ← 直接執行
❌ Pre-capturing NO_LOAD baseline        ← 無此日誌（只在 run_all 有）
```

### NO_LOAD 邏輯
- **run_all()**: 在所有 job 開始前，調用 `_capture_no_load_baseline()` 一次
- **run_scenario()/run_allocation()**: 沒有 NO_LOAD 邏輯

### 完整數據流

**Run All** 的流程：
```
1. 捕獲 NO_LOAD 數據 ← 關鍵差別
2. 執行第 1 個 scenario/allocation
3. 執行第 2 個 scenario/allocation
4. ... (多個組合)
5. 導出合併報告
```

**Run Scenario** 的流程：
```
1. 直接執行 execute_by_name()
2. ❌ 沒有 NO_LOAD 步驟
3. 導出報告
```

### 數據驗證

**實際測量值**：
```
✅ C1 PD30:   wt310_power = 13.989~60.72W (正常)
✅ C2 PD20:   wt310_power = 13.989~60.72W (正常)
✅ C3 BC5v1.5A: wt310_power = 13.989~60.72W (正常)
✅ A1 BC5v1.5A: wt310_power = 13.989~60.72W (正常)

❌ 沒有 NO_LOAD 行 (load_pct=0, wt310_power≈0)
```

### 修復方案

**方案 1：使用 "Run All"**
```
只要選用 "Run All" 而不是 "Run Scenario"，就會自動捕獲 NO_LOAD
```

**方案 2：在 run_scenario() 中添加 NO_LOAD**
```python
# 在 run_scenario() 開始處添加
no_load_data = self.execution_service._capture_no_load_baseline(
    ports=self.ports
)
```

**方案 3：在 execute_by_name() 中判斷是否需要 NO_LOAD**
```python
# 添加參數
def execute_by_name(
    self,
    ...,
    capture_no_load=False  # 【新增】
):
    if capture_no_load:
        no_load_data = self._capture_no_load_baseline()
        # 使用 no_load_data
```

---

## 3️⃣ 建議

### 立即行動
1. **使用 "Run All" 按鈕**代替 "Run Scenario"
   - 自動包含 NO_LOAD 數據
   - 避免重複導出

2. **檢查報告數據質量**
   - ✅ 測量值完整
   - ✅ 設備正常工作
   - ✅ 負載模式已應用 (ramp_up mode)
   - ⚠️ 只缺 NO_LOAD 基準行

### 中期改進
1. 修復重複導出問題 (方案 C)
2. 為 run_scenario() 添加 NO_LOAD 邏輯
3. 優化報告命名（避免重複文件名衝突）

### 長期優化
1. 統一導出邏輯到單一位置
2. 添加用戶選項：「是否包含 NO_LOAD」
3. 改進報告合併策略

---

## 4️⃣ 結論

✅ **程式修改（Load Mode）工作正常**
- ✅ load_mode 正確讀取和使用 (ramp_up mode)
- ✅ 所有設備正常通訊
- ✅ 測量數據完整

⚠️ **兩份報告 + 無 NO_LOAD 是已知問題**
- 【非】我的修改引起
- 【是】既有的設計缺陷
- 【可】通過使用 "Run All" 規避

🎯 **建議：使用 "Run All" 而不是 "Run Scenario"**
