#!/usr/bin/env python3
"""
簡單測試 Device Status Checker 的核心邏輯
（不用 GUI，直接測試檢查函數，但跳過 KT002 ping 以加速）
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from core.services.execution_service import ExecutionService


def check_wt310_only(execution_service):
    """只測試 WT310 檢查"""
    print("=" * 70)
    print("🧪 WT310 自動偵測測試")
    print("=" * 70)
    
    print("\n1️⃣  初始化 ExecutionService...")
    print(f"   ✓ WT310: {execution_service._wt310}")
    print(f"   ✓ WT310 interface: {execution_service._wt310._interface if execution_service._wt310 else 'N/A'}")
    print(f"   ✓ WT310 port: {execution_service._wt310._port if execution_service._wt310 else 'N/A'}")
    
    print("\n2️⃣  檢查 WT310 設備...")
    print("-" * 70)
    
    if execution_service._wt310 is None:
        print("❌ WT310 未在啟動時連接")
        print("   嘗試自動偵測中...")
        
        try:
            from drivers.wt310 import WT310
            wt310_new = WT310()
            port = wt310_new.auto_connect()
            print(f"✅ DETECTED & AUTO-CONNECTED")
            print(f"   Port: {port}")
            
            idn = wt310_new.query("*IDN?")
            print(f"   IDN: {idn[:70]}")
            
            data = wt310_new.read_all()
            print(f"\n   Current Reading:")
            print(f"     Voltage: {data.get('voltage')} V")
            print(f"     Current: {data.get('current')} A")
            print(f"     Power: {data.get('power')} W")
            print(f"     Power Factor: {data.get('power_factor')}")
            
            wt310_new.disconnect()
        except Exception as e:
            print(f"❌ NOT FOUND")
            print(f"   Error: {e}")
    else:
        print("✅ WT310 已在啟動時連接")
        print(f"   Interface: {execution_service._wt310._interface}")
        print(f"   Port: {execution_service._wt310._port}")
        
        try:
            idn = execution_service._wt310.query("*IDN?")
            print(f"   IDN: {idn[:70]}")
            
            data = execution_service._wt310.read_all()
            print(f"\n   Current Reading:")
            print(f"     Voltage: {data.get('voltage')} V")
            print(f"     Current: {data.get('current')} A")
            print(f"     Power: {data.get('power')} W")
            print(f"     Power Factor: {data.get('power_factor')}")
        except Exception as e:
            print(f"⚠️  查詢失敗: {e}")
    
    print("\n" + "=" * 70)
    print("✅ WT310 測試完成")
    print("=" * 70)


def main():
    """測試設備狀態檢查"""
    
    # 初始化 ExecutionService
    execution_service = ExecutionService()
    
    # 只測試 WT310（KT002 太慢）
    check_wt310_only(execution_service)


if __name__ == "__main__":
    main()
