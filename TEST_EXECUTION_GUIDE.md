# DoE6 改進驗證 - 測試執行指南

## 🎯 測試執行方式

**需要使用 GUI 來執行測試**（無法完全自動化）

### 原因
- DoE6 系統需要互動式的設備初始化
- 需要實時監控執行進度
- 需要查看和確認測試結果
- 測試涉及實體硬體操作

---

## 📋 執行步驟

### STEP 1: 啟動 GUI 應用

**命令**:
```bash
cd /home/pi/Documents/github/DoE6
python3 run_gui.py
```

**預期視窗**: Qt GUI 應用會在 Raspberry Pi 桌面上打開

---

### STEP 2: GUI 中選擇測試場景

#### 選項 A: 執行單個 Allocation (快速驗證)
1. 在 "Scenario" 列表中選擇: `kt002_phase6a`
2. 在 "Allocation" 列表中選擇: `allocation_1` (或任意可用的 allocation)
3. 點擊 **"Run Allocation"** 按鈕
4. 等待執行完成 (預期 30-60 分鐘)

#### 選項 B: 執行所有 Scenario (完整驗證) ⭐ **推薦**
1. 在 "Scenario" 列表中按 Ctrl+A 選擇所有 scenarios
2. 點擊 **"Run All"** 按鈕
3. 等待執行完成 (預期 1-2 小時)

#### 選項 C: 執行單個 Scenario 的所有 Allocation
1. 在 "Scenario" 列表中選擇: `kt002_phase6a`
2. 點擊 **"Run Scenario"** 按鈕
3. 系統會自動執行該 scenario 下的所有 allocation

---

## 📊 執行監控

### 實時進度視窗
執行時會彈出 **ExecutionProgressDialog**：

```
╔══════════════════════════════════════════════════════════╗
║           DoE6 Execution Progress                        ║
╚══════════════════════════════════════════════════════════╝

[Progress Bar] [====> 25%]

Current Combo: [kt002_phase6a] 5V+9V @ 50% load
Status: ✅ KT002_1 OK | ✅ KT002_2 OK | ...

[Live Log Output]
14:04:46  INFO      COMBO [5/8]: kt002_p6a 5V...
14:04:50  INFO      [Periodic Lua Reset] Resetting after 20 commands
14:04:52  INFO      ✅ KT002_1 Lua reset OK
14:04:52  INFO      ✅ KT002_2 Lua reset OK
...
```

### 關鍵日誌指標

#### ✅ 改進生效的標誌
尋找這些日誌消息：
```
[Periodic Lua Reset] Resetting after 20 commands (interval=20)
  KT002_1 Lua reset OK
  KT002_2 Lua reset OK
  KT002_3 Lua reset OK
  KT002_4 Lua reset OK
```

#### 超時改進的驗證
查看 KT002 超時時間：
```
lua_timeout = 10.0 if idx >= 3 else 8.0  ← 新的超時設置已應用
KT002 LUA REGISTERED (timeout=8.0s, attempts=3)   ← KT002_1,2,3
KT002 LUA REGISTERED (timeout=10.0s, attempts=5)  ← KT002_4
```

#### ❌ 失敗指標
如果看到這些，表示改進可能未完全生效：
```
ERROR: expected KT002 acknowledgement was not received before timeout  ← Lua 超時仍在發生
WARNING: Chroma reading anomaly: X.XXV  ← 二級問題仍然存在
```

---

## 📈 成功驗證標準

### 目標 1: 50% 失敗率 → 85-90% 成功率

**執行前**:
```
Run All: 4/8 scenario 成功 = 50%
```

**執行後預期**:
```
Run All: 7-8/8 scenario 成功 = 87-100%
失敗次數 < 3 次
```

### 目標 2: 連續運行 24 分鐘 → 60+ 分鐘

**執行前**:
```
連續測試 18 分鐘後開始故障 (累積性 Lua 超時)
```

**執行後預期**:
```
連續測試 60+ 分鐘無故障
Lua 超時次數 < 2 次
```

### 目標 3: 驗證週期性重置機制

**執行時的日誌統計**:
```
Total commands executed: ~200+
Periodic Lua Reset triggered: 10+ 次 (每 20 命令一次)
Reset success rate: 100%
```

---

## 🔍 詳細驗證清單

### STEP 1: 開始執行
- [ ] GUI 成功啟動
- [ ] 所有設備在 Device Status 中顯示 ✅
- [ ] 選擇測試場景後無錯誤提示

### STEP 2: 執行進行中
- [ ] 進度視窗實時更新
- [ ] 看到 "[Periodic Lua Reset]" 日誌消息 (每 20 命令)
- [ ] 看到 "KT002 Lua reset OK" for 所有 4 個設備
- [ ] 無 "TIMEOUT" 或 "ERROR" 日誌

