# DoE6 設備檢查與覆核行動計畫
**計畫日期**: 2026-12-17  
**預期完成**: 2026-12-20  
**目標**: 將 Run All 成功率從 50% 提升到 95%+

---

## 快速診斷 (5 分鐘)

### Step 1: 檢查 USB 連接線

```bash
# 檢查所有 USB 設備是否被識別
lsusb

# 預期輸出應包含:
# - Renesas KT002 × 4
# - Chroma 6312A × 2
# - Yokogawa WT310 (ttyUSB* 或 usbtmc*)
```

**檢查清單**:
- [ ] KT002_A 連接線完好（無彎曲或磨損）
- [ ] KT002_B 連接線完好（【特別檢查】最不穩定的設備）
- [ ] KT002_C 連接線完好
- [ ] KT002_D 連接線完好
- [ ] Chroma_1 連接線完好（【特別檢查】CH1 有異常）
- [ ] Chroma_2 連接線完好
- [ ] WT310 連接線完好

---

### Step 2: 檢查 I2C 連接 (Chroma)

```bash
# 安裝 i2c-tools (若未安裝)
sudo apt-get install i2c-tools

# 掃描 I2C 設備
i2cdetect -y 1

# 預期輸出:
# - Chroma_1 & Chroma_2 應該出現在地址表中
```

**檢查清單**:
- [ ] Chroma_1 在 I2C 總線上可見
- [ ] Chroma_2 在 I2C 總線上可見
- [ ] I2C 連接線無損傷

---

### Step 3: 測試單個設備 (10 分鐘)

#### 測試 KT002_B (最不穩定)

```python
# 在 GUI 中選擇:
# - Scenario: A1 (只有 KT002_B 涉及)
# - Allocation: BC12
# - 點擊 "Run Allocation"

# 預期結果:
# ✅ 測試應該成功完成
# ⚠️ 若失敗 → KT002_B 有硬體問題
```

#### 測試 Chroma_1 CH1 (異常讀值)

```python
# 在 GUI 中選擇:
# - Scenario: C1 (只有 Chroma_1 CH1 涉及)
# - Allocation: PD45 (高電壓，易顯示問題)
# - 點擊 "Run Allocation"

# 預期結果:
# ✅ 所有電壓讀值應在預期範圍內 (±2V)
# ⚠️ 若讀值異常 → Chroma_1 CH1 有硬體問題
```

---

## 實施計畫 (按優先級)

### 🔴 優先級 1: 立即實施 (今天)

#### 1. USB 電源隔離 【最重要】
**耗時**: 10-15 分鐘  
**材料**: 帶外部供電的 USB Hub (10W+)

**步驟**:
1. [ ] 購買 USB Hub（帶 10W+ 外部供電）
   - 建議：Anker 7 埠 USB Hub 或類似產品
   - 要求：外部供電 10W+，支持 USB 2.0+

2. [ ] 重新連接設備
   ```
   USB Hub (外部供電)
   ├─ Port 1 → KT002_A
   ├─ Port 2 → KT002_B 【優先檢查】
   ├─ Port 3 → KT002_C
   └─ Port 4 → KT002_D
   
   Raspberry Pi USB
   ├─ Port 1 → Chroma_1 (/dev/ttyUSB1)
   ├─ Port 2 → Chroma_2 (/dev/ttyUSB0)
   ├─ Port 3 → WT310 (/dev/usbtmc0)
   └─ (保留一個空埠)
   ```

3. [ ] 測試 Run Allocation (C1+A1)
   - 預期: 100% 成功率
   - 若成功 → USB 電源問題已解決 ✅

**預期效果**: 
- KT002 Lua 通信穩定度提升 30-50%
- 複雜 scenario 失敗率 50% → <20%

---

#### 2. 重新檢查 KT002_B
**耗時**: 15 分鐘

**步驟**:
1. [ ] 拔出 KT002_B USB 線
2. [ ] 檢查連接器是否有氧化或接觸不良
3. [ ] 用橡皮擦輕輕擦拭連接器
4. [ ] 重新插入 KT002_B
5. [ ] 測試 Run Allocation (A1+BC12)
   - 預期: 100% 成功率

