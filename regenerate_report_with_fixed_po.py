#!/usr/bin/env python3
"""
用修正後的 Po 公式重新生成報告
直接調用 export_excel() 函數，參考現有的 report_exporter.py 邏輯
"""

import sys
sys.path.insert(0, '/home/pi/Documents/github/DoE6')

from core.services.report_exporter import export_csv, export_excel
import csv
from pathlib import Path

def load_csv_data(csv_path):
    """讀取 CSV 測試結果，轉換數據類型。"""
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    
    # 轉換數值欄位為 float
    float_fields = [
        'load_pct', 'pdo_voltage', 'pdo_current',
        'kt002_voltage', 'chroma_voltage', 'chroma_current', 'chroma_power',
        'wt310_power', 'wt310_pf'
    ]
    
    for row in rows:
        for field in float_fields:
            if field in row:
                try:
                    row[field] = float(row[field]) if row[field] else None
                except (ValueError, TypeError):
                    row[field] = None
    
    return rows

def main():
    csv_file = "reports/20261216_141029_C1_C2_C3_A1_PD20_PD20_BC5v1.5A_BC5v1.5A.csv"
    
    if not Path(csv_file).exists():
        print(f"❌ CSV not found: {csv_file}")
        return
    
    print(f"Loading {csv_file}...")
    results = load_csv_data(csv_file)
    
    # 從 CSV 名稱提取 scenario 和 allocation
    # 格式: 20261216_141029_C1_C2_C3_A1_PD20_PD20_BC5v1.5A_BC5v1.5A.csv
    filename = Path(csv_file).stem
    parts = filename.split('_')
    
    # 找出 scenario 和 allocation
    # 格式: timestamp_scenario_allocation
    scenario = "_".join(parts[2:6])  # C1_C2_C3_A1
    allocation = "_".join(parts[6:])  # PD20_PD20_BC5v1.5A_BC5v1.5A
    
    print(f"Scenario: {scenario}")
    print(f"Allocation: {allocation}")
    print(f"Results count: {len(results)}")
    
    # 生成 Excel（修正版）
    output_path = f"reports/20261216_141029_C1_C2_C3_A1_PD20_PD20_BC5v1.5A_BC5v1.5A_FIXED.xlsx"
    
    print(f"\nGenerating Excel with fixed Po formula...")
    try:
        export_excel(
            results,
            scenario_name=scenario,
            allocation_name=allocation,
            output_dir="reports"
        )
        print(f"✅ Excel generated successfully")
        
        # 找到剛生成的檔案
        import glob
        new_files = sorted(glob.glob("reports/202612*_C1_C2_C3_A1_PD20_PD20_BC5v1.5A_BC5v1.5A.xlsx"))
        if new_files:
            latest = new_files[-1]
            # 改名為 FIXED 版本
            import shutil
            shutil.move(latest, output_path)
            print(f"✅ Renamed to: {output_path}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    main()