### STEP 3: 執行完成
- [ ] 測試順利完成 (無強制中止)
- [ ] 生成 CSV 報告 (✅ CSV report: ...)
- [ ] 生成 Excel 報告 (✅ Excel report: ...)
- [ ] 結果摘要視窗出現

### STEP 4: 結果驗證
- [ ] 成功率 >= 85% (相比之前的 50%)
- [ ] 失敗記錄數 < 3 次
- [ ] 無累積超時故障
- [ ] Excel 中所有 scenario 都有成功的 combo

---

## 📂 結果檔案位置

### 執行完成後查看結果

**CSV 報告**:
```
reports/DoE6_kt002_phase6a_AllScenarios_*.csv
  
  檢查欄位:
  - error: 應該大部分為空或 None
  - kt002_voltage: 應該接近預期電壓
  - chroma_voltage: 應該穩定在 ±10% 以內
```

**Excel 報告**:
```
reports/DoE6_kt002_phase6a_AllScenarios_*.xlsx
  
  檢查內容:
  - 所有 scenario 名稱出現在 allocation 欄位
  - 無 "[ERROR]" 標記
  - 所有電壓值在合理範圍內
```

**執行日誌**:
```
logs/execution_latest.log
  
  統計:
  grep "Periodic Lua Reset" logs/execution_latest.log | wc -l
  → 應該顯示 10+ 次重置
  
  grep "ERROR" logs/execution_latest.log | wc -l
  → 應該顯示 < 3 次錯誤
```

---

## ⚠️ 常見問題

### Q: GUI 無法啟動？
**A**: 確保已安裝 PyQt6
```bash
pip3 install PyQt6
```

### Q: 設備連接失敗？
**A**: 
1. 檢查 USB 集線器連接
2. 重新插拔 KT002 和 Chroma 連接線
3. 重啟 GUI 應用

### Q: 執行中途卡住？
**A**: 
1. 檢查日誌中是否有 "[Periodic Lua Reset]"
2. 如果沒有，表示改進未生效
3. 點擊 "Stop" 按鈕停止執行
4. 檢查代碼修改是否正確應用

### Q: 仍然有超時錯誤？
**A**: 
1. 驗證改進確實應用: `python3 tests/verify_improvements.py`
2. 增加超時到 12 秒 (實驗性)
3. 減少 PDO 組合數量進行部分測試

---

## 🚀 快速開始指令

### 一鍵啟動測試
```bash
cd /home/pi/Documents/github/DoE6

# 1. 驗證改進已應用
python3 tests/verify_improvements.py

# 2. 啟動 GUI
python3 run_gui.py

# 3. 在 GUI 中:
#    - 選擇 "kt002_phase6a" scenario
#    - 點擊 "Run All" 或 "Run Allocation"
#    - 等待完成

# 4. 檢查結果
tail -100 logs/execution_latest.log | grep -E "Periodic Lua Reset|ERROR|✅"
```

---

## 📊 預期執行時間

| 操作 | 時間 |
|------|------|
| GUI 啟動 | 2-3 秒 |
| 設備初始化 | 1-2 分鐘 |
| 單個 Allocation | 30-60 分鐘 |
| 所有 Scenario (8) | 1.5-2.5 小時 |
| 報告生成 | 30 秒 |
| **總計** | **2-3 小時** |

---

## 📞 診斷與支援

### 如果測試失敗

1. **收集信息**:
   ```bash
   # 保存最新執行日誌
   cp logs/execution_latest.log logs/failed_execution_$(date +%s).log
   
   # 查看診斷報告
   cat diagnostic_results/diagnostic_20261217_140446.html
   ```

2. **檢查改進應用**:
   ```bash
   python3 tests/verify_improvements.py
   ```

3. **查看具體錯誤**:
   ```bash
   grep -A 5 "ERROR" logs/execution_latest.log
   grep -A 5 "TIMEOUT" logs/execution_latest.log
   ```

4. **聯繫技術支援**:
   - 提供: 執行日誌、CSV/Excel 報告、診斷輸出

---

## ✅ 交付清單

- [x] 自動診斷系統已執行 ✅
- [x] 根本原因已確認 (KT002 Lua) ✅
- [x] 改進代碼已應用 ✅
- [x] 改進已驗證 (5/5) ✅
- [ ] GUI 測試已執行 (等待用戶操作)
- [ ] 測試結果已驗證 (等待用戶完成)

---

**下一步**: 執行 `python3 run_gui.py` 啟動 GUI 並進行測試

---

**更新時間**: 2026-12-17  
**系統狀態**: ✅ 準備就緒，等待 GUI 測試
