#!/usr/bin/env python3
"""
將 CSV 測試結果轉換為 DOE6 標準 Excel 格式（含 Po 和效率公式）。

格式說明：
  每個 PDO 組合對應 1 個表格區塊，包含 4 行：
    行1: PDO 電壓、電流、單 port 功率、合計 Po
    行2: 量測電壓（4 個 load point）
    行3: 量測電流（4 個 load point）
    行4: AC input Pi、功率因數、效率

參考舊版 DOE6 表格結構，Po 和效率使用公式而非硬編碼值。
"""

import csv
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from datetime import datetime

def load_csv(csv_path):
    """讀取 CSV 測試結果，排除 NO_LOAD 行。"""
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    
    # 排除 NO_LOAD
    return [r for r in rows if r.get('port') != 'NO_LOAD']

def group_by_combo(rows):
    """按 PDO 組合（voltage + current）分組。
    
    返回: [
        {
            'pdo_v': '5', 'pdo_i': '3.0',
            'ports': ['C1', 'C2', ...],
            'data': {port: {load_pct: row_dict, ...}, ...}
        },
        ...
    ]
    """
    combos = {}
    
    for row in rows:
        pdo_v = row['pdo_voltage']
        pdo_i = row['pdo_current']
        key = (pdo_v, pdo_i)
        
        if key not in combos:
            combos[key] = {
                'pdo_v': pdo_v,
                'pdo_i': pdo_i,
                'ports': {},
            }
        
        port = row['port']
        load_pct = float(row['load_pct'])
        
        if port not in combos[key]['ports']:
            combos[key]['ports'][port] = {}
        
        combos[key]['ports'][port][load_pct] = row
    
    # 轉為列表並排序
    combo_list = list(combos.values())
    combo_list.sort(key=lambda x: (float(x['pdo_v']), float(x['pdo_i'])))
    
    return combo_list

