#!/usr/bin/env python3
"""
完整測試執行：C1+A1 PD45+BC12 組合（之前驗證過的場景）
驗證改善後 Chroma 異常值偵測和穩定延遲的表現
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from core.services.execution_service import ExecutionService


def main():
    print("=" * 70)
    print("🧪 完整測試執行：C1+A1 PD45+BC12")
    print("=" * 70)
    
    # 1. 初始化服務
    print("\n1️⃣  初始化服務...")
    try:
        execution_service = ExecutionService()
        print(f"   ✓ WT310: {execution_service._wt310}")
        print(f"   ✓ Chroma instances: {len(execution_service._chroma_instances)}")
        print(f"   ✓ KT002 devices: {len(execution_service._devices)}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return
    
    # 2. 建立測試場景
    print("\n2️⃣  建立測試場景...")
    
    scenario_name = "C1+A1"
    allocation_name = "PD45+BC12"
    
    print(f"   ✓ Scenario: {scenario_name}")
    print(f"   ✓ Allocation: {allocation_name}")
    
    # 3. 執行測試
    print("\n3️⃣  執行測試...")
    print("   " + "-" * 66)
    
    try:
        # 使用 execute_by_name —— 它會自動查詢 scenario 和 allocation
        results, csv_path, xlsx_path = execution_service.execute_by_name(
            ports=["C1", "A1"],  # 埠口列表
            allocations={"C1": "PD45", "A1": "BC12"},  # allocation
            scenario_name=scenario_name,
            allocation_name=allocation_name,
            progress_callback=lambda combo, curr, total, result: (
                print(f"   [{curr}/{total}] {combo}" + 
                      (f" → ✓" if result and not result.get("error") else " → ✗" if result and result.get("error") else ""))
                if result else None
            )
        )
        
        print(f"\n   ✅ Execution complete: {len(results)} results")
        print(f"   📄 CSV: {csv_path}")
        print(f"   📊 Excel: {xlsx_path}")
        
        # 統計成功/失敗
        success_count = sum(1 for r in results if not r.get("error"))
        error_count = sum(1 for r in results if r.get("error"))
        
        print(f"\n   ✅ Success: {success_count}")
        print(f"   ❌ Errors: {error_count}")
        
        if error_count > 0:
            print("\n   錯誤詳情：")
            for r in results:
                if r.get("error"):
                    print(f"      - {r['port']}: {r['error']}")
    
    except Exception as e:
        print(f"   ❌ Execution error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        pass  # execute_by_name 會自動清理
    
    print("\n" + "=" * 70)
    print("✅ 測試完成")
    print("=" * 70)


if __name__ == "__main__":
    main()
