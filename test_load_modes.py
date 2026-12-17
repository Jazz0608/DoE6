#!/usr/bin/env python3
"""
測試負載模式：獨立測試 vs 漸進式負載

驗證邏輯：
1. 模式 1（獨立測試）: 25%卸載 50%卸載 75%卸載 100%卸載
2. 模式 2（漸進式負載）: 25%保持 50%保持 75%保持 100%卸載
"""

import sys
from pathlib import Path

# 添加 project root 到 path
sys.path.insert(0, str(Path(__file__).parent))

def simulate_load_mode(mode: str, load_points: list = None):
    """
    模擬兩種負載模式的邏輯流程
    
    Args:
        mode: "independent" 或 "ramp_up"
        load_points: 負載點列表，默認 [0.25, 0.5, 0.75, 1.0]
    """
    if load_points is None:
        load_points = [0.25, 0.5, 0.75, 1.0]
    
    print(f"\n{'='*70}")
    print(f"負載模式：{mode.upper()}")
    print(f"{'='*70}\n")
    
    # 模擬 combo_results
    combo_results = [
        {"port": "C1", "chroma_current_set": 1.0},
        {"port": "C2", "chroma_current_set": 1.0},
    ]
    
    # 模擬 ready_channels
    ready_channels = [(None, 1), (None, 2)]  # (chroma, ch)
    
    # 模式 2 狀態追蹤
    current_load_pct = 0.0 if mode == "ramp_up" else None
    
    print(f"起始狀態：current_load_pct = {current_load_pct}\n")
    
    for load_pct in load_points:
        load_label = f"{int(load_pct * 100)}%"
        print(f"{'─'*70}")
        print(f"📌 LOAD {load_label}")
        print(f"{'─'*70}")
        
        # 計算目標電流
        target_currents = {}
        for i, r in enumerate(combo_results):
            full_i = r.get("chroma_current_set", 0)
            target_currents[i] = round(full_i * load_pct, 4)
        
        print(f"\n1️⃣  計算目標電流：")
        for i in target_currents:
            print(f"   {combo_results[i]['port']}: 目標 = {target_currents[i]:.4f}A")
        
        # 根據模式計算加載邏輯
        if mode == "ramp_up":
            print(f"\n2️⃣  漸進式邏輯（模式 2）：")
            print(f"   當前 current_load_pct = {current_load_pct}")
            
            delta_currents = {}
            for i in target_currents:
                full_i = combo_results[i].get("chroma_current_set", 0)
                current_i = round(full_i * current_load_pct, 4)
                delta_i = round(target_currents[i] - current_i, 4)
                delta_currents[i] = delta_i
                
                print(f"   {combo_results[i]['port']}: {current_i:.4f}A + {delta_i:.4f}A = {target_currents[i]:.4f}A")
            
            print(f"\n3️⃣  加載過程（10 步）：")
            ramp_steps = 10
            for step in range(1, min(4, ramp_steps + 1)):  # 只顯示前 3 步和最後 1 步
                step_ratio = step / ramp_steps
                step_currents = {}
                for i in target_currents:
                    full_i = combo_results[i].get("chroma_current_set", 0)
                    current_i = round(full_i * current_load_pct, 4)
                    delta_i = delta_currents.get(i, 0)
                    step_i = round(current_i + delta_i * step_ratio, 4)
                    step_currents[i] = step_i
                
                print(f"   Step {step}/{ramp_steps}: {step_currents}")
            
            if ramp_steps > 3:
                step_ratio = 1.0
                step_currents = {}
                for i in target_currents:
                    full_i = combo_results[i].get("chroma_current_set", 0)
                    current_i = round(full_i * current_load_pct, 4)
                    delta_i = delta_currents.get(i, 0)
                    step_i = round(current_i + delta_i * step_ratio, 4)
                    step_currents[i] = step_i
                print(f"   Step {ramp_steps}/{ramp_steps}: {step_currents}")
        
        else:  # independent mode
            print(f"\n2️⃣  獨立測試邏輯（模式 1）：")
            print(f"   每次都從 0A 開始加載到目標電流")
            
            print(f"\n3️⃣  加載過程（10 步）：")
            ramp_steps = 10
            for step in range(1, min(4, ramp_steps + 1)):  # 只顯示前 3 步和最後 1 步
                step_ratio = step / ramp_steps
                step_currents = {}
                for i in target_currents:
                    step_i = round(target_currents[i] * step_ratio, 4)
                    step_currents[i] = step_i
                
                print(f"   Step {step}/{ramp_steps}: {step_currents}")
            
            if ramp_steps > 3:
                step_ratio = 1.0
                step_currents = {}
                for i in target_currents:
                    step_i = round(target_currents[i] * step_ratio, 4)
                    step_currents[i] = step_i
                print(f"   Step {ramp_steps}/{ramp_steps}: {step_currents}")
        
        print(f"\n4️⃣  讀取數據...")
        for i, r in enumerate(combo_results):
            print(f"   {r['port']} {load_label}: {target_currents[i]:.4f}A")
        
        # 卸載邏輯
        print(f"\n5️⃣  卸載邏輯：")
        if mode == "independent":
            # 模式 1：每個載點都卸載
            print(f"   【模式 1】卸載回 0A")
            current_state = {i: 0.0 for i in target_currents}
        elif mode == "ramp_up" and load_pct == load_points[-1]:
            # 模式 2：只在最後一個載點卸載
            print(f"   【模式 2】最後一個載點（100%），卸載回 0A")
            current_state = {i: 0.0 for i in target_currents}
        else:
            # 模式 2：保持當前負載
            print(f"   【模式 2】保持 {load_label}，不卸載")
            current_state = {i: target_currents[i] for i in target_currents}
        
        print(f"\n   當前狀態：{current_state}")
        
        # 更新模式 2 的狀態
        if mode == "ramp_up":
            current_load_pct = load_pct
            print(f"\n6️⃣  更新狀態：current_load_pct = {load_pct}")
        
        print()
    
    print(f"\n{'='*70}")
    print(f"完成！最終狀態：{current_state}")
    print(f"{'='*70}\n")