**檢查項目**:
- [ ] USB 連接器無損傷
- [ ] USB 線無彎曲或壓傷
- [ ] KT002_B 設備本身無異常（無燒焦氣味等）

---

#### 3. 重新檢查 Chroma_1 CH1
**耗時**: 15 分鐘

**步驟**:
1. [ ] 檢查 Chroma_1 CH1 USB 線（與 KT002_B 相同）
2. [ ] 檢查 I2C 連接線（如果有物理接頭）
3. [ ] 測試 Run Allocation (C1+PD45)
   - 預期: 所有讀值在 ±2V 範圍內

**檢查項目**:
- [ ] Chroma_1 CH1 USB 連接良好
- [ ] I2C 線無磨損
- [ ] Chroma_1 無異常發熱或異味

**若上述步驟仍未改善**:
- [ ] 嘗試更換 Chroma_1 USB 線
- [ ] 若仍無改善 → Chroma_1 CH1 硬體故障 → 聯絡廠商

---

### 🟡 優先級 2: 軟體改進 (明天)

#### 4. 增加 KT002 初始化延遲

**檔案**: `core/services/execution_service.py` (第 225-240 行)

**修改**:
```python
def _connect_all_kt002(self, controllers: dict) -> None:
    """連接所有 KT002，使用序列化初始化避免 USB Bus 擁塞"""
    for idx, (name, controller) in enumerate(controllers.items()):
        # 【改進】序列初始化，每個設備間隔 500ms
        if idx > 0:
            time.sleep(0.5)  # 避免 USB Bus 過載
        
        try:
            self._log.info(f"KT002 CONNECT {name} ({idx+1}/4)")
            # ... 連接邏輯
            
            # 【改進】增加超時時間：5s → 8s
            kt_result = controller.set_voltage_result(
                voltage=5.0, 
                timeout=8.0  # 原本是 5.0
            )
```

**測試**: 執行 Run All，觀察失敗率

---

#### 5. 增加 Chroma I2C 穩定性

**檔案**: `core/services/execution_service.py` (Chroma 讀值部分)

**修改**:
```python
def read_chroma_voltage(chroma, expected_voltage):
    """讀取 Chroma 電壓，添加穩定化延遲與重試"""
    
    # 【改進】I2C 讀值前延遲
    time.sleep(0.2)  # I2C 設置穩定化
    
    # 【改進】增加重試邏輯
    for attempt in range(3):
        voltage = chroma.read_voltage()
        
        # 【改進】異常值偵測
        if abs(voltage - expected_voltage) > 2.0:
            if attempt < 2:
                self._log.warning(
                    f"Chroma anomaly: {voltage}V "
                    f"(expected ~{expected_voltage}V), retrying..."
                )
                time.sleep(0.1)
                continue
        
        return voltage
    
    return voltage  # 返回最後一次讀值
```

**測試**: 執行 Run All，觀察 Chroma 異常數

---

### 🟢 優先級 3: 高級改進 (1 周後)

#### 6. 實施故障恢復機制

**檔案**: `core/services/execution_service.py` (execute_by_name 方法)

**修改**:
```python
def execute_by_name(self, ...) -> tuple:
    """執行測試，支持自動恢復機制"""
    
    max_retries = 1
    for attempt in range(max_retries + 1):
        try:
            # 標準執行流程
            return self._execute_scenario(...)
        
        except RuntimeError as e:
            # 【改進】檢測 KT002 通信失敗
            if "KT002 acknowledgement" in str(e) or "Lua" in str(e):
                if attempt < max_retries:
                    self._log.info(f"🔄 KT002 Recovery: 完全重啟 (attempt {attempt+1})")
                    
                    # 完全斷開所有設備
                    self._disconnect_all_devices()
                    time.sleep(5)  # 等待設備穩定
                    
                    # 重新連接
                    self._connect_all_devices()
                    continue
            
            raise
```

**測試**: 執行 Run All，觀察故障恢復率

---

## 驗證與測試

### 測試 1: 單個 Allocation (5 分鐘)

```
場景: A1 BC12
預期: ✅ 成功，無錯誤

檢查項目:
- [ ] 日誌無 KT002 ERROR
- [ ] 日誌無 Chroma 異常
- [ ] 日誌無 WT310 連接錯誤
- [ ] CSV 報告有完整數據
```

