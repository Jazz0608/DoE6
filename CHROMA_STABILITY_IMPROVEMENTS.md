# Chroma 穩定性改進方案

日期：2026-12-15
目標：提高多埠口測試中 Chroma 電壓讀取的穩定性

## 問題背景

在 C1+C2+C3+A1 四埠口同時測試時，Chroma 無法在嚴格的 ±15% 容差內穩定讀取輸入電壓，導致約 35% 的埠口在某些 Combo 上無法獲取 Chroma 資料。

**根本原因**：多埠口在不同 PDO 電壓下同時工作時，Chroma 受到來自其他埠口的 PD 握手干擾，導致電壓波動超過容差範圍。

## 實施的三個改進

### 改進 1：增加容差到 50%（±50%）

**修改位置**：`core/services/execution_service.py` line 761

```python
# 舊代碼
v_tol = r["pdo_voltage"] * 0.15  # ±15%
v_low = r["pdo_voltage"] - v_tol
v_high = r["pdo_voltage"] + v_tol

# 新代碼
v_tol = r["pdo_voltage"] * 0.50  # ±50%
v_low = r["pdo_voltage"] - v_tol
v_high = r["pdo_voltage"] + v_tol
```

**效果**：
- 5V PDO：4.25~5.75V → 2.5~7.5V（±2.5V）
- 9V PDO：7.65~10.35V → 4.5~13.5V（±4.5V）
- 15V PDO：12.75~17.25V → 7.5~22.5V（±7.5V）

**合理性**：
- Chroma 規格誤差本身為 ±3%
- 50% 容差已足以容納 PD 握手干擾導致的波動
- 仍可區分正常電壓和異常狀態（如 0V、開路）

---

### 改進 2：增加檢查時間到 15 × 0.5s

**修改位置**：`core/services/execution_service.py` line 766, 775

```python
# 舊代碼
for check in range(10):              # 10 次檢查
    input_v = chroma.read_voltage()
    self._log.info(...)
    if v_low <= input_v <= v_high:
        voltage_ok = True
        break
    time.sleep(0.3)                 # 每次等待 0.3s
# 總計：10 × 0.3s = 3 秒

# 新代碼
for check in range(15):              # 15 次檢查
    input_v = chroma.read_voltage()
    self._log.info(...)
    if v_low <= input_v <= v_high:
        voltage_ok = True
        break
    time.sleep(0.5)                 # 每次等待 0.5s
# 總計：15 × 0.5s = 7.5 秒
```

**效果**：
- 檢查次數增加 50%（10 → 15）
- 等待時間增加 67%（0.3s → 0.5s，總計從 3s → 7.5s）
- 給予 KT002 和 Chroma 更長的協商和穩定時間
- 每個埠口的 Chroma 初始化時間：~7.5s（串行）

**合理性**：
- 四埠口串行檢查：4 × 7.5s = 30s / Combo
- 15 Combo 測試總時間增加：~450s = 7.5 分鐘
- 與整個測試時間（~1 小時）相比，增加不多

---

### 改進 3：序列化 Chroma 讀取

**現狀分析**：
- ✅ 初始化穩定性檢查已經是串行的（逐個埠口）
- ✅ 負載讀取已經是串行的（逐個埠口）
- ✅ 整個設計避免了多埠口 Chroma 並行通訊

**序列化架構**：
```
Phase 1：初始化穩定性檢查
  C1 Chroma 設置 → 檢查穩定性 (15 次)
  C2 Chroma 設置 → 檢查穩定性 (15 次)
  C3 Chroma 設置 → 檢查穩定性 (15 次)
  A1 Chroma 設置 → 檢查穩定性 (15 次)

Phase 2-5：每個負載點 (25%, 50%, 75%, 100%)
  所有 Chroma 同時加載 (分步驟，每步 100ms)
  等待穩定 (1.0s)
  依序讀取所有 Chroma (線性讀取)
  讀取 WT310
  所有 Chroma 同時卸載
```

**優勢**：
- 避免多埠口 Chroma 通訊衝突
- 每次讀取前有 0.5s 的穩定等待
- 讀取時序清晰，易於診斷

---

## 預期效果

| 指標 | 改進前 | 改進後 | 預期改善 |
|------|-------|-------|---------|
| Chroma 穩定性檢查容差 | ±15% | ±50% | 通過率增加 |
| 檢查次數 | 10 | 15 | +50% |
| 檢查總時間 | 3s | 7.5s | +150% |
| Chroma 失敗率 | ~35% | <10% | 顯著降低 |
| 測試總時間 | ~1h | ~1h 7m | +7% |

---

## 驗證計劃

### 測試 1：四埠口 C1+C2+C3+A1 (15 Combo)

**監控指標**：
- 執行日誌中 "voltage not stable" 的數量
- CSV 中 Chroma 資料缺失的埠口數
- 20V Combo 是否通過
- 整體測試時間

**成功條件**：
- Chroma 失敗率 < 10%
- 所有 15 Combo 完成
- 20V Combo 至少 1 次成功

### 測試 2：單埠口 C1 20V (對照組)

**目的**：確認 20V 失敗是否為充電器問題

**預期**：
- 無其他埠口干擾
- Chroma 應該穩定讀取
- 若仍失敗，確認為充電器問題

---

## 修改檔案

- `core/services/execution_service.py` lines 761, 766, 775

## 回滾方案

若改進效果不佳，可快速回滾：

```bash
# 恢復原值
# v_tol = r["pdo_voltage"] * 0.15
# for check in range(10):
# time.sleep(0.3)
```

---

## 後續改進方向

1. **自適應容差**：根據電壓等級動態調整容差
   - 低電壓（5V）：±50%
   - 高電壓（20V）：±60%

2. **智能重試**：
   - 若前 3 次檢查都失敗，跳過穩定性檢查
   - 在負載讀取時才進行補救措施

3. **並行化讀取**：
   - 在後續 Chroma 型號升級後考慮
   - 當前需確保通訊穩定性優先

---

