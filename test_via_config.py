#!/usr/bin/env python3
"""
使用配置文件自動化執行測試
直接用 4PORT_TEST.yaml 配置執行 C1+A1 PD45+BC12 測試
"""

import sys
from pathlib import Path
import yaml

sys.path.insert(0, str(Path(__file__).parent))

from core.services.execution_service import ExecutionService


def load_config(config_path):
    """加載 YAML 配置"""
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)


def main():
    print("=" * 70)
    print("🧪 使用配置文件執行測試")
    print("=" * 70)
    
    # 加載配置
    print("\n1️⃣  加載配置...")
    config_path = Path(__file__).parent / "profiles" / "4PORT_TEST.yaml"
    config = load_config(config_path)
    
    product = config["product_name"]
    ports_def = config.get("ports", [])
    allocations_def = config.get("allocations", {})
    
    print(f"   ✓ Product: {product}")
    print(f"   ✓ Ports: {len(ports_def)}")
    print(f"   ✓ Allocations: {len(allocations_def)}")
    
    # 構建 ports 元組列表
    print("\n2️⃣  構建 ports 信息...")
    ports = []
    for p in ports_def:
        port_tuple = (
            p["port_name"],           # p_name
            p.get("protocol", "PD"),  # protocol
            p.get("max_power", 100),  # max_power
            p.get("profile", ""),     # profile
            p.get("device", "")       # device
        )
        ports.append(port_tuple)
        print(f"   ✓ {port_tuple}")
    
    # 初始化 ExecutionService
    print("\n3️⃣  初始化 ExecutionService...")
    try:
        execution_service = ExecutionService()
        print(f"   ✓ WT310: {execution_service._wt310}")
        print(f"   ✓ Chroma instances: {len(execution_service._chroma_instances)}")
        print(f"   ✓ KT002 devices: {len(execution_service._devices)}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return
    
    # 選擇要執行的分配
    print("\n4️⃣  選擇分配...")
    
    # 用 C1 單埠測試（最簡單）
    target_scenario = "C1"
    
    if target_scenario not in allocations_def:
        print(f"   ❌ Scenario {target_scenario} not found in allocations")
        print(f"      Available: {list(allocations_def.keys())}")
        return
    
    allocations_list = allocations_def[target_scenario]
    print(f"   ✓ Found {len(allocations_list)} allocations for {target_scenario}")
    
    # 用第一個分配
    target_alloc_config = allocations_list[0]
    print(f"   ✓ Using allocation: {target_alloc_config.get('name', 'N/A')}")
    print(f"      Ports: {target_alloc_config['ports']}")
    
    # 執行測試
    print("\n5️⃣  執行測試...")
    print("   " + "-" * 66)
    
    test_counter = [0]
    
    def progress_cb(combo_str, curr, total, result):
        test_counter[0] += 1
        if result:
            status = "✓" if not result.get("error") else "✗"
            print(f"   [{curr}/{total}] {combo_str} {status}")
    
    try:
        results = execution_service.execute(
            ports=ports,
            allocation=target_alloc_config["ports"],
            progress_callback=progress_cb
        )
        
        print(f"\n   ✅ Execution complete: {len(results)} results")
        
        # 統計結果
        print("\n" + "=" * 70)
        print("📊 結果統計")
        print("=" * 70)
        
        total = len(results)
        passed = sum(1 for r in results if not r.get("error"))
        failed = sum(1 for r in results if r.get("error"))
        
        print(f"\n   總數：{total}")
        print(f"   通過：{passed} ✅")
        print(f"   失敗：{failed} ❌")
        
        if passed == total:
            print(f"\n   🎉 100% 通過率達成！")
        else:
            print(f"\n   ⚠️  通過率：{passed/total*100:.1f}%")
        
        # 顯示 WT310 數據
        print(f"\n   WT310 功率讀數：")
        wt310_readings = []
        for r in results:
            if r.get("wt310_power") is not None:
                wt310_readings.append(r)
        
        if wt310_readings:
            for r in wt310_readings[:5]:
                print(f"      - {r['port']} {r['load_pct']}%: {r.get('wt310_power', 'N/A')}W")
            if len(wt310_readings) > 5:
                print(f"      ... and {len(wt310_readings)-5} more readings")
        else:
            print(f"      (No WT310 readings available)")
        
        # 顯示失敗
        if failed > 0:
            print(f"\n   失敗的測試：")
            for r in results:
                if r.get("error"):
                    print(f"      - {r['port']}: {r['error']}")
    
    except Exception as e:
        print(f"   ❌ Execution error: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 70)
    print("✅ 測試完成")
    print("=" * 70)


if __name__ == "__main__":
    main()
