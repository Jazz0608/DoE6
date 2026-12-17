# 負載模式設定改進方案 V2（修訂版）

## 🎯 新方案：在 Device Manager 中設定

### 位置
在 **Chroma 6312 DC Load** 區域的紅圈部分添加負載模式下拉選擇

```
┌─────────────────────────────────────────────────────┐
│ Device Manager                                   [v][^][X]│
├─────────────────────────────────────────────────────┤
│                                                     │
│ — KT002 —                                          │
│ [ Scan KT002 ]                                      │
│ [顯示 KT002 列表...]                                │
│                                                     │
│ — Chroma 6312 DC Load —                            │
│ CHROMA_1 (/dev/ttyUSB1)                            │
│ CH1    [C1 ▼]  [Identify]                          │
│ CH3    [C2 ▼]  [Identify]                          │
│                                                     │
│ 【新增】Load Test Mode: [Independent Mode ▼]       │ ← 【紅圈區域】
│                           ├─ Independent Mode      │
│                           ├─ Ramp-up Mode         │
│                           └─ (選擇時即時生效)     │
│                                                     │
│ CHROMA_2 (/dev/ttyUSB0)                            │
│ CH1    [C3 ▼]  [Identify]                          │
│ CH3    [A1 ▼]  [Identify]                          │
│                                                     │
│                        [Save]                       │
└─────────────────────────────────────────────────────┘
```

---

## ✅ 優勢

| 優勢 | 說明 |
|------|------|
| **位置合理** | 在硬體配置區域設定負載模式 |
| **視覺直觀** | 用戶一眼就看到 |
| **下拉菜單** | 比單獨按鈕更節省空間 |
| **集中管理** | 所有硬體相關設定集中在一起 |
| **易於發現** | 用戶更容易找到 |

---

## 🛠️ 實施計劃

### 1️⃣ 修改位置：device_binding_dialog.py

#### 文件
`drivers/gui/device_binding_dialog.py`

#### 新增位置
在 Chroma 6312 DC Load 區域（紅圈部分）添加：

```python
# 【新增】負載模式選擇下拉框
load_mode_label = QLabel("Load Test Mode:")
self.load_mode_combo = QComboBox()
self.load_mode_combo.addItems(["Independent Mode", "Ramp-up Mode"])
self.load_mode_combo.setCurrentText("Independent Mode")  # 預設值
self.load_mode_combo.currentTextChanged.connect(self.on_load_mode_changed)

# 添加到 layout
chroma_layout.addRow(load_mode_label, self.load_mode_combo)
```

#### 修改內容

| # | 位置 | 修改內容 | 大小 |
|---|------|---------|------|
| 1 | `device_binding_dialog.py` | 導入 QComboBox | +1 行 |
| 2 | `__init__()` Chroma 區域 | 添加下拉框 UI | +5 行 |
| 3 | 類中 | 添加 `on_load_mode_changed()` 方法 | +10 行 |
| 4 | `save_devices()` | 保存 load_mode 設定 | +2 行 |

**合計**：~18 行改動

---

### 2️⃣ 修改位置：execution_service.py

#### 添加 load_mode 參數到構造函數

```python
def __init__(self):
    super().__init__()
    self.device_manager = DeviceManager()
    self._log = _setup_logger()
    
    # 【新增】全局負載模式設定（讀取保存的設定或預設值）
    self.load_mode = self._load_saved_load_mode() or "independent"
    
    # ... 其他初始化代碼 ...

def _load_saved_load_mode(self):
    """【新增】從配置文件讀取保存的負載模式設定"""
    try:
        # 從 profiles/devices.yaml 讀取
        with open("profiles/devices.yaml", "r") as f:
            data = yaml.safe_load(f)
            return data.get("load_mode", "independent")
    except:
        return "independent"
```

#### 修改內容

| # | 位置 | 修改內容 | 大小 |
|---|------|---------|------|
| 1 | `__init__()` | 添加 `self.load_mode` | +1 行 |
| 2 | 類中 | 添加 `_load_saved_load_mode()` 方法 | +10 行 |

**合計**：~11 行改動

---

### 3️⃣ 修改位置：main_window.py

#### 移除 Run All 中的模式選擇對話框

```python
# 【刪除】不再彈出模式選擇對話框

# 【改為】直接使用執行服務中的設定
def run_all(self):
    # ...
    results, _, _ = self.execution_service.execute_by_name(
        ports=self.ports,
        allocations=self.allocations,
        scenario_name=scenario_name,
        allocation_name=allocation_name,
        progress_callback=worker._on_progress,
        provided_no_load_data=no_load_data,
        load_mode=self.execution_service.load_mode,  # ← 使用執行服務的設定
    )
```

#### 修改內容

| # | 位置 | 修改內容 | 大小 |
|---|------|---------|------|
| 1 | `run_all()` | 刪除模式選擇對話框邏輯 | -40 行 |
| 2 | `run_allocation()` | 移除模式選擇（如果有） | -5 行 |
| 3 | `run_scenario()` | 移除模式選擇（如果有） | -5 行 |
| 4 | 所有 execute_by_name() 調用 | 改用 `self.execution_service.load_mode` | +3 行 |

**合計**：-47 行改動

---

### 4️⃣ 修改位置：profiles/devices.yaml

#### 添加 load_mode 配置

```yaml
# devices.yaml
load_mode: "independent"  # 【新增】"independent" 或 "ramp_up"

devices:
  - name: "KT002_A"
    serial: "5A5AA5A60001D003D554750012035333"
    # ... 其他配置 ...

chroma:
  - name: "CHROMA_1"
    port: "/dev/ttyUSB1"
    # ... 其他配置 ...
```

