# DoE6 故障診斷 - USB Hub 已部署情況下的修正報告
**日期**: 2026-12-17  
**關鍵信息**: 已使用工業級 USB 3.2 Gen1 集線器 × 2台

---

## 🔄 假設修正

### ❌ 排除的假設
**USB 電源不足** 
- ~~使用工業級 USB 3.2 Gen1 Hub (外部 5V/4-5A 供電)~~
- ~~物理分離 (Hub1: KT002×4, Hub2: WT310+Chroma×2)~~
- ~~電源預算充足 (需求 ~1-1.5A < 供應 4-5A)~~

**結論**: USB 電源不是問題 ✅

---

## 🎯 新的根本原因排序

### 1️⃣ **KT002 Lua 狀態機軟體 Bug** (70% 概率)

**症狀**:
```
ERROR: expected KT002 acknowledgement 0x80000009 was not received before timeout
發生時間: 連續測試 18+ 分鐘後
失敗模式: 多個 KT002 同時無法響應
特徵: 無法自動恢復
```

**根本原因假設**:
1. **Lua 堆棧污染** - 長時間執行後狀態無法恢復
2. **超時設置過短** - 複雜 scenario 的命令執行時間接近或超過 5s 超時
3. **UART 緩衝溢出** - 長時間通信後緩衝區未正確清空

**驗證方法** ✅ 已準備診斷腳本:
```bash
python3 tests/diagnose_lua_timeout.py
```

---

### 2️⃣ **Chroma_1 CH1 硬體老化** (20% 概率)

**症狀**:
```
WARNING: C1 CH1 Chroma reading anomaly: 0.000V (expected ~15V, got <50%), retrying...
發生頻率: 15 次/天 (12-15、12-17 日)
特徵: 只在 Chroma_1 CH1 出現，高電壓時更明顯
```

**根本原因假設**:
1. **I2C 連接老化** - 接觸不良或線路氧化
2. **ADC 電路故障** - 在高負載下無法正確測量
3. **電源電路問題** - CH1 的供電不穩定

**驗證方法** ✅ 已準備診斷腳本:
```bash
python3 tests/diagnose_chroma_ch1.py
```

---

### 3️⃣ **應用層通信邏輯缺陷** (10% 概率)

**症狀**:
- 複雜 scenario 失敗率更高
- 簡單 scenario 成功率接近 100%

**根本原因假設**:
1. **命令發送速率過快** - 複雜 scenario 中 Lua 命令堆積
2. **Timeout 與實際執行時間不匹配** - 應用層認為超時但硬體仍執行

---

## 🔍 立即診斷步驟

### TODAY - 執行診斷腳本 (30 分鐘)

#### 步驟 1: 測試 KT002 Lua 超時 (15 分鐘)
```bash
cd /home/pi/Documents/github/DoE6
python3 tests/diagnose_lua_timeout.py
```

**預期輸出**:
```
✅ 若所有測試通過:
  - 100 個單命令 < 5s
  - 50 輪連續命令無失敗
  - 30 輪並行命令無失敗
  → KT002 Lua 正常，問題在其他地方

❌ 若測試失敗:
  - 某些命令 > 5s (需增加超時)
  - 連續命令有失敗 (需重置 Lua)
  - 並行命令有失敗 (需序列化初始化)
  → KT002 Lua 確實有問題
```

#### 步驟 2: 測試 Chroma_1 CH1 讀值 (15 分鐘)
```bash
python3 tests/diagnose_chroma_ch1.py
```

**預期輸出**:
```
✅ 若測試通過:
  - 所有 PDO (5V-20V) 誤差 < 2.0V
  - 標準差 < 0.5V
  → Chroma_1 CH1 正常

❌ 若測試失敗:
  - 高電壓 (12V+) 有異常讀值
  - 標準差 > 0.5V (不穩定)
  → Chroma_1 CH1 有硬體問題
```

---

## 📊 診斷結果對應表

| 診斷結果 | KT002 Lua | Chroma_1 CH1 | 下一步行動 |
|---|---|---|---|
| 都通過 ✅ | 正常 | 正常 | 檢查應用層邏輯或其他設備 |
| Test1 失敗 ❌ | 有問題 | - | 軟體改進 (超時/重置) |
| Test2 失敗 ❌ | - | 有問題 | 硬體檢查或更換 |
| 都失敗 ❌ | 有問題 | 有問題 | 同時進行軟體和硬體改進 |

---

## ✅ 軟體改進方案 (若 Test1 失敗)

### 改進 1: 動態超時計算

**檔案**: `core/services/execution_service.py`

```python
def execute_by_name(self, ...) -> tuple:
    """執行測試，支持動態超時"""
    
    # 計算 scenario 複雜度
    num_ports = len(allocations)
    num_pdo = 5  # 假設 5 個 PDO
    complexity = num_ports * num_pdo
    
    # 動態超時 = 基礎 + 複雜度 × 係數
    base_timeout = 5.0
    scale = 0.5
    actual_timeout = base_timeout + (complexity * scale)
    
    self._log.info(f"Scenario complexity: {complexity}, timeout: {actual_timeout:.1f}s")
    
    # 傳遞給所有 KT002
    for kt_name, controller in controllers.items():
        controller.set_timeout(actual_timeout)
```

