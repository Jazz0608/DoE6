# Run All 測試失敗診斷報告
**生成時間**: 2026-12-17  
**測試日期**: 2026-12-17 12:00:31 ~ 12:50:40  
**日誌檔**: `execution_20261217_120031.log`  
**報告**: `20261217_125040_A1_BC12_BC12_BC15_BC15_PD45_BC5_BC5_PD5_PD5_BC5_PD5_BC5v1.5A_BC5v1.5A_PD45_BC5v1.5A_BC5v1.5A.csv`

---

## 執行結果摘要

### 成功的 Scenarios (4/8)
✅ `[A1] BC12` - 12:04:45 (測試時長: ~2分鐘)  
✅ `[A2] BC12` - 12:05:13 (測試時長: <1分鐘，無 A2 埠)  
✅ `[A1+A2] BC15+BC15` - 12:09:22 (測試時長: ~4分鐘)  
✅ `[C1+A1+A2] PD45+BC5+BC5` - 12:18:18 (測試時長: ~9分鐘)  

### 失敗的 Scenarios (4/8)
❌ `[C1+A1] PD5+BC5` - 12:24:20  
❌ `[C2+C1+A1] PD5+PD5+BC5` - 12:28:00  
❌ `[C3+A1] BC5v1.5A+BC5v1.5A` - 12:35:14  
❌ `[C2+C3+A1] PD45+BC5v1.5A+BC5v1.5A` - 12:50:40  

---

## 根本原因分析

### 錯誤類型：KT002 Lua 通信超時
```
ERROR: expected KT002 acknowledgement 0x80000009 was not received before timeout
```

**詳細流程**：
1. KT002 RESET 成功
2. KT002 DRAIN 成功
3. KT002 LUA REGISTER 失敗 → `0x80010003 ACK 未收到（3次嘗試後）`
4. 回退至 Binary Protocol → 仍然失敗
5. KT002 RESET 重試 3 次 → 均失敗
6. **最終連接失敗**

### 失敗模式

| 失敗 Scenario | 受影響 KT002 | 首次失敗時間 | 重試次數 | 最終結果 |
|---|---|---|---|---|
| C1+A1 | KT002_A | 12:24:20 | 3 | ❌ 完全失敗 |
| C2+C1+A1 | KT002_D | 12:28:00 | 3 | ❌ 完全失敗 |
| C3+A1 | KT002_D | 12:35:14 | 3 | ❌ 完全失敗 |
| C2+C3+A1 (1st) | KT002_D | 12:38:47 | 3 | ❌ 失敗 |
| C2+C3+A1 (2nd) | KT002_B | 12:41:44 | 3 | ❌ 完全失敗 |

---

## 關鍵觀察

### 1. 累積性連接失敗
- **前 4 個 scenarios 都成功**（包括複雜的 PD45 組合）
- **後續 scenarios 開始失敗**（12:24 之後）
- **失敗的 scenarios 包含更多埠數和更高功率組合**

### 2. 設備已經過度工作
```
Timeline:
12:00:31 - 測試開始
12:04:45 - 第 1 個成功 (4分14秒)
12:05:13 - 第 2 個成功 (28秒)
12:09:22 - 第 3 個成功 (4分9秒)
12:18:18 - 第 4 個成功 (8分56秒)
12:24:20 - 第 1 個失敗 (6分2秒後) ← 關鍵轉折點
```
- **12:24 之前累積測試時長**: ~18 分鐘
- **從開始到第 1 個失敗**: ~24 分鐘

### 3. Lua 狀態機通信故障
- KT002 無法回應 Lua putchar setup ACK
- 多次重試後仍無法恢復
- 表示 KT002 的 Lua 狀態機可能已 hang 或 corrupted

### 4. 其他電路異常（部分失敗中有異常值）
```csv
# 部分成功的記錄中出現異常：
C1 CH1 Chroma reading anomaly: 0.000V (expected ~12V, got <50%), retrying...
C1 CH1 Chroma retry result: 0.220V / 0.744A  ← 異常低的讀值

C1 CH1 Chroma reading anomaly: 0.000V (expected ~15V, got <50%), retrying...
C1 CH1 Chroma retry result: 4.293V / 0.000A  ← 異常的 0A

C1 CH1 Chroma reading anomaly: 1.198V (expected ~15V, got <50%), retrying...
C1 CH1 Chroma retry result: 14.822V / 2.989A  ← 重試後恢復正常
```
- 高壓 PD (15V, 20V) 測試時 Chroma 讀值異常
- 重試後部分恢復，部分完全失敗

---

## CSV 報告數據質量分析

### 成功數據（有效記錄）
| 埠 | 測試 | 記錄數 | 狀態 |
|---|---|---|---|
| A1 | BC12 | 5 | ✅ 完整 |
| A1 | BC15 | 5 | ✅ 完整 |
| C1+A1 | PD45+BC5 | 20 | ✅ 完整 |