if __name__ == "__main__":
    # 測試模式 1：獨立測試
    simulate_load_mode("independent")
    
    # 測試模式 2：漸進式負載
    simulate_load_mode("ramp_up")
    
    # 對比總結
    print(f"\n{'='*70}")
    print("📊 兩種模式的對比總結")
    print(f"{'='*70}\n")
    
    print("模式 1 - 獨立測試（Independent）:")
    print("  25% 流程：0A → 加載到 25%A → 讀取 → 【卸載到 0A】")
    print("  50% 流程：0A → 加載到 50%A → 讀取 → 【卸載到 0A】")
    print("  75% 流程：0A → 加載到 75%A → 讀取 → 【卸載到 0A】")
    print("  100% 流程：0A → 加載到 100%A → 讀取 → 【卸載到 0A】")
    print("  ✅ 優點：每個測點獨立，故障隔離容易")
    print("  ❌ 缺點：無法測試漸進升溫，無法測試熱應力")
    
    print("\n" + "─"*70 + "\n")
    
    print("模式 2 - 漸進式負載（Ramp-up）:")
    print("  25% 流程：0A → 加載到 25%A → 讀取 → 【保持 25%A】")
    print("  50% 流程：25%A → 加載到 50%A → 讀取 → 【保持 50%A】")
    print("  75% 流程：50%A → 加載到 75%A → 讀取 → 【保持 75%A】")
    print("  100% 流程：75%A → 加載到 100%A → 讀取 → 【卸載到 0A】")
    print("  ✅ 優點：模擬真實場景，可測試漸進升溫，可測試熱應力")
    print("  ❌ 缺點：測點非獨立，故障診斷困難")
    
    print(f"\n{'='*70}\n")
