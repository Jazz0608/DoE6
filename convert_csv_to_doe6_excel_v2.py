#!/usr/bin/env python3
"""
CSV to Excel v2: 更接近原始 DOE6 格式的表格排列

參考截圖結構：
  行1: 電壓/電流 PDO 配置（4 個 port）
  行2: 電壓/電流 PDO 配置（續）
  行3: 單 port 功率計算
  行4: 合計 Po = SUM(all ports)
  行5-8: 各 load point 的量測數據
  行9: AC input Pi
  行10: 效率 η = Po / Pi
"""

import csv
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from datetime import datetime

def load_csv(csv_path):
    """讀取 CSV，排除 NO_LOAD。"""
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    return [r for r in rows if r.get('port') != 'NO_LOAD']

def group_by_combo(rows):
    """按 PDO 分組。"""
    combos = {}
    for row in rows:
        key = (row['pdo_voltage'], row['pdo_current'])
        if key not in combos:
            combos[key] = {
                'pdo_v': row['pdo_voltage'],
                'pdo_i': row['pdo_current'],
                'ports': {},
            }
        port = row['port']
        load_pct = float(row['load_pct'])
        if port not in combos[key]['ports']:
            combos[key]['ports'][port] = {}
        combos[key]['ports'][port][load_pct] = row
    
    combo_list = list(combos.values())
    combo_list.sort(key=lambda x: (float(x['pdo_v']), float(x['pdo_i'])))
    return combo_list

