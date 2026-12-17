#!/usr/bin/env python3
"""
測試 WT310 重連機制
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from drivers.wt310 import WT310


def main():
    print("=" * 70)
    print("🧪 WT310 連接檢查和重連測試")
    print("=" * 70)
    
    # 初始連接
    print("\n1️⃣  初始連接...")
    wt310 = WT310()
    
    try:
        port = wt310.auto_connect()
        print(f"   ✅ Connected to {port}")
    except Exception as e:
        print(f"   ❌ Connection failed: {e}")
        return
    
    # 檢查連接
    print("\n2️⃣  檢查連接狀態...")
    is_conn = wt310.is_connected()
    print(f"   is_connected(): {is_conn}")
    
    # 讀取數據
    print("\n3️⃣  讀取 IDN...")
    try:
        idn = wt310.query("*IDN?")
        print(f"   ✅ IDN: {idn[:70]}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # 讀取功率
    print("\n4️⃣  讀取功率數據...")
    try:
        data = wt310.read_all()
        print(f"   ✅ Voltage: {data['voltage']} V")
        print(f"   ✅ Current: {data['current']} A")
        print(f"   ✅ Power: {data['power']} W")
        print(f"   ✅ Power Factor: {data['power_factor']}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # 模擬斷開後重連
    print("\n5️⃣  模擬斷開連接...")
    wt310.disconnect()
    print("   ✓ Disconnected")
    
    # 檢查連接狀態（應為 False）
    print("\n6️⃣  檢查斷開後的狀態...")
    is_conn = wt310.is_connected()
    print(f"   is_connected(): {is_conn}")
    
    # 重新連接
    print("\n7️⃣  重新連接...")
    try:
        port = wt310.auto_connect()
        print(f"   ✅ Reconnected to {port}")
    except Exception as e:
        print(f"   ❌ Reconnection failed: {e}")
        return
    
    # 檢查重連後的狀態
    print("\n8️⃣  檢查重連後的狀態...")
    is_conn = wt310.is_connected()
    print(f"   is_connected(): {is_conn}")
    
    # 讀取數據驗證重連
    print("\n9️⃣  驗證重連後能讀取...")
    try:
        data = wt310.read_all()
        print(f"   ✅ Power: {data['power']} W")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # 清理
    print("\n🔟 清理...")
    wt310.disconnect()
    print("   ✓ Done")
    
    print("\n" + "=" * 70)
    print("✅ WT310 重連機制測試完成")
    print("=" * 70)


if __name__ == "__main__":
    main()