---

### 測試 2: 複雜 Allocation (10 分鐘)

```
場景: C1+A1+A2 PD45+BC5+BC5
預期: ✅ 成功，無錯誤

檢查項目:
- [ ] 所有 KT002 通信成功
- [ ] Chroma 讀值準確 (±2V)
- [ ] WT310 功率讀值正常
- [ ] 完整 20 筆數據 (5 PDO × 4 負載點)
```

---

### 測試 3: Run All (20 分鐘)

```
場景: 所有 8 個 scenarios
預期: ✅ 7-8 個成功，失敗率 <20%

檢查項目:
- [ ] 累積測試時長 > 30 分鐘
- [ ] 無中途斷開設備
- [ ] CSV 報告完整
- [ ] Excel 報告正確匯總
```

---

### 測試 4: 壓力測試 (1 小時)

```
場景: 連續執行 Run All × 3 次
預期: ✅ 所有成功

檢查項目:
- [ ] 設備無異常發熱
- [ ] 無 USB 連接斷開
- [ ] 所有功率數據合理
- [ ] 無記憶體洩漏（監控 Pi 記憶體）
```

---

## 預期改善數據

### 當前狀態 (2026-12-17)
```
Run All 成功率:        50% (4/8)
連續測試時長:          ~24 分鐘（之後開始失敗）
KT002 失敗頻率:        40% 在 20+ 分鐘後
Chroma_1 CH1 異常:     15+ 次（12-17 日）
WT310 連接問題:        已修復（12-08 之前）
```

### 實施 Priority 1 後 (預期)
```
Run All 成功率:        85% (7/8)
連續測試時長:          60+ 分鐘
KT002 失敗頻率:        <5% (隨機故障)
Chroma_1 CH1 異常:     <3 次
WT310 連接問題:        0
```

### 實施 Priority 1+2 後 (預期)
```
Run All 成功率:        95%+ (8/8)
連續測試時長:          無限制
KT002 失敗頻率:        0 (穩定)
Chroma_1 CH1 異常:     0 (穩定)
WT310 連接問題:        0 (穩定)
```

---

## 緊急備案

### 若上述改進無效

**可能的根本原因**:
1. KT002_B 或 Chroma_1 CH1 硬體故障
2. 電源供應不足（即使使用 Hub）
3. 軟體邏輯問題（需深度除錯）

**應急措施**:
1. [ ] 聯絡 KT002 製造商（確認 Lua 狀態機問題）
2. [ ] 聯絡 Chroma 製造商（確認 I2C 通訊問題）
3. [ ] 更換 KT002_B（備用設備）
4. [ ] 更換 Chroma_1（備用設備）
5. [ ] 升級 Raspberry Pi USB 電源（官方 15W+ 供電器）

---

## 檢查清單

### 今天 (2026-12-17 PM)
- [ ] 購買 USB Hub
- [ ] 檢查 KT002_B USB 線
- [ ] 檢查 Chroma_1 CH1 USB/I2C 線
- [ ] 實施 USB 電源隔離
- [ ] 執行測試 1（單個 Allocation）
- [ ] 執行測試 2（複雜 Allocation）

### 明天 (2026-12-18)
- [ ] 實施軟體改進（KT002 初始化延遲）
- [ ] 實施軟體改進（Chroma I2C 穩定性）
- [ ] 編譯並測試
- [ ] 執行測試 3（Run All）
- [ ] 記錄改善前後對比數據

### 本周 (2026-12-19 ~ 2026-12-20)
- [ ] 實施故障恢復機制
- [ ] 執行測試 4（壓力測試）
- [ ] 更新設備文檔
- [ ] 建立定期檢查計畫

---

## 聯絡方式

### 若遇到問題

| 問題 | 聯絡 | 優先級 |
|---|---|---|
| KT002 通信故障 | 瑞薩技術支持 | 🔴 |
| Chroma 異常讀值 | 歐姆龍技術支持 | 🔴 |
| WT310 USB 問題 | 橫河技術支持 | 🟡 |
| 軟體邏輯問題 | 開發團隊 | 🟡 |

---

**計畫完成日期**: 2026-12-20  
**下一步審查**: 2026-12-21
