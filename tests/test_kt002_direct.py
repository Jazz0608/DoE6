#!/usr/bin/env python3
"""
直接測試 KT002 連接、reset、register_lua_miso、send_command
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from drivers.kt002 import KT002Controller
from drivers.kt002.transport import KT002USBTransport
import time

def test_kt002_direct():
    """直接測試 KT002 連接流程"""
    
    print("=" * 60)
    print("TEST: KT002 direct connection + Lua setup")
    print("=" * 60)
    
    # 創建一個 controller，使用正確的序列號
    serial = "5A5AA5A6001D003D5547500120353332"  # KT002_A
    
    print(f"\n[1/5] Creating controller (serial={serial})...")
    controller = KT002Controller(
        transport=KT002USBTransport(serial=serial),
        caller_id=1,
        timeout=3.0,
    )
    print("✓ Controller created")
    
    # 連接
    print("\n[2/5] Connecting...")
    try:
        controller.connect()
        print("✓ Connected")
    except Exception as e:
        print(f"✗ Connection failed: {e}")
        return False
    
    # 【新增】：連接後嘗試 drain 更多數據
    print("\n[2.5/5] Hard reset: draining input buffer...")
    try:
        for _ in range(5):
            controller._drain_input()
            time.sleep(0.5)
        print("✓ Drained 5 times")
    except Exception as e:
        print(f"⚠ Drain error (non-fatal): {e}")
    
    # 等待
    print("\n[3/5] Waiting (simulating Lua cleanup)...")
    time.sleep(5.0)
    print("✓ Waited 5 seconds")
    
    # 註冊 Lua（不需要 ping）
    print("\n[4/5] Registering Lua MISO...")
    try:
        reply = controller.register_lua_miso()
        print(f"✓ Lua registered: {reply}")
    except Exception as e:
        print(f"✗ Lua registration failed: {e}")
        import traceback
        traceback.print_exc()
        try:
            controller.close()
        except:
            pass
        return False
    
    # 嘗試發送一個簡單 Lua 命令
    print("\n[5/5] Sending Lua command (PING)...")
    try:
        result = controller.lua_ping_wait_result(timeout=5.0)
        print(f"✓ Lua PING OK: {result}")
        return True
    except Exception as e:
        print(f"✗ Lua PING failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        try:
            controller.close()
        except:
            pass

if __name__ == "__main__":
    success = test_kt002_direct()
    sys.exit(0 if success else 1)