### 改進 2: 定期重置 Lua 狀態機

```python
def execute_by_name(self, ...) -> tuple:
    """每個 scenario 完成後重置 Lua 狀態機"""
    
    all_results = []
    
    for idx, (scenario_name, allocation) in enumerate(all_jobs):
        # 執行 scenario
        results = self._execute_scenario(scenario_name, allocation)
        all_results.append(results)
        
        # 【新增】每 2 個 scenario 重置一次 Lua
        if (idx + 1) % 2 == 0:
            self._log.info(f"🔄 Resetting Lua (after scenario {idx+1})")
            for kt_name, controller in controllers.items():
                controller.reset_lua()  # 完全重置
                time.sleep(0.5)
    
    return all_results
```

---

## 🔧 硬體檢查方案 (若 Test2 失敗)

### 檢查 1: Chroma_1 連接線質量

```bash
# 物理檢查
[ ] USB 連接線外觀 (無損傷、彎曲、裂紋)
[ ] 連接器接觸面 (無氧化、污漬)
[ ] I2C 連接線 (若有物理接頭) (無接觸不良)

# 電子檢查
i2cdetect -y 1
# 預期: Chroma_1 應在 I2C 地址表中出現
```

### 檢查 2: 更換連接線

若上述檢查無法找到原因：
1. 嘗試更換 Chroma_1 USB 線
2. 嘗試更換 I2C 連接線
3. 若仍無改善 → Chroma_1 CH1 硬體故障

---

## 📈 預期改善

### 若問題是 KT002 Lua (70% 概率)
```
實施軟體改進後:
  Run All 成功率: 50% → 85-90%
  連續運行時間: 24 分鐘 → 60+ 分鐘
  效果: 🟢 顯著改善
  耗時: 1 小時 (代碼修改 + 測試)
  成本: 0 元
```

### 若問題是 Chroma_1 硬體 (20% 概率)
```
實施硬體改進後:
  Run All 成功率: 50% → 70-75%
  連續運行時間: 24 分鐘 → 40+ 分鐘
  效果: 🟡 中等改善
  耗時: 30 分鐘 (檢查) + 配件成本
  成本: 100-500 元 (連接線) 或 2000+ 元 (更換 Chroma)
```

---

## 🎯 建議的執行序列

### TODAY (立即)
```
1. 執行診斷腳本 (30 分鐘)
   python3 tests/diagnose_lua_timeout.py
   python3 tests/diagnose_chroma_ch1.py

2. 分析診斷結果 (10 分鐘)
   - 哪個診斷失敗了?
   - 是 KT002 還是 Chroma_1 還是都有?
```

### TOMORROW (基於診斷結果)
```
若 KT002 Lua 有問題:
  - 實施軟體改進 (1 小時)
  - 重新編譯測試 (15 分鐘)
  - 執行 Run All 驗證 (20 分鐘)

若 Chroma_1 CH1 有問題:
  - 檢查連接線 (15 分鐘)
  - 更換連接線 (5 分鐘)
  - 重新測試 (15 分鐘)
  - 若仍失敗 → 聯絡供應商

若都有問題:
  - 並行進行軟體和硬體改進 (2 小時)
```

---

## 💡 關鍵洞察

**為什麼 USB Hub 已部署但仍然有故障?**

工業級 USB 3.2 Gen1 Hub 解決了：
- ✅ 電源供應不足問題
- ✅ USB 帶寬瓶頸問題
- ✅ 物理干擾問題

但無法解決：
- ❌ KT002 Lua 解釋器內部的軟體 bug
- ❌ Chroma_1 硬體的老化或故障
- ❌ 應用層的通信邏輯缺陷

**結論**: USB Hub 是必要但不充分的改進。真正的根本原因在軟體或硬體設備本身。

---

## 📋 最終檢查清單

### 診斷階段
- [ ] 執行 `diagnose_lua_timeout.py`
- [ ] 執行 `diagnose_chroma_ch1.py`
- [ ] 分析診斷結果 (記錄在日誌中)
- [ ] 確定根本原因類型

### 改進階段 (根據診斷結果)
- [ ] 若 KT002: 實施軟體改進
- [ ] 若 Chroma_1: 檢查/更換連接線
- [ ] 重新編譯/重新連接
- [ ] 執行 Run All 驗證

### 驗證階段
- [ ] Run All 成功率 (目標: 95%+)
- [ ] 連續運行時間 (目標: 60+ 分鐘)
- [ ] 無異常錯誤日誌
- [ ] 數據完整且準確

---

**下一步**: 執行診斷腳本，確定根本原因，然後針對性改進。

**預期完成時間**: 明天下午 (1-2 小時診斷 + 改進)

**成功指標**: Run All 成功率從 50% 提升到 95%+