def create_doe6_excel(combos, output_path):
    """根據 DOE6 標準格式創建 Excel（含 Po 和效率公式）。
    
    結構（對齐原始 B1-1.Efficiency 表格）：
      列 A-D: 各 port 的電壓/電流/單 port 功率/合計 Po
      列 E: Load %
      列 F: Pi (AC input)
      列 G: PF
      列 H-K: 量測電壓（4 個 load point）
      列 L-O: 量測電流（4 個 load point）
      列 P: Po = SUMPRODUCT(V_row, I_row)
      列 Q: η = Po / Pi * 100
    """
    wb = Workbook()
    ws = wb.active
    ws.title = "Test Results"
    
    # 樣式
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    result_fill = PatternFill(start_color="90EE90", end_color="90EE90", fill_type="solid")
    
    PORT_ORDER = ['C1', 'C2', 'C3', 'A1']
    LOAD_POINTS = [1.0, 0.75, 0.5, 0.25]  # 由高到低排序
    
    current_row = 1
    
    # 寫入標題
    ws[f'A{current_row}'] = "DOE6 Test Results (B1-1.Efficiency 115V Format)"
    ws[f'A{current_row}'].font = Font(bold=True, size=12)
    current_row += 2
    
    # 遍歷每個 combo
    for combo_idx, combo in enumerate(combos):
        pdo_v = combo['pdo_v']
        pdo_i = combo['pdo_i']
        ports = combo['ports']
        
        # 標題
        ws[f'A{current_row}'] = f"PDO: {pdo_v}V / {pdo_i}A"
        ws[f'A{current_row}'].font = Font(bold=True, size=11, color="FFFFFF")
        ws[f'A{current_row}'].fill = PatternFill(start_color="203864", end_color="203864", fill_type="solid")
        ws.merge_cells(f'A{current_row}:Q{current_row}')
        current_row += 1
        
        # 子標題行（Port 名稱）
        v_row = current_row
        col_idx = 1
        ws.cell(row=current_row, column=col_idx, value="Port")
        col_idx += 1
        
        v_col_map = {}  # port -> column
        for load_pct in LOAD_POINTS:
            for port in PORT_ORDER:
                if port in ports:
                    if port not in v_col_map:
                        v_col_map[port] = []
                    v_col_map[port].append(col_idx)
                    ws.cell(row=current_row, column=col_idx, value=port)
                    col_idx += 1
        
        # Po 和結果欄的列映射
        po_col = col_idx + 1
        pi_col = po_col + 2
        pf_col = pi_col + 1
        eta_col = pf_col + 1
        
        ws.cell(row=current_row, column=po_col, value="Po")
        ws.cell(row=current_row, column=pi_col, value="Pi")
        ws.cell(row=current_row, column=pf_col, value="PF")
        ws.cell(row=current_row, column=eta_col, value="η (%)")
        ws.cell(row=current_row, column=eta_col).fill = result_fill
        
        current_row += 1
        
        # Load point 副標題
        col_idx = 1
        ws.cell(row=current_row, column=col_idx, value="Load %")
        col_idx += 1
        
        load_col_map = {}  # load_pct -> [col1, col2, ...]
        for load_pct in LOAD_POINTS:
            if load_pct not in load_col_map:
                load_col_map[load_pct] = []
            for port in PORT_ORDER:
                if port in ports:
                    load_col_map[load_pct].append(col_idx)
                    ws.cell(row=current_row, column=col_idx, value=f"{load_pct*100:.0f}%")
                    col_idx += 1
        
        current_row += 1
        
        # 數據行（電壓）
        v_data_row = current_row
        col_idx = 1
        ws.cell(row=current_row, column=col_idx, value="V (V)")
        col_idx += 1
        
        v_col_data = []
        for load_pct in LOAD_POINTS:
            for port in PORT_ORDER:
                if port in ports:
                    if load_pct in ports[port]:
                        v_value = ports[port][load_pct].get('chroma_voltage', '')
                        try:
                            v_value = float(v_value) if v_value else ''
                        except:
                            v_value = ''
                        ws.cell(row=current_row, column=col_idx, value=v_value)
                        if v_value:
                            ws.cell(row=current_row, column=col_idx).number_format = '0.00'
                        v_col_data.append(col_idx)
                    col_idx += 1
        
        current_row += 1
        
        # 數據行（電流）
        i_data_row = current_row
        col_idx = 1
        ws.cell(row=current_row, column=col_idx, value="I (A)")
        col_idx += 1
        
        i_col_data = []
        for load_pct in LOAD_POINTS:
            for port in PORT_ORDER:
                if port in ports:
                    if load_pct in ports[port]:
                        i_value = ports[port][load_pct].get('chroma_current', '')
                        try:
                            i_value = float(i_value) if i_value else ''
                        except:
                            i_value = ''
                        ws.cell(row=current_row, column=col_idx, value=i_value)
                        if i_value:
                            ws.cell(row=current_row, column=col_idx).number_format = '0.00'
                        i_col_data.append(col_idx)
                    col_idx += 1
        
        current_row += 1
        
        # 結果行（Po / Pi / PF / η）
        result_row = current_row
        col_idx = 1
        ws.cell(row=current_row, column=col_idx, value="Result")
        col_idx += 1
        
        # 收集 Pi 和 PF 數據
        pi_dict = {}
        pf_dict = {}
        for load_pct in LOAD_POINTS:
            for port in PORT_ORDER:
                if port in ports and load_pct in ports[port]:
                    if load_pct not in pi_dict:
                        pi_value = ports[port][load_pct].get('wt310_power', '')
                        pf_value = ports[port][load_pct].get('wt310_pf', '')
                        try:
                            pi_dict[load_pct] = float(pi_value) if pi_value else ''
                            pf_dict[load_pct] = float(pf_value) if pf_value else ''
                        except:
                            pi_dict[load_pct] = ''
                            pf_dict[load_pct] = ''
                    break
        
        # Po 公式: SUMPRODUCT(V_cols, I_cols)
        v_cols_str = ','.join([get_column_letter(c) + str(v_data_row) for c in v_col_data])
        i_cols_str = ','.join([get_column_letter(c) + str(i_data_row) for c in i_col_data])
        
        # 寫入 Po 公式
        ws.cell(row=result_row, column=po_col, value=f"=SUMPRODUCT({v_cols_str},{i_cols_str})")
        ws.cell(row=result_row, column=po_col).number_format = '0.000'
        ws.cell(row=result_row, column=po_col).fill = result_fill
        
        # 寫入 Pi 和 PF
        for load_pct_idx, load_pct in enumerate(LOAD_POINTS):
            pi_val = pi_dict.get(load_pct, '')
            pf_val = pf_dict.get(load_pct, '')
            
            # Pi 寫在對應的 load_pct 子欄
            pi_cell = ws.cell(row=result_row, column=pi_col)
            if load_pct_idx == 0:  # 第一個 load point 寫 Pi
                pi_cell.value = pi_val
                if pi_val:
                    pi_cell.number_format = '0.000'
            
            pf_cell = ws.cell(row=result_row, column=pf_col)
            if load_pct_idx == 0:  # 第一個 load point 寫 PF
                pf_cell.value = pf_val
                if pf_val:
                    pf_cell.number_format = '0.0000'
        
        # 效率公式: η = Po / Pi * 100
        eta_cell = ws.cell(row=result_row, column=eta_col)
        eta_cell.value = f"={get_column_letter(po_col)}{result_row}/{get_column_letter(pi_col)}{result_row}*100"
        eta_cell.number_format = '0.00'
        eta_cell.fill = result_fill
        
        current_row += 2  # 組別之間空一行
    
    # 調整欄寬
    ws.column_dimensions['A'].width = 12
    for col in range(2, 20):
        ws.column_dimensions[get_column_letter(col)].width = 11
    
    # 保存
    wb.save(output_path)
    print(f"✅ Excel report saved: {output_path}")

def main():
    csv_file = "reports/20261215_172212_C1_C2_C3_A1_PD20_PD20_BC5v1.5A_BC5v1.5A.csv"
    
    if not Path(csv_file).exists():
        print(f"❌ CSV file not found: {csv_file}")
        return
    
    # 讀取 CSV
    rows = load_csv(csv_file)
    print(f"Loaded {len(rows)} rows from CSV")
    
    # 分組
    combos = group_by_combo(rows)
    print(f"Found {len(combos)} PDO combos")
    
    # 生成 Excel
    output_path = "reports/20261215_172212_C1_C2_C3_A1_PD20_PD20_BC5v1.5A_BC5v1.5A_v1.xlsx"
    create_doe6_excel(combos, output_path)

if __name__ == '__main__':
    main()
