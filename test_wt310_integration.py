#!/usr/bin/env python3
"""
整合測試：驗證 WT310 重連機制在測試執行中的表現
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from core.services.execution_service import ExecutionService


def main():
    print("=" * 70)
    print("🧪 WT310 重連機制整合測試")
    print("=" * 70)
    
    # 初始化
    print("\n1️⃣  初始化 ExecutionService...")
    execution_service = ExecutionService()
    
    if execution_service._wt310 is None:
        print("   ❌ WT310 未連接")
        return
    
    print(f"   ✅ WT310 connected: {execution_service._wt310._port}")
    
    # 測試多次讀取
    print("\n2️⃣  模擬多次讀取（如測試執行中的情況）...")
    
    for i in range(5):
        try:
            # 檢查連接
            if not execution_service._wt310.is_connected():
                print(f"\n   ⚠️  Iteration {i+1}: Connection lost, attempting reconnect...")
                execution_service._wt310.disconnect()
                try:
                    port = execution_service._wt310.auto_connect()
                    print(f"   ✅ Reconnected: {port}")
                except Exception as e:
                    print(f"   ❌ Reconnection failed: {e}")
                    execution_service._wt310 = None
                    break
            
            if execution_service._wt310 is not None:
                # 讀取數據
                data = execution_service._wt310.read_all()
                power = data.get("power", "N/A")
                pf = data.get("power_factor", "N/A")
                print(f"   ✓ Iteration {i+1}: Power={power}W, PF={pf}")
        except Exception as e:
            print(f"   ❌ Iteration {i+1} ERROR: {e}")
    
    # 清理
    print("\n3️⃣  清理...")
    execution_service._disconnect_wt310()
    print("   ✓ Done")
    
    print("\n" + "=" * 70)
    print("✅ 整合測試完成")
    print("=" * 70)


if __name__ == "__main__":
    main()
