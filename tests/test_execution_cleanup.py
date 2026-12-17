#!/usr/bin/env python3
"""
簡單測試 ExecutionService pre-cleanup 邏輯
只測 KT002_A 連接 → 設電壓，驗證新的 cleanup 流程
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.services.execution_service import ExecutionService
import time

def test_simple_execution():
    """簡單測試：KT002_A 設 5V"""
    
    print("=" * 60)
    print("TEST: ExecutionService pre-cleanup logic")
    print("=" * 60)
    
    # 建立 service
    service = ExecutionService()
    print(f"\n✓ ExecutionService initialized")
    print(f"  Devices: {[d['name'] for d in service._devices]}")
    print(f"  Profiles: {list(service._profile_map.keys())[:5]}...")
    print(f"  Chroma ports: {list(service._port_to_chroma.keys())}")
    
    # 定義一個簡單的 allocation：只測 KT002_A with BC12 (5V 2.4A)
    ports = [
        ("A1", "BC1.2", 12, "BC12", "KT002_A"),  # (port_name, protocol, max_power, profile, device)
    ]
    
    allocation = {
        "A1": "BC12",  # port_name -> profile_name (5V 2.4A)
    }
    
    print(f"\n測試參數：")
    print(f"  Port: A1 (device=KT002_A, profile=BC12 - 5V 2.4A)")
    print(f"  Allocation: {allocation}")
    
    # 執行一次測試
    print(f"\n呼叫 execute()...")
    start_time = time.time()
    
    try:
        results = service.execute(ports, allocation)
        elapsed = time.time() - start_time
        
        print(f"\n✓ execute() 完成，耗時 {elapsed:.1f} 秒")
        print(f"  結果筆數: {len(results)}")
        
        # 顯示前幾筆結果
        if results:
            print(f"\n結果範例：")
            for i, r in enumerate(results[:3]):
                print(f"  [{i}] {r['port']} {r['pdo_voltage']}V/{r['pdo_current']}A "
                      f"→ {r['measured_voltage']:.3f}V "
                      f"(load {r.get('load_pct', 0)*100:.0f}%)")
        
        print(f"\n✓ TEST PASSED")
        return True
        
    except Exception as e:
        elapsed = time.time() - start_time
        print(f"\n✗ TEST FAILED after {elapsed:.1f}s")
        print(f"  Error: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_simple_execution()
    sys.exit(0 if success else 1)
