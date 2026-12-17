# 模式 1 vs 模式 2：程式修改差異分析

## 當前代碼結構（模式 1 - 獨立測試）

### 主要邏輯位置：execution_service.py 第 ~902-980 行

```python
for load_pct in LOAD_POINTS:  # [0.25, 0.5, 0.75, 1.0]
    load_label = f"{int(load_pct * 100)}%"
    self._log.info(f"  LOAD {load_label}")

    # 計算各 channel 的目標電流（每次都是從 0 開始加載到 load_pct）
    target_currents = {}
    for i, r in enumerate(combo_results):
        item = ready_channels[i]
        if item is not None:
            chroma, ch = item
            full_i = r.get("chroma_current_set", 0)
            target_currents[i] = round(full_i * load_pct, 4)  # ← 【關鍵】每次都是相對於 100% 的 load_pct

    # 加載（從 0 到 load_pct）
    for step in range(1, RAMP_STEPS + 1):
        step_ratio = step / RAMP_STEPS  # 0.1 → 0.2 → ... → 1.0
        for i, r in enumerate(combo_results):
            item = ready_channels[i]
            if item is not None and i in target_currents:
                chroma, ch = item
                step_i = round(target_currents[i] * step_ratio, 4)  # ← 【關鍵】從 0 加到 target_currents[i]
                chroma.select_channel(ch)
                chroma.set_current(step_i)  # ← 加載
                if step == 1:
                    if not chroma.get_load_status():
                        chroma.load_on()
        time.sleep(RAMP_STEP_DELAY)

    # 穩定 1.0s
    time.sleep(1.0)

    # 讀取所有值...
    # ...

    # 【模式 1 關鍵】卸載回 0
    for item in ready_channels:
        if item is not None:
            chroma, ch = item
            try:
                chroma.select_channel(ch)
                chroma.load_off()  # ← 【模式 1】每個載點測完都卸載
            except Exception as exc:
                self._log.error(f"  CH{ch} load_off ERROR: {exc}")
```

---

## 切換到模式 2（漸進式負載）所需修改

### 修改 1：追蹤當前負載狀態（新增變數）

**位置**：Phase 2~5 迴圈之前（約第 897 行）

```python
# Phase 2~5：依序跑 25% / 50% / 75% / 100% 四個載點
LOAD_POINTS = [0.25, 0.5, 0.75, 1.0]
RAMP_STEPS  = 10
RAMP_STEP_DELAY = 0.1

# 【新增】模式 2：追蹤當前負載狀態（漸進式）
current_load_pct = 0.0  # ← 追蹤當前電流相對於 100% 的百分比

for load_pct in LOAD_POINTS:
    # ...
```

---

### 修改 2：計算增量而不是絕對值（3 行改動）

**位置**：約第 918 行

**修改前（模式 1 - 獨立測試）**：
```python
target_currents = {}
for i, r in enumerate(combo_results):
    item = ready_channels[i]
    if item is not None:
        chroma, ch = item
        full_i = r.get("chroma_current_set", 0)
        target_currents[i] = round(full_i * load_pct, 4)  # ← 每次都是相對於 100%
```

**修改後（模式 2 - 漸進式負載）**：
```python
target_currents = {}
for i, r in enumerate(combo_results):
    item = ready_channels[i]
    if item is not None:
        chroma, ch = item
        full_i = r.get("chroma_current_set", 0)
        # 【改動】計算增量電流（從 current_load_pct 增加到 load_pct）
        target_currents[i] = round(full_i * load_pct, 4)      # ← 目標電流（相對於 100%）
        current_i = round(full_i * current_load_pct, 4)      # ← 當前電流（相對於 100%）
        delta_i = round(target_currents[i] - current_i, 4)   # ← 增量（需要加的部分）
```

---

### 修改 3：修改加載邏輯（5-7 行改動）

**位置**：約第 927 行

**修改前（模式 1 - 獨立測試）**：
```python
for step in range(1, RAMP_STEPS + 1):
    step_ratio = step / RAMP_STEPS  # 0.1 → 0.2 → ... → 1.0
    for i, r in enumerate(combo_results):
        item = ready_channels[i]
        if item is not None and i in target_currents:
            chroma, ch = item
            step_i = round(target_currents[i] * step_ratio, 4)  # ← 從 0 加到目標電流
            chroma.select_channel(ch)
            chroma.set_current(step_i)
            if step == 1:
                if not chroma.get_load_status():
                    chroma.load_on()
    time.sleep(RAMP_STEP_DELAY)
```

**修改後（模式 2 - 漸進式負載）**：
```python
for step in range(1, RAMP_STEPS + 1):
    step_ratio = step / RAMP_STEPS  # 0.1 → 0.2 → ... → 1.0
    for i, r in enumerate(combo_results):
        item = ready_channels[i]
        if item is not None and i in target_currents:
            chroma, ch = item
            # 【改動】計算增量加載：從當前電流 + 增量 × step_ratio
            current_i = round(full_i * current_load_pct, 4)
            delta_i = round(target_currents[i] - current_i, 4)
            step_i = round(current_i + delta_i * step_ratio, 4)  # ← 【漸進】不是從 0 開始，而是從當前電流開始
            chroma.select_channel(ch)
            chroma.set_current(step_i)
            if step == 1:
                if not chroma.get_load_status():
                    chroma.load_on()
    time.sleep(RAMP_STEP_DELAY)
```