**合計**：+1 行配置

---

## 📊 整體流程

### 用戶工作流程

```
1. 打開 DoE6
   ↓
2. 點擊「Manage Devices」
   ↓
3. 看到 Device Manager 對話框
   ├─ Chroma 6312 DC Load 區域
   │  ├─ CHROMA_1
   │  ├─ CHROMA_2
   │  └─ 【新增】Load Test Mode: [Independent Mode ▼]
   │
   ↓
4. 點擊下拉框，選擇模式
   ├─ Independent Mode
   └─ Ramp-up Mode
   ↓
5. 點擊「Save」保存配置
   （自動保存到 profiles/devices.yaml）
   ↓
6. 返回主界面
   ↓
7. 任何時候執行測試（Run All / Run Allocation / Run Scenario）
   → 自動使用已保存的 load_mode 設定
   → 【不再彈出選擇對話框】
```

### 配置保存流程

```
Device Manager
    ↓
點擊「Save」
    ↓
保存到 profiles/devices.yaml
    ↓
下次啟動應用
    ↓
ExecutionService.__init__()
    ↓
讀取 profiles/devices.yaml
    ↓
self.load_mode = "..."（恢復上次設定）
```

---

## 💾 配置文件示例

### 改前

```yaml
# profiles/devices.yaml
devices:
  - name: "KT002_A"
    serial: "5A5AA5A60001D003D554750012035333"
  - name: "KT002_B"
    serial: "5A5AA5A60004200A30365111236383539"

chroma:
  - name: "CHROMA_1"
    port: "/dev/ttyUSB1"
    channels:
      - port: "C1"
        ch: 1
      - port: "C2"
        ch: 3
```

### 改後

```yaml
# profiles/devices.yaml
load_mode: "independent"  # 【新增】全局設定

devices:
  - name: "KT002_A"
    serial: "5A5AA5A60001D003D554750012035333"
  - name: "KT002_B"
    serial: "5A5AA5A60004200A30365111236383539"

chroma:
  - name: "CHROMA_1"
    port: "/dev/ttyUSB1"
    channels:
      - port: "C1"
        ch: 1
      - port: "C2"
        ch: 3
```

---

## 🎨 UI 細節

### Device Manager 對話框（改進後）

```
┌────────────────────────────────────────────────────┐
│ Device Manager                              [v][^][X]│
├────────────────────────────────────────────────────┤
│                                                    │
│ — KT002 —                                         │
│ [ Scan KT002 ]                                     │
│ index=0 PID=FFFF                                  │
│ SN=5A5AA5A60001D003D554750012035333              │
│ KT002_A ▼  [Identify]                             │
│                                                    │
│ index=1 PID=FFFF                                  │
│ SN=5A5AA5A60004200A30365111236383539              │
│ KT002_B ▼  [Identify]                             │
│                                                    │
│ — Chroma 6312 DC Load —                           │
│ CHROMA_1 (/dev/ttyUSB1)                           │
│ CH1 C1 ▼ [Identify]                               │
│ CH3 C2 ▼ [Identify]                               │
│                                                    │
│ ┌──────────────────────────────────────────────┐  │
│ │ Load Test Mode: [Independent Mode        ▼] │  │ ← 【新增】
│ │                 ├─ Independent Mode        │  │
│ │                 ├─ Ramp-up Mode           │  │
│ │                 └─ (點擊即切換)           │  │
│ └──────────────────────────────────────────────┘  │
│                                                    │
│ CHROMA_2 (/dev/ttyUSB0)                           │
│ CH1 C3 ▼ [Identify]                               │
│ CH3 A1 ▼ [Identify]                               │
│                                                    │
│                       [Save]                      │
│                                                    │
└────────────────────────────────────────────────────┘
```

---

## 📝 修改清單

### 文件清單

| 文件 | 修改內容 | 大小 |
|------|---------|------|
| `device_binding_dialog.py` | 添加下拉框 UI + 方法 | +18 行 |
| `execution_service.py` | 添加 load_mode 初始化 + 讀取方法 | +11 行 |
| `main_window.py` | 移除重複的模式對話框 | -47 行 |
| `profiles/devices.yaml` | 添加 load_mode 配置 | +1 行 |

**總改動**：-17 行（淨減少！）

---

## ✨ 優勢對比

### 方案 A（之前建議）vs 方案 V2（新建議）

| 項目 | 方案 A | 方案 V2 |
|------|-------|--------|
| **位置** | 主工具欄 | Device Manager |
| **UI 組件** | 按鈕 + 對話框 | 下拉框 |
| **視覺整合度** | 中等 | 很好 ⭐ |
| **用戶體驗** | 好 | 更好 ⭐ |
| **代碼改動** | +130 行 | -17 行 ⭐ |
| **易於發現** | 中等 | 好（靠近硬體設定） |
| **易於理解** | 好 | 很好（明確的硬體相關） |

---

## 🎯 最終方案 V2（推薦）

### 實施步驟

1. ✏️ 修改 `device_binding_dialog.py`：添加下拉框 UI
2. ✏️ 修改 `execution_service.py`：添加 load_mode 初始化
3. ✏️ 修改 `main_window.py`：移除重複的對話框邏輯
4. ✏️ 修改 `profiles/devices.yaml`：添加配置項
5. ✅ 驗證編譯
6. ✅ 測試執行流程

---

## ❓ 您同意方案 V2 嗎？

**優勢**：
✅ 位置更直觀（硬體配置區域）  
✅ 下拉選擇更簡潔  
✅ 代碼反而減少（-17 行）  
✅ 配置持久化（保存到 yaml）  
✅ 用戶體驗最優  

**請確認或建議修改！**
