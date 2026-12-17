# DOE6 GUI 測試執行指南

## 修正摘要

✅ **已修正的問題：**
1. Device Status Dialog 的 QFont TypeError（tuple → QFont object）
2. WT310 自動偵測和重連機制（is_connected() 方法 + 重連邏輯）
3. KT002 reset() 方法簡化（移除有問題的 RECONNECT 命令）

## 目前狀態

- **WT310**：✅ 已連接，支持自動重連
- **Chroma**：✅ 2 臺設備已連接
  - Chroma #1 (6312): /dev/ttyUSB1 → CH1=C1, CH3=C2
  - Chroma #2 (6312A): /dev/ttyUSB0 → CH1=C3, CH3=A1
- **KT002**：✅ 4 臺設備可用
- **協議區分**：
  - **PD 埠口** (C1, C2, C3)：支持 PDO 切換（5/9/12/15V）
  - **BC 埠口** (A1)：固定 5V，不切換電壓

## 推薦測試流程

### 1️⃣ 啟動 GUI

```bash
cd /home/pi/Documents/github/DoE6
python run_gui.py
```

### 2️⃣ 加載配置或建立測試場景

**選項 A：使用現有配置**
1. 在 GUI 中選擇 **"4PORT_TEST"** 產品配置（如果有）
2. 或手動添加 4 個埠口：
   - C1: PD, 100W, PD100, KT002_A
   - C2: PD, 100W, PD100, KT002_B
   - A1: BC1.2, 12W, BC12, KT002_D
   - C2 或其他：PD, 100W, PD100, KT002_C

**選項 B：簡單測試（推薦先試）**
- 只配置 **C1 + A1**
  - C1: PD45 (5-20V, up to 45W)
  - A1: BC12 (固定 5V, up to 12W)

### 3️⃣ 建立分配 (Allocation)

**場景：C1+A1**
- C1 配置：PD45
- A1 配置：BC12 (固定 5V)
- 負載點：25%, 50%, 75%, 100%

### 4️⃣ 運行測試

按下 **"Run Allocation"** 或 **"Run All"**

### 5️⃣ 檢查裝置狀態（可選）

按下 **"🔍 Check Device Status"** 按鈕可看到：
- ✅ **KT002 Devices**：4 臺 USB 序列埠裝置
- ✅ **Chroma DC Load**：2 臺直流負載
- ✅ **WT310 Power Meter**：USB TMC 功率計（實時讀數）

## 預期結果

**成功標誌：**
- ✅ 所有 PDO 組合測試完成
- ✅ KT002 電壓讀取正常
- ✅ Chroma 電流/功率讀取正常
- ✅ WT310 功率因數讀數出現（如果機器連接正確）
- ✅ 生成 CSV 和 XLSX 報告

**報告位置：**
```
/home/pi/Documents/github/DoE6/reports/
20261208_HHMMSS_C1_A1_PD45_BC12.csv
20261208_HHMMSS_C1_A1_PD45_BC12.xlsx
```

## 常見問題排查

### 問題 1：KT002 無法連接
- **原因**：USB 埠被占用或需要重新插拔
- **解決**：重啟 GUI 或重新插拔 KT002 USB 線

### 問題 2：Chroma 連接失敗
- **原因**：串口被占用
- **解決**：檢查埠口映射是否正確（GUI 中的 Port Dialog）

### 問題 3：WT310 讀不到數據
- **原因**：WT310 連接斷開（非關鍵，測試可繼續）
- **解決**：自動重連機制會嘗試恢復，若失敗則該測試無 WT310 讀數

### 問題 4：測試執行中途停止
- **可能原因**：Lua 狀態污染或 USB 通訊超時
- **解決**：
  1. 按 **Stop** 按鈕
  2. 關閉 GUI
  3. 重新插拔所有 USB 設備
  4. 重啟 GUI

## 技術細節

### BC 協議實現
- **位置**：`core/services/execution_service.py` line ~380-400
- **邏輯**：
  ```python
  if "BC" in protocol.upper():
      # BC 協議：只返回虛擬 5V，不發送 PD 命令
      return {"voltage": 5.0, "current": pdo_current, ...}
  else:
      # PD 協議：發送 PD_<voltage>V 命令
      send_pdo_command(voltage)
  ```

### WT310 重連機制
- **位置**：`drivers/wt310.py` + `core/services/execution_service.py` line ~740, ~835
- **邏輯**：
  1. 測試執行前檢查連接：`is_connected()`
  2. 若斷開則自動重連：`auto_connect()`
  3. 重連失敗則標記為 None，繼續測試

## 預期通過率

**C1+A1 (PD45+BC12)：100%**
- C1: 5V/3A, 9V/3A, 12V/3A, 15V/3A, 20V/5A (共 5 組 PDO)
- A1: 5V/2.4A (固定，不切換)
- 負載點：4 個 (25%, 50%, 75%, 100%)
- **總測試數**：5 PDO × 4 負載 × 2 埠 = 40 個量測點
- **NO_LOAD 測試**：1 個（所有埠關閉，讀空載功率）
- **預期成功**：所有 40 個量測點都成功，無錯誤

## 後續步驟

1. ✅ 測試 C1+A1 (PD45+BC12) → 預期 100% 通過
2. 測試 C1+C2 (PD45+PD20) → 驗證多 PD 埠
3. 測試 C1+C2+A1 (PD30+PD20+BC12) → 驗證 3 埠組合
4. 測試 C1+C2+C3+A1 (完整 4 埠) → 驗證全功能

## 聯絡人

如有問題，查看日誌：
```
/home/pi/Documents/github/DoE6/logs/execution_*.log
```
