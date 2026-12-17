#!/usr/bin/env python3
"""
將現有 CSV 轉換為新格式 Excel（含 Po 公式和線補）

參考 20261215_172212_C1_C2_C3_A1_PD20_PD20_BC5v1.5A_BC5v1.5A.csv
輸出格式對標 DoE6_F9P411_231020.xlsx 的 B1-1.Efficiency(115) sheet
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
    """按 PDO 組合分組。"""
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

def create_doe6_excel_with_formulas(combos, output_path):
    """生成 Excel 報告，Po 使用公式（含線補）。"""
    wb = Workbook()
    ws = wb.active
    ws.title = "B1-1.Efficiency(115)"
    
    # 樣式
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    combo_header_fill = PatternFill(start_color="203864", end_color="203864", fill_type="solid")
    combo_header_font = Font(bold=True, color="FFFFFF")
    label_fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
    label_font = Font(bold=True, size=10)
    data_fill = PatternFill(start_color="E7F3FF", end_color="E7F3FF", fill_type="solid")
    po_fill = PatternFill(start_color="FFFF99", end_color="FFFF99", fill_type="solid")
    po_font = Font(bold=True, color="CC0000")
    
    border = Border(
        left=Side(style='thin', color='000000'),
        right=Side(style='thin', color='000000'),
        top=Side(style='thin', color='000000'),
        bottom=Side(style='thin', color='000000')
    )
    
    PORT_ORDER = ['C1', 'C2', 'C3', 'A1']
    LOAD_POINTS = [1.0, 0.75, 0.5, 0.25]
    
    # Wire_R 預設值（預留，可自己編輯）
    WIRE_R_COLS = {
        "C1": 29,   # AC
        "C2": 30,   # AD
        "C3": 31,   # AE
        "A1": 32,   # AF
    }
    
    WIRE_R_CELLS = {
        "C1": "$AC$2",
        "C2": "$AD$2",
        "C3": "$AE$2",
        "A1": "$AF$2",
    }
    
    current_row = 1
    
    # 頂部標題
    ws[f'A{current_row}'] = "DOE VI Test Report - B1-1.Efficiency (115V) with Po Formula"
    title_cell = ws[f'A{current_row}']
    title_cell.font = Font(bold=True, size=14, color="FFFFFF")
    title_cell.fill = header_fill
    ws.merge_cells(f'A{current_row}:Z{current_row}')
    current_row += 1
    ws[f'A{current_row}'] = f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    current_row += 1
    
    # 遍歷每個 combo
    for combo_idx, combo in enumerate(combos):
        pdo_v = combo['pdo_v']
        pdo_i = combo['pdo_i']
        ports = combo['ports']
        
        # Combo 標題
        ws[f'A{current_row}'] = f"Configuration: {pdo_v}V / {pdo_i}A"
        combo_title = ws[f'A{current_row}']
        combo_title.font = combo_header_font
        combo_title.fill = combo_header_fill
        ws.merge_cells(f'A{current_row}:P{current_row}')
        current_row += 1
        
        # 建立 port 列映射
        col_map = {}  # port -> column number
        col_idx = 1
        
        # 寫入 port 欄位名
        ws.cell(row=current_row, column=1, value="Parameter")
        col_idx = 2
        for port in PORT_ORDER:
            if port in ports:
                cell = ws.cell(row=current_row, column=col_idx)
                cell.value = port
                cell.font = combo_header_font
                cell.fill = combo_header_fill
                cell.border = border
                cell.alignment = Alignment(horizontal='center')
                col_map[port] = col_idx
                col_idx += 1
        
        # Po 欄
        po_col = col_idx
        ws.cell(row=current_row, column=po_col, value="Po")
        ws.cell(row=current_row, column=po_col).fill = combo_header_fill
        ws.cell(row=current_row, column=po_col).font = combo_header_font
        
        # Pi 欄
        pi_col = po_col + 1
        ws.cell(row=current_row, column=pi_col, value="Pi")
        ws.cell(row=current_row, column=pi_col).fill = combo_header_fill
        ws.cell(row=current_row, column=pi_col).font = combo_header_font
        
        # η 欄
        eta_col = pi_col + 1
        ws.cell(row=current_row, column=eta_col, value="η")
        ws.cell(row=current_row, column=eta_col).fill = combo_header_fill
        ws.cell(row=current_row, column=eta_col).font = combo_header_font
        
        current_row += 1
        
        # 行1: PDO 電壓
        ws.cell(row=current_row, column=1, value="PDO V (V)")
        ws.cell(row=current_row, column=1).fill = label_fill
        ws.cell(row=current_row, column=1).font = label_font
        for port, col in col_map.items():
            cell = ws.cell(row=current_row, column=col)
            cell.value = float(pdo_v)
            cell.number_format = '0'
            cell.alignment = Alignment(horizontal='center')
        current_row += 1
        
        # 行2: PDO 電流
        ws.cell(row=current_row, column=1, value="PDO I (A)")
        ws.cell(row=current_row, column=1).fill = label_fill
        ws.cell(row=current_row, column=1).font = label_font
        for port, col in col_map.items():
            cell = ws.cell(row=current_row, column=col)
            cell.value = float(pdo_i)
            cell.number_format = '0.00'
            cell.alignment = Alignment(horizontal='center')
        current_row += 1
        
        # 建立各 load point 的行索引
        load_data = {}
        
        for load_pct in LOAD_POINTS:
            load_label = f"{load_pct*100:.0f}%"
            
            # 量測電壓 @ load_pct
            v_row = current_row
            ws.cell(row=current_row, column=1, value=f"V @ {load_label}")
            ws.cell(row=current_row, column=1).fill = label_fill
            
            v_cols = []
            pi_val = None
            for port, col in col_map.items():
                if load_pct in ports[port]:
                    v_val = ports[port][load_pct].get('chroma_voltage', '')
                    try:
                        v_val = float(v_val) if v_val else ''
                    except:
                        v_val = ''
                    
                    cell = ws.cell(row=current_row, column=col)
                    cell.value = v_val
                    if v_val:
                        cell.number_format = '0.00'
                        cell.fill = data_fill
                        v_cols.append((col, v_val))
                    cell.alignment = Alignment(horizontal='center')
                    
                    # 順便取 Pi
                    if pi_val is None:
                        pi_str = ports[port][load_pct].get('wt310_power', '')
                        try:
                            pi_val = float(pi_str) if pi_str else None
                        except:
                            pi_val = None
            
            # Po 欄（稍後填公式）
            po_cell = ws.cell(row=current_row, column=po_col)
            po_cell.fill = po_fill
            po_cell.font = po_font
            
            current_row += 1
            
            # 量測電流 @ load_pct
            i_row = current_row
            ws.cell(row=current_row, column=1, value=f"I @ {load_label}")
            ws.cell(row=current_row, column=1).fill = label_fill
            
            i_cols = []
            pf_val = None
            for port, col in col_map.items():
                if load_pct in ports[port]:
                    i_val = ports[port][load_pct].get('chroma_current', '')
                    try:
                        i_val = float(i_val) if i_val else ''
                    except:
                        i_val = ''
                    
                    cell = ws.cell(row=current_row, column=col)
                    cell.value = i_val
                    if i_val:
                        cell.number_format = '0.00'
                        cell.fill = data_fill
                        i_cols.append((col, i_val))
                    cell.alignment = Alignment(horizontal='center')
                    
                    # 順便取 PF
                    if pf_val is None:
                        pf_str = ports[port][load_pct].get('wt310_pf', '')
                        try:
                            pf_val = float(pf_str) if pf_str else None
                        except:
                            pf_val = None
            
            # Pi 欄
            pi_cell = ws.cell(row=current_row, column=pi_col)
            if pi_val is not None:
                pi_cell.value = pi_val
                pi_cell.number_format = '0.000'
            pi_cell.fill = PatternFill(start_color="FFE699", end_color="FFE699", fill_type="solid")
            
            # η 欄（暫空）
            eta_cell = ws.cell(row=current_row, column=eta_col)
            eta_cell.fill = PatternFill(start_color="92D050", end_color="92D050", fill_type="solid")
            
            current_row += 1
            
            # 儲存此 load point 的信息
            load_data[load_pct] = {
                'v_row': v_row,
                'i_row': i_row,
                'v_cols': v_cols,
                'i_cols': i_cols,
                'po_cell': po_cell,
                'pi_val': pi_val,
            }
        
        # 【關鍵】填入所有 Po 公式（含線補）
        for load_pct, data in load_data.items():
            po_cell = data['po_cell']
            v_cols = data['v_cols']
            i_cols = data['i_cols']
            
            if v_cols and i_cols and len(v_cols) == len(i_cols):
                # 構建 SUMPRODUCT 公式，含線補
                # Po = SUMPRODUCT((V1+I1*$AC$2, V2+I2*$AD$2, ...), (I1, I2, ...))
                v_terms = []
                i_terms = []
                
                for (v_col, v_val), (i_col, i_val) in zip(v_cols, i_cols):
                    v_col_letter = get_column_letter(v_col)
                    i_col_letter = get_column_letter(i_col)
                    
                    # 找該 port 的 wire_r_cell
                    port_names = list(col_map.keys())
                    port_idx = list(col_map.values()).index(v_col)
                    port = port_names[port_idx]
                    wire_r_cell = WIRE_R_CELLS.get(port, "$AC$2")
                    
                    # 線補後的電壓 = V + I × Wire_R
                    v_corrected = f"({v_col_letter}{data['v_row']}+{i_col_letter}{data['i_row']}*{wire_r_cell})"
                    v_terms.append(v_corrected)
                    i_terms.append(f"{i_col_letter}{data['i_row']}")
                
                v_range = ",".join(v_terms)
                i_range = ",".join(i_terms)
                po_formula = f"=SUMPRODUCT({v_range},{i_range})"
                
                po_cell.value = po_formula
                po_cell.number_format = '0.000'
        
        current_row += 1  # 組別之間空一行
    
    # 調整欄寬
    ws.column_dimensions['A'].width = 16
    for col in range(2, 35):
        ws.column_dimensions[get_column_letter(col)].width = 13
    
    wb.save(output_path)
    print(f"✅ Excel report with Po formulas saved: {output_path}")

def main():
    csv_file = "reports/20261215_172212_C1_C2_C3_A1_PD20_PD20_BC5v1.5A_BC5v1.5A.csv"
    
    if not Path(csv_file).exists():
        print(f"❌ CSV not found: {csv_file}")
        return
    
    rows = load_csv(csv_file)
    combos = group_by_combo(rows)
    
    output_path = "reports/20261215_172212_C1_C2_C3_A1_PD20_PD20_BC5v1.5A_BC5v1.5A_Po_Formula.xlsx"
    create_doe6_excel_with_formulas(combos, output_path)
    print(f"\n✅ Done! 檔案已生成，可以先檢查 Po 公式是否正確")

if __name__ == '__main__':
    main()
