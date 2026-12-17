#!/usr/bin/env python3
"""
自動化測試 Device Status Dialog 功能
模擬 GUI 中按下 "Check Device Status" 按鈕的完整流程
"""

import sys
from pathlib import Path

# 添加專案根目錄到 path
sys.path.insert(0, str(Path(__file__).parent))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer
from core.services.execution_service import ExecutionService
from drivers.gui.device_status_dialog import DeviceStatusDialog


def main():
    """測試 Device Status Dialog"""
    
    print("=" * 70)
    print("🧪 Device Status Dialog 自動化測試")
    print("=" * 70)
    
    # 創建 QApplication
    app = QApplication.instance() or QApplication(sys.argv)
    
    # 創建 ExecutionService（自動連接所有設備）
    print("\n1️⃣  初始化 ExecutionService...")
    execution_service = ExecutionService()
    
    print(f"   ✓ WT310: {execution_service._wt310}")
    print(f"   ✓ Chroma instances: {len(execution_service._chroma_instances)}")
    print(f"   ✓ KT002 devices: {len(execution_service._devices)}")
    
    # 創建並顯示 Device Status Dialog
    print("\n2️⃣  顯示 Device Status Dialog...")
    dlg = DeviceStatusDialog(parent=None, execution_service=execution_service)
    
    # 設定 15 秒後自動關閉
    def close_dialog():
        print("\n✅ 測試完成，自動關閉對話框")
        dlg.accept()
        app.quit()
    
    timer = QTimer()
    timer.singleShot(15000, close_dialog)
    
    print("   ✓ Dialog 已顯示，等待檢查完成...")
    
    # 在後台監視對話框的狀態
    def check_status():
        """每秒檢查對話框狀態"""
        if dlg.checker_thread and dlg.checker_thread.isRunning():
            print("   ⏳ 檢查進行中...")
        else:
            print("   ✓ 檢查完成")
            status_label = dlg.status_label.text()
            print(f"   Status Label: {status_label}")
            
            # 打印結果
            print("\n3️⃣  檢查結果：")
            print("\n📋 KT002 Devices:")
            print("-" * 65)
            kt002_text = dlg.kt002_text.toPlainText()
            print(kt002_text[:500] if len(kt002_text) > 500 else kt002_text)
            
            print("\n📋 Chroma DC Load:")
            print("-" * 65)
            chroma_text = dlg.chroma_text.toPlainText()
            print(chroma_text[:500] if len(chroma_text) > 500 else chroma_text)
            
            print("\n📋 WT310 Power Meter:")
            print("-" * 65)
            wt310_text = dlg.wt310_text.toPlainText()
            print(wt310_text[:500] if len(wt310_text) > 500 else wt310_text)
            
            # 移除計時器
            status_timer.stop()
    
    status_timer = QTimer()
    status_timer.timeout.connect(check_status)
    status_timer.start(1000)  # 每秒檢查一次
    
    # 顯示對話框（非模態，不阻塞）
    dlg.show()
    
    print("\n⏳ 等待檢查完成... (15秒後自動關閉)")
    
    # 啟動事件循環
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
