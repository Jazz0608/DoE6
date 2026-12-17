#!/usr/bin/env python3
"""
測試 Chroma 設備檢查
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from core.services.execution_service import ExecutionService


def check_chroma_only(execution_service):
    """測試 Chroma 檢查"""
    print("=" * 70)
    print("🧪 Chroma 設備檢查測試")
    print("=" * 70)
    
    print("\n1️⃣  初始化 ExecutionService...")
    print(f"   ✓ Chroma instances: {len(execution_service._chroma_instances)}")
    print(f"   ✓ Port to Chroma mapping: {len(execution_service._port_to_chroma)}")
    
    print("\n2️⃣  檢查 Chroma 設備...")
    print("-" * 70)
    
    chroma_instances = execution_service._chroma_instances
    port_map = execution_service._port_to_chroma
    
    if not chroma_instances:
        print("❌ 沒有配置 Chroma 設備")
    else:
        for i, (port, chroma) in enumerate(chroma_instances.items(), 1):
            print(f"\n📍 Chroma #{i}: {port}")
            print(f"   Channel Mapping:")
            
            for mapped_port, (ch_obj, ch_num) in port_map.items():
                if ch_obj == chroma:
                    print(f"     - CH{ch_num} → {mapped_port}")
            
            try:
                chroma.connect(retries=1)
                idn = chroma.query("*IDN?")
                print(f"   Status: ✅ CONNECTED")
                print(f"   IDN: {idn[:70]}")
                chroma.disconnect()
            except Exception as e:
                print(f"   Status: ❌ CONNECTION FAILED")
                print(f"   Error: {str(e)[:80]}")
    
    print("\n" + "=" * 70)
    print("✅ Chroma 測試完成")
    print("=" * 70)


def main():
    """測試 Chroma 設備"""
    
    # 初始化 ExecutionService
    execution_service = ExecutionService()
    
    # 測試 Chroma
    check_chroma_only(execution_service)


if __name__ == "__main__":
    main()
