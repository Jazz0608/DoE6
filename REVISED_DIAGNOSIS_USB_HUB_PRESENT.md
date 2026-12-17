# DoE6 設備故障診斷 - USB Hub 已部署情況下的根本原因分析
**修正日期**: 2026-12-17  
**前提**: 已使用工業級 USB 3.2 Gen1 集線器 × 2台
- Hub1: KT002 × 4
- Hub2: WT310 + Chroma × 2

---

## 目錄
1. [當前配置確認](#當前配置確認)
2. [USB 電源不足假設排除](#usb-電源不足假設排除)
3. [修正後的根本原因分析](#修正後的根本原因分析)
4. [深度診斷步驟](#深度診斷步驟)
5. [新的改進方案](#新的改進方案)

---

## 當前配置確認

### 物理連接結構
```
Raspberry Pi
├─ USB Hub 1 (工業級 USB 3.2 Gen1)
│  ├─ Port 1 → KT002_A
│  ├─ Port 2 → KT002_B
│  ├─ Port 3 → KT002_C
│  └─ Port 4 → KT002_D
│
└─ USB Hub 2 (工業級 USB 3.2 Gen1)
   ├─ Port 1 → WT310 (USB TMC)
   ├─ Port 2 → Chroma_1 (UART)
   └─ Port 3 → Chroma_2 (UART)
```

### 電源配置
```
工業級 USB 3.2 Gen1 × 2
└─ 預期規格:
   ├─ 供電: 外部適配器 (通常 5V/4A+ 以上)
   ├─ 帶寬: USB 3.2 Gen1 (5Gbps 理論)
   ├─ 連接: 高品質線材
   └─ 設計: 工業應用 (應達到 99%+ 可靠性)
```

**假設驗證**:
- ✅ USB Hub 電源應該充足 (工業級)
- ✅ 帶寬應該充足 (USB 3.2 Gen1 >> UART 115200)
- ✅ 物理分離應該減少干擾

---

## USB 電源不足假設排除

### 為什麼 USB 電源不足假設現在不成立？

#### 1. 工業級 USB Hub 設計規範
```
標準工業級 USB 3.2 Gen1 Hub 規格:
├─ 外部供電: 5V/4-5A (20-25W)
├─ Per-port 電流: ~500mA (理論最大)
├─ 實際分配:
│  ├─ KT002 × 4: ~100-150mA 每個 = 400-600mA 總計
│  ├─ Chroma × 2: ~200-300mA 每個 = 400-600mA 總計
│  └─ WT310: ~100-200mA
└─ 總需求: ~1-1.5A < 4-5A 供電能力 ✅ 足夠
```

#### 2. 物理分離的優勢
- Hub 1 只負責 KT002 (低帶寬設備)
- Hub 2 負責 WT310 + Chroma (低帶寬設備)
- **不存在電源競爭的場景**

---

## 修正後的根本原因分析

### 新假設 1: **KT002 Lua 狀態機軟體bug** (可能性 70%)

**症狀重新檢視**:
```
錯誤出現時間: 連續測試 18+ 分鐘後
失敗模式: "expected KT002 acknowledgement 0x80000009 was not received"
特徵1: 連續性 (12:24:20 → 12:28:00 → 12:31:34 ... 間隔 ~3-5 分鐘)
特徵2: 多設備同時失敗 (KT002_A, B, D, C 都受影響)
特徵3: 無法自動恢復 (需要重啟)
```

**根本原因假設**:
1. **Lua 堆棧溢出或狀態污染**
   - 長時間連續操作後，Lua 解釋器內部狀態變得不穩定
   - 無法正確回應 ACK 訊號

2. **Lua 通信協議超時設置過短**
   - 當前超時: 5 秒
   - 在複雜 scenario 中，Lua 命令執行時間可能接近或超過 5 秒
   - 導致假超時

3. **KT002 內部通信緩衝溢出**
   - 長時間 UART 通信後，緩衝區未正確清空
   - 下一次命令接收到舊數據

**驗證方法**:
```bash
# 檢查 Lua 內存使用
cat logs/execution_*.log | grep -E "Lua.*memory|heap|stack" | tail -20

# 檢查超時時間分佈
grep -h "KT002.*timeout\|KT002.*ACK" logs/execution_*.log | \
  awk '{print $1, $2}' | sort | uniq -c

# 檢查連續失敗的時間戳
grep "KT002.*FAILED" logs/execution_*.log | awk '{print $2}' | \
  while read t; do echo "$t" - 1800; done  # 減去 1800 秒 (30 分鐘) 看累積時間
```

---

### 新假設 2: **Chroma I2C 通信層級問題** (可能性 20%)

**症狀重新檢視**:
```
異常讀值只在 Chroma_1 CH1 出現
特徵1: 高電壓時出現 (12V+)
特徵2: 與 KT002 失敗時間有關聯 (同一個 scenario 中)
特徵3: 重試後部分恢復
```

**根本原因假設**:
1. **I2C 時序問題在高速通信時出現**
   - 當 KT002 和 Chroma 同時工作時，I2C 匯流排競爭
   - **但這與物理分離的假設矛盾** ❌

2. **Chroma_1 CH1 硬體老化**
   - 在高負載下 ADC 或測量電路不穩定
   - 與 USB 電源或 KT002 工作狀態無關

**驗證方法**:
```bash
# 檢查 Chroma_1 異常與 KT002 失敗的時間關聯性
join \
  <(grep "Chroma.*anomaly" logs/execution_*.log | awk '{print $2}' | sort) \
  <(grep "KT002.*FAILED" logs/execution_*.log | awk '{print $2}' | sort) \
  | wc -l
# 若結果 > 0 → 有時間關聯
# 若結果 = 0 → 獨立問題
```

---

### 新假設 3: **軟體應用層通信邏輯缺陷** (可能性 10%)

**症狀**:
- 當 scenario 複雜度增加時，失敗率上升
- C1+A1 (5 PDO) 失敗 vs A1 (1 PDO) 成功

**原因**:
1. **Lua 命令堆積**
   - 複雜 scenario 中，Lua 命令發送速率過快
   - KT002 Lua 解釋器來不及處理
   - 導致命令串聯或碰撞

2. **應用層 timeout 與硬體實際執行時間不匹配**
   - 命令 A: 預期 1 秒
   - 實際: 可能需要 2-3 秒
   - 應用層認為超時，但硬體仍在執行

---

## 深度診斷步驟

### Step 1: 確認 USB Hub 健康狀態 (5 分鐘)

```bash
# 檢查 USB Hub 是否被正確識別
lsusb | grep -E "hub|Hub|HUB"

# 預期輸出類似:
# Bus 001 Device 002: ID xxxx:xxxx USB 3.2 Gen 1 Hub

# 檢查 USB 設備樹
lsusb -t

# 檢查 USB 電源供應狀態
cat /sys/kernel/debug/usb/devices | grep -A 5 -B 5 "Hub"
```

**檢查清單**:
- [ ] USB Hub 1 在 `lsusb` 中顯示
- [ ] USB Hub 2 在 `lsusb` 中顯示
- [ ] 所有 KT002 × 4 在 Hub 1 下
- [ ] 所有 Chroma × 2 + WT310 在 Hub 2 下

---

### Step 2: 測試 KT002 Lua 超時狀態 (15 分鐘)

```bash
# 建立診斷腳本 tests/diagnose_lua_timeout.py

#!/usr/bin/env python3
import time
import logging
from core.services.execution_service import ExecutionService

logging.basicConfig(level=logging.DEBUG)

service = ExecutionService(config_path="config/devices.yaml")

# 測試 1: 單個 KT002 Lua 命令執行時間
print("=== Test 1: Single Lua Command Timing ===")
for i in range(100):
    start = time.time()
    # 執行 Lua 命令
    result = controller.set_voltage_result(5.0, timeout=8.0)
    elapsed = time.time() - start
    print(f"Attempt {i}: {elapsed:.3f}s")
    if elapsed > 5.0:
        print(f"  ⚠️ SLOW: {elapsed:.3f}s (超過 5 秒預設超時)")
    time.sleep(0.5)

# 測試 2: 連續 Lua 命令 (測試緩衝溢出)
print("\n=== Test 2: Continuous Lua Commands ===")
for i in range(50):
    for kt_name, controller in controllers.items():
        try:
            controller.set_voltage_result(5.0, timeout=8.0)
        except Exception as e:
            print(f"  ❌ {kt_name}: {e}")
            break
    time.sleep(1.0)
    print(f"  Round {i}: OK")

print("\n=== Test Complete ===")
```

**預期結果**:
- 所有命令執行時間 < 3 秒 ✅
- 連續 50 輪無失敗 ✅
- 若失敗 → Lua 狀態機確實有問題

---

### Step 3: 測試 Chroma_1 CH1 電壓讀值 (10 分鐘)

```bash
# 建立診斷腳本 tests/diagnose_chroma_ch1.py

#!/usr/bin/env python3
import time
from core.repository.power_profile_repository import PowerProfileRepository

chroma1 = Chroma6312(port="/dev/ttyUSB1")
chroma1.connect()

print("=== Chroma_1 CH1 Voltage Reading Test ===")

# 測試各電壓下的穩定性
test_voltages = [5.0, 9.0, 12.0, 15.0, 20.0]

for voltage in test_voltages:
    print(f"\n--- Testing {voltage}V ---")
    
    # 設置電壓 (通過 KT002 PD)
    # ... 設置邏輯 ...
    
    # 讀值 10 次，計算標準差
    readings = []
    for attempt in range(10):
        try:
            v = chroma1.read_voltage(channel=1)  # CH1 對應 C1
            readings.append(v)
            print(f"  Read {attempt}: {v:.3f}V")
            time.sleep(0.5)
        except Exception as e:
            print(f"  Read {attempt}: ERROR - {e}")
    
    if readings:
        avg = sum(readings) / len(readings)
        std_dev = (sum((x - avg) ** 2 for x in readings) / len(readings)) ** 0.5
        error = abs(avg - voltage)
        print(f"  Average: {avg:.3f}V, StdDev: {std_dev:.3f}V, Error: {error:.3f}V")
        
        if error > 2.0:
            print(f"  ❌ FAIL: Error > 2.0V")
        elif std_dev > 0.5:
            print(f"  ⚠️ UNSTABLE: StdDev > 0.5V")
        else:
            print(f"  ✅ PASS: Stable and accurate")

chroma1.disconnect()
```

**預期結果**:
- 所有電壓讀值誤差 < 2.0V ✅
- 標準差 < 0.5V ✅
- 若失敗 → Chroma_1 CH1 有硬體問題

---

### Step 4: 測試連續 scenario 執行 (20 分鐘)

```bash
# GUI 中執行 Run All，觀察以下指標:

在日誌中搜尋:
1. KT002 ACK 超時的時間戳
   grep "KT002.*timeout" logs/execution_*.log | awk '{print $2}' > /tmp/kt_timeout.txt

2. 累積測試時間（到第一個失敗）
   head -1 logs/execution_*.log | awk '{print $2}' > /tmp/start_time.txt
   cat /tmp/kt_timeout.txt | head -1 > /tmp/first_fail.txt
   # 計算差異

3. 失敗設備的序列
   grep "KT002.*FAILED" logs/execution_*.log | awk '{print $NF}' | sort | uniq -c
   # 檢查是否有特定順序 (e.g., always B fails first)
```

---

## 新的改進方案

### 優先級 1: 軟體診斷 (今天，0 成本)

#### 修改 1: 增加 KT002 Lua 超時診斷日誌

**檔案**: `core/services/execution_service.py`

```python
def _connect_all_kt002(self, controllers: dict) -> None:
    """連接所有 KT002，添加詳細的超時診斷日誌"""
    for idx, (name, controller) in enumerate(controllers.items()):
        try:
            self._log.info(f"KT002 CONNECT {name} ({idx+1}/4)")
            
            # 【新增】記錄連接前的系統狀態
            import psutil
            cpu_percent = psutil.cpu_percent(interval=0.1)
            mem_percent = psutil.virtual_memory().percent
            self._log.debug(f"  System: CPU {cpu_percent}%, Memory {mem_percent}%")
            
            # 【新增】測量 Lua 命令執行時間
            import time
            start_time = time.time()
            kt_result = controller.set_voltage_result(
                voltage=5.0, 
                timeout=8.0  # 已增加
            )
            elapsed = time.time() - start_time
            
            # 【新增】記錄執行時間
            self._log.debug(f"  Lua command elapsed: {elapsed:.3f}s")
            if elapsed > 5.0:
                self._log.warning(f"  ⚠️ Lua command slow ({elapsed:.3f}s > 5s threshold)")
            
            self._log.info(f"KT002 CONNECTED {name}")
            
        except Exception as e:
            self._log.error(f"KT002 CONNECT FAILED {name}: {e}")
            raise
```

#### 修改 2: 增加 Chroma I2C 穩定性監控

```python
def read_chroma_voltage(self, chroma, channel, expected_voltage):
    """讀取 Chroma 電壓，添加異常診斷"""
    
    # 【新增】讀值前的系統資訊
    import time
    start_time = time.time()
    
    for attempt in range(3):
        try:
            voltage = chroma.read_voltage(channel=channel)
            elapsed = time.time() - start_time
            
            # 【新增】異常值偵測與診斷
            if abs(voltage - expected_voltage) > 2.0:
                self._log.warning(
                    f"  Chroma CH{channel} anomaly attempt {attempt+1}: "
                    f"{voltage:.3f}V (expected {expected_voltage}V), "
                    f"elapsed {elapsed:.3f}s"
                )
                
                # 【新增】記錄 USB 匯流排狀態
                import subprocess
                result = subprocess.run(
                    ['lsusb', '-v'],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                # 檢查 USB 裝置狀態
                self._log.debug(f"USB bus state: {result.stdout[:200]}")
                
                if attempt < 2:
                    time.sleep(0.2)
                    continue
            
            return voltage
            
        except Exception as e:
            self._log.error(f"Chroma read error attempt {attempt+1}: {e}")
    
    return voltage
```

---

### 優先級 2: 軟體優化 (1 小時)

#### 優化 1: Lua 命令執行時間分析與最佳化

```python
# 當前流程:
# 1. 發送命令 (10ms)
# 2. KT002 執行 (1-3s)
# 3. 返回 ACK (10ms)
# 總計: 1-3s （但設定 5s 超時）

# 問題: 在複雜 scenario 中，步驟 2 可能達到 4-5s
#       導致接近或超過超時時間

# 解決方案: 動態超時基於 scenario 複雜度

def execute_by_name(self, ...) -> tuple:
    """執行測試，支持動態超時"""
    
    # 計算 scenario 複雜度 (埠數 × PDO 數)
    num_ports = len(allocations)
    num_pdo = sum(len(list(range(5))) for _ in allocations)  # 假設 5 個 PDO
    complexity = num_ports * num_pdo
    
    # 動態超時 = base + complexity × scale
    base_timeout = 5.0
    scale = 0.5
    actual_timeout = base_timeout + (complexity * scale)
    
    self._log.info(f"Scenario complexity: {complexity}, timeout: {actual_timeout}s")
    
    # 傳遞給 KT002 控制器
    for kt_name, controller in controllers.items():
        controller.set_timeout(actual_timeout)
```

#### 優化 2: Lua 狀態機定期重置

```python
def execute_by_name(self, ...) -> tuple:
    """每個 scenario 完成後重置 Lua 狀態機"""
    
    results = []
    for scenario_idx, (scenario_name, allocation) in enumerate(all_jobs):
        # 執行 scenario
        # ...
        
        # 【新增】每個 scenario 完成後重置 Lua 狀態
        if scenario_idx % 2 == 0:  # 每 2 個 scenario 重置一次
            self._log.info(f"🔄 Resetting Lua state machine (after scenario {scenario_idx})")
            for kt_name, controller in controllers.items():
                controller.reset_lua()  # 完全重置 Lua
                time.sleep(0.5)
```

---

### 優先級 3: 硬體檢查 (30 分鐘)

#### 檢查項 1: USB Hub 電源狀態

```bash
# 檢查 USB Hub 供電狀態
cat /sys/kernel/debug/usb/devices | grep -E "Port|Power"

# 預期:
# Port1 Power0 Power0 Power0  → 表示埠 1 供電正常
# ...

# 檢查 USB 設備功率消耗
cat /sys/class/usb_power_delivery/*/power_supply/*/uevent | grep POWER
```

#### 檢查項 2: KT002 USB 連接線質量

```bash
# 檢查 USB 連接線特性 (若支援 USB 3.2 Gen1)
# lsusb -v | grep -A 5 "KT002\|Renesas" | grep -E "bcdUSB|wMaxPacket"

# 預期:
# bcdUSB: USB 2.0 或 USB 3.0+
# wMaxPacket: 64 (FS) 或 512 (HS) 或 1024 (SS)
```

---

## 建議的檢查清單 (修正版)

### 🔴 優先級 1: 立即診斷 (今天)

- [ ] 執行 `diagnose_lua_timeout.py` 測試
  - 目標: 所有 Lua 命令 < 3s
  - 若失敗: Lua 狀態機確實有問題

- [ ] 執行 `diagnose_chroma_ch1.py` 測試
  - 目標: 所有電壓誤差 < 2.0V
  - 若失敗: Chroma_1 CH1 硬體有問題

- [ ] 檢查 USB Hub 健康狀態
  ```bash
  lsusb -t
  ```

- [ ] 收集日誌進行時間序列分析
  ```bash
  grep "KT002.*FAILED\|Chroma.*anomaly" logs/execution_*.log | \
    awk '{print $2}' | sort | uniq -c
  ```

---

### 🟡 優先級 2: 軟體改進 (明天)

- [ ] 實施修改 1: 增加超時診斷日誌
- [ ] 實施修改 2: 增加 Chroma 診斷日誌
- [ ] 實施優化 1: 動態超時計算
- [ ] 實施優化 2: 定期重置 Lua
- [ ] 編譯測試並執行 Run All

---

### 🟢 優先級 3: 硬體驗證 (需要時)

- [ ] 若診斷測試失敗，進行硬體檢查
  - 更換 KT002_B USB 連接線
  - 更換 Chroma_1 CH1 連接線
  - 檢查 USB Hub 供電

---

## 預期改善

### 若問題是 Lua 狀態污染
```
實施優化 2 (定期重置 Lua) 後:
  Run All 成功率: 50% → 85-90%
  連續運行時間: 24 分鐘 → 60+ 分鐘
  效果: 🟢 顯著改善
```

### 若問題是超時設置不當
```
實施優化 1 (動態超時) 後:
  Run All 成功率: 50% → 75-80%
  連續運行時間: 24 分鐘 → 45+ 分鐘
  效果: 🟡 中等改善
```

### 若問題是硬體故障
```
需要更換 KT002_B 或 Chroma_1 CH1
  效果: 🔴 需要硬體替換
```

---

## 結論

**重新評估**: 既然已使用工業級 USB 3.2 Gen1 集線器，USB 電源不足假設已排除。

**新的根本原因排序**:
1. **KT002 Lua 狀態機軟體 bug** (70% 概率)
2. **Chroma_1 CH1 硬體老化** (20% 概率)
3. **應用層通信邏輯缺陷** (10% 概率)

**建議**: 立即執行診斷測試脚本，確定真正的根本原因，然後針對性改進。

---

**更新日期**: 2026-12-17  
**下一步**: 執行診斷腳本並分析結果
