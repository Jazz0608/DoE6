#!/usr/bin/env python3
"""
快速驗證改進是否成功應用
"""

import subprocess
import sys
from pathlib import Path

def check_improvements():
    """驗證所有改進是否正確應用"""
    
    print("=" * 70)
    print("DoE6 改進驗證系統")
    print("=" * 70)
    
    checks = []
    
    # 檢查 1: 基本超時 8 秒
    result = subprocess.run(
        ["grep", "-n", "timeout=8.0", "core/services/execution_service.py"],
        capture_output=True,
        text=True,
        cwd="/home/pi/Documents/github/DoE6"
    )
    if result.returncode == 0:
        print("✅ CHECK 1: 基本超時設置 (timeout=8.0)")
        for line in result.stdout.strip().split('\n'):
            print(f"   {line}")
        checks.append(True)
    else:
        print("❌ CHECK 1: 基本超時設置未找到")
        checks.append(False)
    
    # 檢查 2: 分層超時 (第 4+ 設備 10 秒)
    result = subprocess.run(
        ["grep", "-n", "lua_timeout = 10.0", "core/services/execution_service.py"],
        capture_output=True,
        text=True,
        cwd="/home/pi/Documents/github/DoE6"
    )
    if result.returncode == 0:
        print("\n✅ CHECK 2: 分層超時設置 (lua_timeout=10.0)")
        for line in result.stdout.strip().split('\n'):
            print(f"   {line}")
        checks.append(True)
    else:
        print("\n❌ CHECK 2: 分層超時設置未找到")
        checks.append(False)
    
    # 檢查 3: 週期性重置邏輯
    result = subprocess.run(
        ["grep", "-n", "Periodic Lua Reset", "core/services/execution_service.py"],
        capture_output=True,
        text=True,
        cwd="/home/pi/Documents/github/DoE6"
    )
    if result.returncode == 0:
        print("\n✅ CHECK 3: 週期性重置邏輯 (Periodic Lua Reset)")
        for line in result.stdout.strip().split('\n'):
            print(f"   {line}")
        checks.append(True)
    else:
        print("\n❌ CHECK 3: 週期性重置邏輯未找到")
        checks.append(False)
    
    # 檢查 4: 診斷報告檔案
    report_path = Path("/home/pi/Documents/github/DoE6/diagnostic_results/diagnostic_20261217_140446.json")
    if report_path.exists():
        print("\n✅ CHECK 4: 診斷報告檔案存在")
        print(f"   {report_path}")
        checks.append(True)
    else:
        print("\n❌ CHECK 4: 診斷報告檔案不存在")
        checks.append(False)
    
    # 檢查 5: 改進說明文檔
    improvements_path = Path("/home/pi/Documents/github/DoE6/IMPROVEMENTS_APPLIED.md")
    if improvements_path.exists():
        print("\n✅ CHECK 5: 改進說明文檔存在")
        print(f"   {improvements_path}")
        checks.append(True)
    else:
        print("\n❌ CHECK 5: 改進說明文檔不存在")
        checks.append(False)
    
    # 總結
    print("\n" + "=" * 70)
    passed = sum(checks)
    total = len(checks)
    
    if passed == total:
        print(f"✅ 所有驗證通過 ({passed}/{total})")
        print("\n【下一步】執行實際測試驗證改進效果:")
        print("  python3 main.py run_all --scenario kt002_phase6a")
        return 0
    else:
        print(f"❌ 部分驗證失敗 ({passed}/{total})")
        return 1

if __name__ == "__main__":
    sys.exit(check_improvements())