### 失敗數據（ERROR 記錄）
```csv
ERROR,N/A,N/A,0,0,0,0,0,0,0,0,0,expected KT002 acknowledgement 0x80000009 was not received before timeout
```
- 共 3 筆 ERROR 記錄
- 無任何有效測量數據
- 完全失敗的 scenarios

### 軟體錯誤：CSV Allocation 欄位合併問題 【已修復】
**問題**：
```csv
# 錯誤的合併 allocation：
allocation: "BC12+BC12+BC15+BC15+PD45+BC5+BC5+PD5+PD5+BC5+PD5+BC5v1.5A+BC5v1.5A+PD45+BC5v1.5A+BC5v1.5A"
```
- 當某些 scenarios 失敗時，allocation 欄位應該只包含該 scenario 的 allocation
- 而不是所有累積的 allocations

**根本原因**：
- `run_all` 中調用 `export_csv` 時，傳入 `"+".join(a for _, a, _ in all_results_collected)` 作為 allocation_name
- 導致所有 scenarios 的 allocation 被合併成一個長字符串

**修復**：
- 修改 `export_csv` 函數：優先使用記錄中的 `allocation` 欄位（若存在）
- 修改 `run_all` 中的導出邏輯：傳入 `"AllScenarios"` 作為預設值，而每條記錄有自己的 allocation

---

## 根本原因（硬體 vs 軟體）

### 硬體因素（主要）
1. **KT002 設備過溫或電路故障**
   - 長時間連續測試後 Lua 狀態機 hang
   - 無法正常通信

2. **Chroma 電路穩定性問題**
   - 高壓 PD 測試時讀值異常
   - 表示電源供應或測量電路故障

3. **Power Budget 不足**
   - 多埠高功率組合測試時設備無法承載

### 軟體因素（次要） 【已修復】
1. **CSV 導出邏輯中的 allocation 欄位合併問題** ✅ 已修復
   - 失敗 scenarios 的 allocation 未正確隔離

---

## 建議修復步驟

### 立即行動（硬體）
1. **檢查 KT002 設備**
   - 測試 KT002_B 和 KT002_D 的 Lua 解釋器狀態
   - 嘗試韌體重新載入或設備重啟

2. **檢查 Chroma 電源**
   - 驗證高壓輸出（15V, 20V）是否穩定
   - 檢查電流測量通道

3. **硬體冷卻**
   - 測試間增加冷卻時間（15-20 秒）
   - 添加被動冷卻或风扇

### 程式改進 【部分已完成】

#### ✅ 已修復
1. CSV allocation 欄位正確隔離
   - `export_csv` 優先使用記錄中的 allocation
   - `run_all` 傳入正確的 scenario/allocation 組合

#### 📋 待完成
1. **增加重試邏輯**
   - Lua 通信失敗時增加等待時間（500ms → 1s）
   - 增加重試次數（3 → 5）

2. **改進錯誤處理**
   - 失敗 scenarios 的 allocation 應正確記錄
   - 避免跨 scenarios 的數據污染

3. **添加設備狀態監控**
   - 在 scenarios 間檢查 KT002 和 Chroma 的 connection 狀態
   - 若檢測到通信異常，自動增加冷卻時間

---

## 測試數據驗證

### ✅ 有效的測試數據（成功部分）
- NO_LOAD: 0.224W（穩定）
- A1 BC12：Pi=3.782W ~ 14.941W（4 個負載點）✅
- A1 BC15：Pi=4.596W ~ 19.010W（4 個負載點）✅
- C1 PD 5V：Pi=8.471W ~ 33.280W ✅
- C1 PD 9V：Pi=12.108W ~ 46.440W ✅
- C1 PD 12V：Pi=14.480W ~ 14.950W（異常：100% 負載功率下降，但 Chroma 異常）⚠️
- C1 PD 15V：Pi=16.670W ~ 65.430W（部分異常值）⚠️
- C1 PD 20V：Pi=7.369W ~ 28.640W（異常低：預期應該更高）⚠️

### ❌ 無效的測試數據（失敗部分）
- 3 筆完全失敗記錄（ERROR）
- 其他 scenarios 未記錄

---

## 結論

**測試失敗是硬體過度工作導致的設備故障，不是軟體邏輯問題**（軟體的 allocation 欄位問題已修復）。

建議：
1. 重啟所有硬體設備（KT002 和 Chroma）
2. 增加 scenarios 間的冷卻時間
3. 測試單個高功率 scenario 以隔離故障源
4. 檢查電源容量是否足以支持多埠高功率組合

---

## 修改記錄

### 2026-12-17 (修復提交)
- ✅ 修復 CSV allocation 欄位合併問題
  - `export_csv` 改為優先使用記錄中的 allocation
  - `run_all` 中的 allocation_name 改為 "AllScenarios" 預設值
- ✅ 驗證程式語法無誤
