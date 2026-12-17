#!/usr/bin/env python3
"""Chroma 6312/6312A 手動控制工具。

用法:
  python chroma_control.py --port /dev/ttyUSB0 --channel 1 --voltage 5 --current 2.4
  python chroma_control.py --port /dev/ttyUSB0 --channel 1 --on
  python chroma_control.py --port /dev/ttyUSB0 --channel 1 --off
  python chroma_control.py --port /dev/ttyUSB0 --channel 1 --query
"""

import argparse
import sys
import os

# 加入 parent 目錄到 sys.path，以便導入 drivers
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from drivers.chroma6312 import Chroma6312


def main():
    parser = argparse.ArgumentParser(
        description="Chroma 6312/6312A 控制工具"
    )
    parser.add_argument(
        "--port",
        default="/dev/ttyUSB0",
        help="串列埠（預設: /dev/ttyUSB0）"
    )
    parser.add_argument(
        "--channel", "-ch",
        type=int,
        default=1,
        help="通道號（1 或 3，預設: 1）"
    )
    parser.add_argument(
        "--voltage", "-v",
        type=float,
        help="設定電壓 (V)"
    )
    parser.add_argument(
        "--current", "-i",
        type=float,
        help="設定電流 (A)"
    )
    parser.add_argument(
        "--on",
        action="store_true",
        help="打開輸出"
    )
    parser.add_argument(
        "--off",
        action="store_true",
        help="關閉輸出"
    )
    parser.add_argument(
        "--query",
        action="store_true",
        help="查詢目前狀態"
    )
    
    args = parser.parse_args()
    
    try:
        chroma = Chroma6312(port=args.port)
        chroma.connect()
        
        print(f"連接 {args.port} 成功")
        
        # 選擇通道
        chroma.select_channel(args.channel)
        print(f"選擇通道 {args.channel}")
        
        # 設定電壓
        if args.voltage is not None:
            chroma.set_voltage(args.voltage)
            print(f"✓ 設定電壓: {args.voltage}V")
        
        # 設定電流
        if args.current is not None:
            chroma.set_current(args.current)
            print(f"✓ 設定電流: {args.current}A")
        
        # 打開輸出
        if args.on:
            chroma.load_on()
            print(f"✓ 打開 CH{args.channel} 輸出")
        
        # 關閉輸出
        if args.off:
            chroma.load_off()
            print(f"✓ 關閉 CH{args.channel} 輸出")
        
        # 查詢狀態
        if args.query or not (args.voltage or args.current or args.on or args.off):
            try:
                volt = chroma.read_voltage()
                curr = chroma.read_current()
                status = chroma.query('OUTP:STAT?')
                print(f"\n目前狀態 (CH{args.channel}):")
                print(f"  電壓: {volt:.3f}V")
                print(f"  電流: {curr:.3f}A")
                print(f"  功率: {volt * curr:.3f}W")
                print(f"  輸出: {status.strip() if status else '未知'}")
            except Exception as e:
                print(f"查詢失敗: {e}")
        
        chroma.disconnect()
        print("\n✓ 斷開連接")
        
    except Exception as e:
        print(f"❌ 錯誤: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