---

### 修改 4：移除卸載邏輯（2-5 行刪除）

**位置**：約第 955 行

**修改前（模式 1 - 獨立測試）**：
```python
# 所有 channel 同時 load_off
for item in ready_channels:
    if item is not None:
        chroma, ch = item
        try:
            chroma.select_channel(ch)
            chroma.load_off()  # ← 【模式 1】每個載點都卸載
        except Exception as exc:
            self._log.error(f"  CH{ch} load_off ERROR: {exc}")
```

**修改後（模式 2 - 漸進式負載）**：
```python
# 【改動】不卸載，只在最後一個載點（100%）時卸載
# 若 load_pct != LOAD_POINTS[-1]（即不是最後一個），則保持電流
# 若 load_pct == LOAD_POINTS[-1]（即是 100%），則卸載

if load_pct == LOAD_POINTS[-1]:  # ← 只在最後一個載點卸載
    for item in ready_channels:
        if item is not None:
            chroma, ch = item
            try:
                chroma.select_channel(ch)
                chroma.load_off()  # ← 【模式 2】只在 100% 後卸載
            except Exception as exc:
                self._log.error(f"  CH{ch} load_off ERROR: {exc}")
```

---

### 修改 5：更新當前負載狀態（1 行）

**位置**：迴圈末尾（約第 1000 行之後）

```python
# 建立結果記錄...
# ...

# 【新增】更新當前負載狀態（模式 2）
current_load_pct = load_pct  # ← 【漸進式】記住當前負載，下次迴圈會從這裡開始增加
```

---

## 修改項目總結

| # | 位置 | 類型 | 行數 | 難度 |
|---|------|------|------|------|
| 1 | Phase 2~5 前 | 新增變數 | +1 | ⭐ 易 |
| 2 | 計算目標電流 | 修改邏輯 | 3 改 | ⭐ 易 |
| 3 | 加載迴圈 | 修改邏輯 | 7 改 | ⭐ 易 |
| 4 | load_off 區塊 | 條件化 | 5 改 | ⭐⭐ 中等 |
| 5 | 迴圈末尾 | 新增更新 | +1 | ⭐ 易 |
| **合計** | | | **~17 行** | |

---

## 代碼示意（完整對比）

### 模式 1：獨立測試（當前）
```
Combo 1: C1+5V, C2+5V
  ├─ LOAD 25%
  │  ├─ 加載：0 → 25%
  │  ├─ 讀取
  │  └─ 【卸載】→ 0
  ├─ LOAD 50%
  │  ├─ 加載：0 → 50%  ← 【重新從 0 開始】
  │  ├─ 讀取
  │  └─ 【卸載】→ 0
  ├─ LOAD 75%
  │  ├─ 加載：0 → 75%  ← 【重新從 0 開始】
  │  ├─ 讀取
  │  └─ 【卸載】→ 0
  └─ LOAD 100%
     ├─ 加載：0 → 100% ← 【重新從 0 開始】
     ├─ 讀取
     └─ 【卸載】→ 0
```

### 模式 2：漸進式負載（建議）
```
Combo 1: C1+5V, C2+5V
  ├─ LOAD 25%
  │  ├─ 加載：0 → 25%
  │  ├─ 讀取
  │  └─ 【保持 25%】不卸載
  ├─ LOAD 50%
  │  ├─ 加載：25% → 50% ← 【只增加 25%】
  │  ├─ 讀取
  │  └─ 【保持 50%】不卸載
  ├─ LOAD 75%
  │  ├─ 加載：50% → 75% ← 【只增加 25%】
  │  ├─ 讀取
  │  └─ 【保持 75%】不卸載
  └─ LOAD 100%
     ├─ 加載：75% → 100% ← 【只增加 25%】
     ├─ 讀取
     └─ 【卸載】→ 0
```

---

## 實施難度評估

### ✅ 簡單（少於 20 行改動）
- 修改集中在一個迴圈內
- 不需要改 execute() 簽名
- 不需要改 CSV/Excel 匯出邏輯
- 不需要改 GUI 代碼

### ⚠️ 需要注意
- 需要追蹤 `current_load_pct` 狀態（但只是簡單變數）
- 需要在最後一個載點特別處理 load_off（條件判斷）

### ✅ 測試重點
- 驗證 25% → 50% 轉換時電流增量正確
- 驗證 50% → 75% 轉換時電流增量正確
- 驗證 75% → 100% 轉換時電流增量正確
- 驗證最後 100% 後確實卸載回 0

---

## 結論

**程式修改確實很小**：
- 只需修改 execute() 中的一個迴圈（約 50 行的迴圈改 ~17 行）
- 核心邏輯改動集中，易於理解和測試
- 不影響其他模組（Device Manager、CSV/Excel 匯出等）

**最簡單的實施方案**：
1. 新增一個 boolean flag: `enable_ramp_up_mode`
2. 在迴圈內根據 flag 選擇模式 1 或模式 2
3. 保持兩種模式可切換（方便對比測試）

