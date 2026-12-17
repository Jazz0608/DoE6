#!/usr/bin/env python3
"""
測試用：重新生成已有的報告，使用修改後的邏輯
"""

import sys
from pathlib import Path
import csv

sys.path.insert(0, str(Path(__file__).parent))

from core.services.report_exporter import export_excel


def main():
    # 讀取現有的 CSV 報告
    csv_path = Path("/home/pi/Documents/github/DoE6/reports/20261208_170214_C1_A1_PD45_BC12.csv")
    
    print(f"讀取 CSV: {csv_path}")
    
    results = []
    with open(csv_path, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            # 轉換數據類型
            result = {
                "timestamp": row["timestamp"],
                "scenario": row["scenario"],
                "allocation": row["allocation"],
                "port": row["port"],
                "device": row["device"],
                "profile": row["profile"],
                "pdo_voltage": int(row["pdo_voltage"]) if row["pdo_voltage"] else None,
                "pdo_current": float(row["pdo_current"]) if row["pdo_current"] else None,
                "load_pct": float(row["load_pct"]) if row["load_pct"] else None,
                "kt002_voltage": float(row["kt002_voltage"]) if row["kt002_voltage"] else None,
                "chroma_voltage": float(row["chroma_voltage"]) if row["chroma_voltage"] else None,
                "chroma_current": float(row["chroma_current"]) if row["chroma_current"] else None,
                "chroma_power": float(row["chroma_power"]) if row["chroma_power"] else None,
                "wt310_power": float(row["wt310_power"]) if row["wt310_power"] != "nan" else None,
                "wt310_pf": float(row["wt310_pf"]) if row["wt310_pf"] != "nan" else None,
                "error": row["error"] if row["error"] else None,
            }
            results.append(result)
    
    print(f"讀取 {len(results)} 筆記錄")
    
    # 統計 NO_LOAD 記錄數
    no_load_count = sum(1 for r in results if r["port"] == "NO_LOAD")
    real_data_count = len(results) - no_load_count
    
    print(f"  - NO_LOAD 記錄: {no_load_count}")
    print(f"  - 真實數據: {real_data_count}")
    
    # 重新生成 Excel 報告
    print("\n生成 Excel 報告...")
    excel_path = export_excel(
        results=results,
        scenario_name="C1+A1",
        allocation_name="PD45+BC12",
        output_dir="reports"
    )
    
    print(f"✅ 報告已生成: {excel_path}")


if __name__ == "__main__":
    main()
