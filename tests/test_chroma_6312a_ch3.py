"""直接控制 6312A CH3 施加 2A 電流的測試腳本。"""

from drivers.chroma6312 import Chroma6312
import time

# 連接到 6312A (ttyUSB0)
print("連接 6312A CH3...")
chroma = Chroma6312(port='/dev/ttyUSB0')
chroma.connect()

try:
    # 選擇 CH3
    print("選擇 CH3...")
    chroma.select_channel(3)
    
    # 設定為恆流模式（Constant Current）
    print("設定為恆流模式...")
    chroma.set_mode_cch()
    
    # 設定電流為 2A
    print("設定電流 2A...")
    chroma.set_current(2.0)
    
    # 打開負載
    print("打開負載...")
    chroma.load_on()
    
    # 讀取設定
    print("\n=== 目前設定 ===")
    voltage = chroma.read_voltage()
    current = chroma.read_current()
    print(f"電壓: {voltage:.3f}V")
    print(f"電流: {current:.3f}A")
    
    # 保持 10 秒
    print("\n施加 2A 電流 10 秒...")
    for i in range(10):
        voltage = chroma.read_voltage()
        current = chroma.read_current()
        print(f"  {i+1}s: {voltage:.3f}V / {current:.3f}A")
        time.sleep(1)
    
    # 關閉負載
    print("\n關閉負載...")
    chroma.load_off()
    
    print("✓ 測試完成")
    
except Exception as e:
    print(f"✗ 錯誤: {e}")
    import traceback
    traceback.print_exc()
    
finally:
    chroma.disconnect()
    print("斷開連接")