def create_doe6_excel_v2(combos, output_path):
    """v2 格式：4x9 表格佈局（4 port × 9 行）"""
    wb = Workbook()
    ws = wb.active
    ws.title = "B1-1.Efficiency(115)"
    
    # 樣式
    header_fill = PatternFill(start_color="203864", end_color="203864", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    data_fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
    result_fill = PatternFill(start_color="92D050", end_color="92D050", fill_type="solid")
    po_fill = PatternFill(start_color="FFFF99", end_color="FFFF99", fill_type="solid")
    
    border = Border(
        left=Side(style='thin', color='000000'),
        right=Side(style='thin', color='000000'),
        top=Side(style='thin', color='000000'),
        bottom=Side(style='thin', color='000000')
    )
    
    PORT_ORDER = ['C1', 'C2', 'C3', 'A1']
    LOAD_POINTS = [1.0, 0.75, 0.5, 0.25]
    
    current_row = 1
    
    # 頂部標題
    ws[f'A{current_row}'] = "DOE6 Test Report - B1-1.Efficiency (115V)"
    ws[f'A{current_row}'].font = Font(bold=True, size=14, color="FFFFFF")
    ws[f'A{current_row}'].fill = header_fill
    ws.merge_cells(f'A{current_row}:P{current_row}')
    current_row += 2
    
    # 遍歷每個 combo
    for combo_idx, combo in enumerate(combos):
        pdo_v = combo['pdo_v']
        pdo_i = combo['pdo_i']
        ports = combo['ports']
        
        # Combo 標題
        ws[f'A{current_row}'] = f"PDO: {pdo_v}V / {pdo_i}A"
        ws[f'A{current_row}'].font = header_font
        ws[f'A{current_row}'].fill = header_fill
        ws.merge_cells(f'A{current_row}:D{current_row}')
        current_row += 1
        
        # 子表標題行
        col_idx = 1
        for port in PORT_ORDER:
            if port in ports:
                cell = ws.cell(row=current_row, column=col_idx)
                cell.value = port
                cell.font = Font(bold=True, size=10)
                cell.fill = data_fill
                cell.border = border
                cell.alignment = Alignment(horizontal='center', vertical='center')
                col_idx += 1
        
        # 其他欄位
        for col in range(col_idx, col_idx + 5):
            cell = ws.cell(row=current_row, column=col)
            cell.fill = data_fill
            cell.border = border
        
        current_row += 1
        
        # 行1: PDO 電壓
        col_idx = 1
        ws.cell(row=current_row, column=1, value="PDO Voltage (V)")
        ws.cell(row=current_row, column=1).font = Font(bold=True)
        for port in PORT_ORDER:
            if port in ports:
                cell = ws.cell(row=current_row, column=col_idx)
                cell.value = pdo_v
                cell.number_format = '0'
                cell.alignment = Alignment(horizontal='center')
                col_idx += 1
        
        # Pi 欄（暫空）
        ws.cell(row=current_row, column=col_idx + 1, value="Pi (W)")
        ws.cell(row=current_row, column=col_idx + 1).fill = result_fill
        
        current_row += 1
        
        # 行2: PDO 電流
        col_idx = 1
        ws.cell(row=current_row, column=1, value="PDO Current (A)")
        ws.cell(row=current_row, column=1).font = Font(bold=True)
        for port in PORT_ORDER:
            if port in ports:
                cell = ws.cell(row=current_row, column=col_idx)
                cell.value = pdo_i
                cell.number_format = '0.00'
                cell.alignment = Alignment(horizontal='center')
                col_idx += 1
        
        # PF 欄
        ws.cell(row=current_row, column=col_idx + 1, value="PF")
        ws.cell(row=current_row, column=col_idx + 1).fill = result_fill
        
        current_row += 1
        
        # 行3: 單 port 功率 (Vo * Io at each load point)
        col_idx = 1
        ws.cell(row=current_row, column=1, value="Port Power")
        ws.cell(row=current_row, column=1).font = Font(bold=True)
        
        port_power_cols = []
        for port in PORT_ORDER:
            if port in ports:
                cell = ws.cell(row=current_row, column=col_idx)
                # 公式: 電壓 * 電流（來自量測值，暫時用硬編碼）
                # 實際應引用下面數據行
                cell.value = ""  # 稍後填公式
                cell.number_format = '0.000'
                port_power_cols.append(col_idx)
                col_idx += 1
        
        # η 欄
        ws.cell(row=current_row, column=col_idx + 1, value="η (%)")
        ws.cell(row=current_row, column=col_idx + 1).fill = po_fill
        
        current_row += 1
        
        # 行4: 合計 Po
        col_idx = 1
        ws.cell(row=current_row, column=1, value="Total Po")
        ws.cell(row=current_row, column=1).font = Font(bold=True)
        
        po_cell = ws.cell(row=current_row, column=col_idx)
        po_cell.value = ""  # SUMPRODUCT 公式
        po_cell.fill = po_fill
        po_cell.number_format = '0.000'
        
        current_row += 1
        
        # 行5-8: 量測數據（4 個 load points）
        v_rows = []
        i_rows = []
        pi_values = {}
        
        for load_pct in LOAD_POINTS:
            # 量測電壓
            col_idx = 1
            v_row = current_row
            v_rows.append(v_row)
            ws.cell(row=current_row, column=1, value=f"V @ {load_pct*100:.0f}%")
            ws.cell(row=current_row, column=1).font = Font(bold=True, size=9)
            
            v_col_data = []
            for port in PORT_ORDER:
                if port in ports and load_pct in ports[port]:
                    v_val = ports[port][load_pct].get('chroma_voltage', '')
                    try:
                        v_val = float(v_val) if v_val else ''
                    except:
                        v_val = ''
                    
                    cell = ws.cell(row=current_row, column=col_idx)
                    cell.value = v_val
                    cell.number_format = '0.00'
                    cell.alignment = Alignment(horizontal='center')
                    if v_val:
                        cell.fill = PatternFill(start_color="E7F3FF", end_color="E7F3FF", fill_type="solid")
                    v_col_data.append(col_idx)
                    col_idx += 1
            
            # Pi
            pi_cell = ws.cell(row=current_row, column=col_idx + 1)
            pi_val = None
            for port in PORT_ORDER:
                if port in ports and load_pct in ports[port]:
                    pi_val = ports[port][load_pct].get('wt310_power', '')
                    try:
                        pi_values[load_pct] = float(pi_val) if pi_val else ''
                    except:
                        pi_values[load_pct] = ''
                    pi_cell.value = pi_values[load_pct]
                    if pi_val:
                        pi_cell.number_format = '0.000'
                    break
            
            current_row += 1
            
            # 量測電流
            col_idx = 1
            i_row = current_row
            i_rows.append(i_row)
            ws.cell(row=current_row, column=1, value=f"I @ {load_pct*100:.0f}%")
            ws.cell(row=current_row, column=1).font = Font(bold=True, size=9)
            
            i_col_data = []
            for port in PORT_ORDER:
                if port in ports and load_pct in ports[port]:
                    i_val = ports[port][load_pct].get('chroma_current', '')
                    try:
                        i_val = float(i_val) if i_val else ''
                    except:
                        i_val = ''
                    
                    cell = ws.cell(row=current_row, column=col_idx)
                    cell.value = i_val
                    cell.number_format = '0.00'
                    cell.alignment = Alignment(horizontal='center')
                    if i_val:
                        cell.fill = PatternFill(start_color="E7F3FF", end_color="E7F3FF", fill_type="solid")
                    i_col_data.append(col_idx)
                    col_idx += 1
            
            # PF
            pf_cell = ws.cell(row=current_row, column=col_idx + 1)
            for port in PORT_ORDER:
                if port in ports and load_pct in ports[port]:
                    pf_val = ports[port][load_pct].get('wt310_pf', '')
                    try:
                        pf_cell.value = float(pf_val) if pf_val else ''
                        if pf_val:
                            pf_cell.number_format = '0.0000'
                    except:
                        pass
                    break
            
            current_row += 1
        
        # 調整欄寬
        ws.column_dimensions['A'].width = 16
        for col in range(2, 10):
            ws.column_dimensions[get_column_letter(col)].width = 13
        
        current_row += 1  # 組別之間空一行
    
    wb.save(output_path)
    print(f"✅ v2 Excel report saved: {output_path}")

def main():
    csv_file = "reports/20261215_172212_C1_C2_C3_A1_PD20_PD20_BC5v1.5A_BC5v1.5A.csv"
    
    if not Path(csv_file).exists():
        print(f"❌ CSV not found: {csv_file}")
        return
    
    rows = load_csv(csv_file)
    combos = group_by_combo(rows)
    
    output_path = "reports/20261215_172212_C1_C2_C3_A1_PD20_PD20_BC5v1.5A_BC5v1.5A_v2.xlsx"
    create_doe6_excel_v2(combos, output_path)

if __name__ == '__main__':
    main()
