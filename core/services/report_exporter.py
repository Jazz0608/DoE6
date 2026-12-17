"""CSV and Excel report exporter for DOE6 execution results.
daExcel 格式完全對齊原始 B1-1.Efficiency(115) 分頁，可直接複製貼上。
欄位對應（A=1, B=2, ...）：
  A B C D : 各 port PDO 電壓（行1）/ 電流（行2）/ 單port功率（行3）/ 合計Po（行4 A欄）
  E       : Load percentage (行1=1.0，其他空)
  F       : Pi (AC input，留空等 WT310)
  G       : PF (留空)
  H I J K : 各 port 量測電壓（各 load point）
  L M N O : 各 port 量測電流（各 load point）
  P       : Po = sum(Vo * Io)（各 load point）
  Q       : η = Po / Pi (留空)
  R       : (空)
  S       : η(Avg.) (留空)
  T U V   : DOE VI limits 115V (留空)
  W X Y   : DOE VI limits 230V (留空)
  Z       : Pass/Fail (留空)
每個電壓組合輸出 4 行（電壓/電流/單port功率/合計Po），
H~P 欄每行對應一個 load point（100%/75%/50%/25%）。
"""
import csv
from datetime import datetime
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import (
    Font, PatternFill, Alignment, Border, Side,
)
from openpyxl.utils import get_column_letter

# ------------------------------------------------------------------
# 常數
# ------------------------------------------------------------------
PORT_ORDER = ["C1", "C2", "C3", "A1"]
LOAD_POINTS = [1.0, 0.75, 0.5, 0.25]

CSV_HEADERS = [
    "timestamp", "scenario", "allocation",
    "port", "device", "profile",
    "pdo_voltage", "pdo_current", "load_pct",
    "kt002_voltage", "chroma_voltage", "chroma_current", "chroma_power",
    "wt310_power", "wt310_pf",
    "error",
]


# ------------------------------------------------------------------
# 內部工具
# ------------------------------------------------------------------

def _make_filepath(output_dir, scenario_name, allocation_name, ext):
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_s = scenario_name.replace("+", "_")
    safe_a = allocation_name.replace("+", "_")
    return Path(output_dir) / f"{ts}_{safe_s}_{safe_a}.{ext}"


def _group_by_combo(results: list) -> list:
    """把 results 按 PDO 配置 (port + voltage + current) + load_pct 分組。

    每個 combo:
        {
            'ports':        {port_name: {load_pct: result_dict}},
            'active_ports': [port_name, ...],
            'load_pcts':    [1.0, 0.75, 0.5, 0.25],
        }
    
    一個 combo = 一組特定 PDO 配置（相同的 voltage + current）在所有 load_pct
    """
    # 【改進】先過濾掉 NO_LOAD 記錄
    filtered_results = [r for r in results if r.get("port") != "NO_LOAD"]
    
    combos = []
    i = 0
    n = len(filtered_results)
    
    while i < n:
        combo_ports = {}
        combo_pdo_configs = {}  # 記錄每個埠口的 PDO 配置
        order = []
        
        # 收集一個完整的迭代（直到遇到相同埠口+配置重複）
        while i < n:
            r = filtered_results[i]
            port = r.get("port", "")
            lp = r.get("load_pct", 1.0)
            pdo_v = r.get("pdo_voltage")
            pdo_i = r.get("pdo_current")
            pdo_config = (pdo_v, pdo_i)
            
            if port not in combo_ports:
                # 新埠口，記錄其 PDO 配置
                combo_ports[port] = {}
                combo_pdo_configs[port] = pdo_config
                order.append(port)
            else:
                # 埠口已存在，檢查是否 PDO 配置改變 或 load_pct 重複
                if pdo_config != combo_pdo_configs[port]:
                    # PDO 配置改變，新 combo 開始
                    break
                if lp in combo_ports[port]:
                    # 相同埠口+配置+load_pct 出現，新 combo 開始
                    break
            
            combo_ports[port][lp] = r
            i += 1
        
        if combo_ports:
            load_pcts = sorted(
                set(lp for pmap in combo_ports.values() for lp in pmap.keys()),
                reverse=True,
            )
            combos.append({
                "ports":        combo_ports,
                "active_ports": order,
                "load_pcts":    load_pcts,
            })
    
    return combos


# ------------------------------------------------------------------
# CSV
# ------------------------------------------------------------------

def export_csv(
    results: list,
    scenario_name: str,
    allocation_name: str,
    output_dir: str = "reports",
) -> Path:
    """Write results to a timestamped CSV file.
    
    若結果記錄中包含 'allocation' 欄位，則使用該欄位值（優先）
    否則使用傳入的 allocation_name 參數
    """
    filepath = _make_filepath(output_dir, scenario_name, allocation_name, "csv")
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_HEADERS)
        writer.writeheader()
        for r in results:
            chroma_v = r.get("chroma_voltage")
            chroma_i = r.get("chroma_current")
            chroma_power = (
                round(chroma_v * chroma_i, 3)
                if chroma_v is not None and chroma_i is not None
                else ""
            )
            # 【修復】使用記錄中的 allocation（若存在），否則使用參數值
            record_allocation = r.get("allocation") if "allocation" in r else allocation_name
            
            writer.writerow({
                "timestamp":      now_str,
                "scenario":       scenario_name,
                "allocation":     record_allocation,  # 【修復】使用記錄中的 allocation
                "port":           r.get("port", ""),
                "device":         r.get("device", ""),
                "profile":        r.get("profile", ""),
                "pdo_voltage":    r.get("pdo_voltage", ""),
                "pdo_current":    r.get("pdo_current", ""),
                "load_pct":       r.get("load_pct", 1.0),
                "kt002_voltage":  r.get("kt002_voltage", ""),
                "chroma_voltage": chroma_v if chroma_v is not None else "",
                "chroma_current": chroma_i if chroma_i is not None else "",
                "chroma_power":   chroma_power,
                "wt310_power":    r.get("wt310_power", ""),
                "wt310_pf":       r.get("wt310_pf", ""),
                "error":          r.get("error") or "",
            })
    return filepath


# ------------------------------------------------------------------
# Excel
# ------------------------------------------------------------------

def export_excel(
    results: list,
    scenario_name: str,
    allocation_name: str,
    output_dir: str = "reports",
    all_allocations: list | None = None,
) -> Path:
    """Write results to Excel matching B1-1.Efficiency(115) format.

    all_allocations: list of (allocation_name, results) tuples.
    If provided, all allocations are written to the same sheet (top-down).
    Otherwise, only the single allocation_name/results is written.
    """
    if all_allocations is None:
        all_allocations = [(allocation_name, results)]

    filepath = _make_filepath(output_dir, scenario_name, allocation_name, "xlsx")

    # Styles
    thin = Side(style="thin",   color="BBBBBB")
    med  = Side(style="medium", color="666666")

    def bdr():
        return Border(left=thin, right=thin, top=thin, bottom=thin)

    def bdr_bottom():
        return Border(left=thin, right=thin, top=thin, bottom=med)

    def fill(hex_color):
        return PatternFill("solid", fgColor=hex_color)

    hdr_fill   = fill("4472C4")
    mode_fill  = fill("D9E1F2")
    port_fill  = fill("BDD7EE")
    data_fill  = fill("FFFFFF")
    alt_fill   = fill("EEF4FF")
    empty_fill = fill("F2F2F2")
    err_fill   = fill("FFC7CE")

    hdr_font  = Font(bold=True, color="FFFFFF", size=9)
    mode_font = Font(bold=True, color="1F3864", size=9)
    data_font = Font(size=9)
    err_font  = Font(color="9C0006", size=9)

    ctr = Alignment(horizontal="center", vertical="center", wrap_text=True)
    lft = Alignment(horizontal="left",   vertical="center")

    wb = Workbook()
    ws = wb.active
    safe_s = scenario_name.replace("+", "_")
    safe_a = allocation_name.replace("+", "_")
    ws.title = f"{safe_s}_{safe_a}"[:31]
    
    # 記錄需要標的儲存格（只標出該列實際被用到的判定標準）
    cells_to_highlight = {
        'T': [],  # 只記錄 row number
        'U': [],
        'V': [],
        'W': [],
        'X': [],
        'Y': [],
    }

    for col, width in {
        1: 7, 2: 7, 3: 7, 4: 7,
        5: 6,
        6: 10, 7: 7,
        8: 10, 9: 10, 10: 10, 11: 10,
        12: 10, 13: 10, 14: 10, 15: 10,
        16: 10, 17: 8,
        18: 4,
        19: 8,
        20: 16, 21: 16, 22: 16,
        23: 16, 24: 16, 25: 16,
        26: 10,
        27: 4,   # 空隔
        28: 12,  # AB: 標籤
        29: 10,  # AC: C1 Wire R
        30: 10,  # AD: C2 Wire R
        31: 10,  # AE: C3 Wire R
        32: 10,  # AF: A1 Wire R
        # DOE Level / Voltage Type 選擇區
        15: 10,  # O: DOE Level 標籤
        16: 8,   # P: DOE Level 值
        17: 13,  # Q: Voltage Type 標籤
        18: 16,  # R: Voltage Type 值
        # No Load 區塊
        23: 16,  # W: No Load 判定條件
        24: 10,  # X: No Load 實測值
        25: 10,  # Y: No Load 判定結果
    }.items():
        ws.column_dimensions[get_column_letter(col)].width = width

    # 選擇區欄位
    DOE_COL  = 16   # P1
    TYPE_COL = 18   # R1
    DOE_CELL  = f"${get_column_letter(DOE_COL)}$1"
    TYPE_CELL = f"${get_column_letter(TYPE_COL)}$1"

    # No Load 欄位
    NL_COND_COL = 23   # W1
    NL_MEAS_COL = 24   # X1
    NL_RSLT_COL = 25   # Y1

    # Avg Efficiency Limit 欄（每個 combo 100% 行）
    ETA_COL   = 17   # Q
    ETA_A_COL = 19   # S
    AVG_LIM_COL = 21 # U
    PASS_COL  = 26   # Z

    # Wire R 欄位位置（AC~AF，對應 C1/C2/C3/A1）
    WIRE_R_LABEL_COL = 28         # AB
    WIRE_R_COLS = {
        "C1": 29,   # AC
        "C2": 30,   # AD
        "C3": 31,   # AE
        "A1": 32,   # AF
    }

    # ------------------------------------------------------------------
    # 自動計算各 port 的線路阻抗預設值
    # 從所有 allocation 合併，取最大功率載點（100% load）
    # R = (KT002_V - Chroma_V) / Chroma_I
    # ------------------------------------------------------------------
    all_results_combined = [r for _, rs in all_allocations for r in rs]

    def _calc_wire_r(port_name: str) -> float:
        """找該 port 100% load 的最大功率量測點，計算線路阻抗。"""
        best_r = None
        best_power = -1.0
        for r in all_results_combined:
            if r.get("port") != port_name:
                continue
            if r.get("load_pct", 0) != 1.0:
                continue
            kt_v = r.get("kt002_voltage")
            ch_v = r.get("chroma_voltage")
            ch_i = r.get("chroma_current")
            if kt_v is None or ch_v is None or ch_i is None or ch_i == 0:
                continue
            power = ch_v * ch_i
            if power > best_power:
                best_power = power
                best_r = (kt_v - ch_v) / ch_i
        return round(best_r, 4) if best_r is not None and best_r > 0 else 0.0

    wire_r_defaults = {
        p: _calc_wire_r(p) for p in PORT_ORDER
    }

    # Active ports (排除 NO_LOAD)
    active_ports = sorted(
        set(r["port"] for r in results if r.get("port") != "NO_LOAD"),
        key=lambda p: PORT_ORDER.index(p) if p in PORT_ORDER else 99
    )
    n_ports = len(active_ports)
    mode_label = (
        "Single port mode" if n_ports == 1 else
        "Dual port mode"   if n_ports == 2 else
        "Three port mode"  if n_ports == 3 else
        "Quad Port Mode"
    )

    # Cell writer helper
    def wc(r, c, val=None, f=data_fill, fnt=data_font, fmt=None, aln=ctr):
        cell = ws.cell(row=r, column=c, value=val)
        cell.fill = f
        cell.font = fnt
        cell.alignment = aln
        cell.border = bdr()
        if fmt:
            cell.number_format = fmt
        return cell

    def fill_row(r, f=data_fill):
        for c in range(1, 27):
            if ws.cell(row=r, column=c).value is None:
                cell = ws.cell(row=r, column=c)
                cell.fill = f
                cell.border = bdr()

    # ------------------------------------------------------------------
    # ------------------------------------------------------------------
    # Row 1: Wire R 標籤列 + Product Info + DOE 選擇區 + No Load 區塊
    # ------------------------------------------------------------------
    row = 1
    ws.row_dimensions[row].height = 20

    # Styles 定義
    sel_fill   = fill("FFFF99")
    limit_fill = fill("E2EFDA")
    pass_fill  = fill("C6EFCE")
    fail_fill_v = fill("FFC7CE")

    hl_side   = Side(style="medium", color="FF8000")
    hl_border = Border(left=hl_side, right=hl_side, top=hl_side, bottom=hl_side)

    # AB1：Wire R 標籤
    ws.cell(row=1, column=WIRE_R_LABEL_COL,
            value="Wire R (Ω)").font = Font(bold=True, size=9)
    ws.cell(row=1, column=WIRE_R_LABEL_COL).alignment = ctr

    # AC1~AF1：port 名稱子標籤
    for port_name, col in WIRE_R_COLS.items():
        c = ws.cell(row=1, column=col, value=port_name)
        c.font = Font(bold=True, size=8, color="1F3864")
        c.alignment = ctr

    # ------------------------------------------------------------------
    # Row 1：Product Info（T1 Total Power、U1 Total Power 值）
    # ------------------------------------------------------------------
    
    # T1：Total Power 標籤
    c = ws.cell(1, 20, value="Total Power")
    c.font = Font(bold=True, size=9); c.alignment = ctr
    
    # U1：Total Power 值（黃底，留空讓使用者自行輸入）
    c = ws.cell(1, 21, value="")
    c.fill = sel_fill; c.alignment = ctr; c.border = hl_border
    c.number_format = "0.0##"
    
    # ------------------------------------------------------------------
    # Row 1：DOE Level 選擇（P1）+ Voltage Type 選擇（R1）
    # ------------------------------------------------------------------
    from openpyxl.worksheet.datavalidation import DataValidation

    # O1：DOE Level 標籤
    c = ws.cell(1, 15, value="DOE Level")
    c.font = Font(bold=True, size=9); c.alignment = ctr

    # P1：DOE Level 值（下拉）
    c = ws.cell(1, DOE_COL, value="VI")
    c.font = Font(bold=True, size=10, color="1F3864")
    c.fill = sel_fill; c.alignment = ctr; c.border = hl_border

    dv_doe = DataValidation(
        type="list", formula1='"VI,VII"',
        allow_blank=False, showDropDown=False,
        showErrorMessage=True, errorTitle="Invalid", error='請選擇 VI 或 VII',
    )
    dv_doe.sqref = f"{get_column_letter(DOE_COL)}1"
    ws.add_data_validation(dv_doe)

    # Q1：Voltage Type 標籤
    c = ws.cell(1, 17, value="Voltage Type")
    c.font = Font(bold=True, size=9); c.alignment = ctr

    # R1：Voltage Type 值（下拉）
    c = ws.cell(1, TYPE_COL, value="Multiple-Voltage")
    c.font = Font(bold=True, size=10, color="1F3864")
    c.fill = sel_fill; c.alignment = ctr; c.border = hl_border

    dv_type = DataValidation(
        type="list", formula1='"Single-Voltage,Multiple-Voltage"',
        allow_blank=False, showDropDown=False,
        showErrorMessage=True, errorTitle="Invalid",
        error='請選擇 Single-Voltage 或 Multiple-Voltage',
    )
    dv_type.sqref = f"{get_column_letter(TYPE_COL)}1"
    ws.add_data_validation(dv_type)

    # ------------------------------------------------------------------
    # Row 1：No Load 區塊（W1~Y1）
    # W1 = 判定條件；X1 = 實測值（黃底）；Y1 = 判定結果
    # ------------------------------------------------------------------
    NL_LIMIT_FORMULA = (
        f'IF({TYPE_CELL}="Multiple-Voltage",'
        f'IF({DOE_CELL}="VI",0.3,0.075),'
        f'IF({DOE_CELL}="VI",0.1,0.075))'
    )

    # W1：判定條件（根據 U1 瓦數 + R1 voltage type + P1 DOE 動態決定）
    # 根據 DOE6 標準表 1.1 的 No Load 限值
    
    u1_ref = f"{get_column_letter(21)}1"  # U1
    
    c = ws.cell(1, NL_COND_COL)
    c.value = (
        f'=IF(ISNUMBER({u1_ref}),'
        f'IF({TYPE_CELL}="Multiple-Voltage",'
        f'IF({DOE_CELL}="VI","Multi: ≤0.3W","Multi: ≤0.075W"),'
        f'IF({u1_ref}<=1,'
        f'IF({DOE_CELL}="VI","≤1W VI: ≤0.1W","≤1W VII: ≤0.075W"),'
        f'IF({u1_ref}<=49,'
        f'IF({DOE_CELL}="VI","1~49W VI: ≤0.1W","1~49W VII: ≤0.075W"),'
        f'IF({u1_ref}<=250,'
        f'IF({DOE_CELL}="VI","49~250W VI: ≤0.21W","49~250W VII: ≤0.15W"),'
        f'IF({DOE_CELL}="VI",">250W VI: ≤0.5W",">250W VII: ≤0.15W"))))),'
        f'"未輸入瓦數")'
    )
    c.font = Font(bold=True, size=8); c.alignment = ctr
    c.border = bdr(); c.fill = limit_fill

    # X1：實測值（黃底，自動填入 No Load 功率）
    # 從 results 中找 load_pct=0 或 port=NO_LOAD 的記錄，取 wt310_power
    no_load_power = None
    
    # 優先查找 load_pct == 0 的記錄
    for r in all_results_combined:
        if r.get("load_pct") == 0 and r.get("wt310_power") is not None:
            no_load_power = r.get("wt310_power")
            break
    
    # 如果沒找到，查找 port == "NO_LOAD" 的記錄
    if no_load_power is None:
        for r in all_results_combined:
            if r.get("port") == "NO_LOAD" and r.get("wt310_power") is not None:
                no_load_power = r.get("wt310_power")
                break
    
    c = ws.cell(1, NL_MEAS_COL)
    c.value = no_load_power if no_load_power is not None else ""
    c.fill = sel_fill; c.alignment = ctr
    c.border = hl_border; c.number_format = "0.000"

    # Y1：判定結果（根據表 1.1 的正確 No Load 限值）
    nl_meas_ref = f"{get_column_letter(NL_MEAS_COL)}1"
    
    # 動態 No Load 限值公式（根據 U1、R1、P1）
    NL_LIMIT_FORMULA_DYNAMIC = (
        f'IF({TYPE_CELL}="Multiple-Voltage",'
        f'IF({DOE_CELL}="VI",0.3,0.075),'
        f'IF({u1_ref}<=1,'
        f'IF({DOE_CELL}="VI",0.1,0.075),'
        f'IF({u1_ref}<=49,'
        f'IF({DOE_CELL}="VI",0.1,0.075),'
        f'IF({u1_ref}<=250,'
        f'IF({DOE_CELL}="VI",0.21,0.15),'
        f'IF({DOE_CELL}="VI",0.5,0.15)))))'
    )
    
    c = ws.cell(1, NL_RSLT_COL)
    c.value = (
        f'=IF(ISNUMBER({nl_meas_ref}),'
        f'IF({nl_meas_ref}<={NL_LIMIT_FORMULA_DYNAMIC},"Pass","Fail"),"N/A")'
    )
    c.alignment = ctr; c.border = bdr()

    from openpyxl.formatting.rule import FormulaRule
    nl_rslt_addr = f"{get_column_letter(NL_RSLT_COL)}1"
    ws.conditional_formatting.add(nl_rslt_addr, FormulaRule(
        formula=[f'{nl_rslt_addr}="Pass"'],
        fill=pass_fill, font=Font(bold=True, color="006100")))
    ws.conditional_formatting.add(nl_rslt_addr, FormulaRule(
        formula=[f'{nl_rslt_addr}="Fail"'],
        fill=fail_fill_v, font=Font(bold=True, color="9C0006")))

    # Row 2：說明文字
    row += 1
    ws.row_dimensions[row].height = 14
    c = ws.cell(row, DOE_COL, value='填 "VI" 或 "VII"')
    c.font = Font(italic=True, size=8, color="888888")
    c = ws.cell(row, TYPE_COL, value='填 "Single-Voltage" 或 "Multiple-Voltage"')
    c.font = Font(italic=True, size=8, color="888888")

    # ------------------------------------------------------------------
    # Row 3: Wire R 阻抗值（黃底，可編輯）
    # ------------------------------------------------------------------
    row += 1
    ws.row_dimensions[row].height = 18

    highlight_side = Side(style="medium", color="FF8000")
    highlight_border = Border(
        left=highlight_side, right=highlight_side,
        top=highlight_side, bottom=highlight_side,
    )

    for port_name, col in WIRE_R_COLS.items():
        default_r = wire_r_defaults.get(port_name, 0.0)
        c = ws.cell(row=2, column=col, value=default_r)
        c.font      = Font(bold=True, size=10, color="1F3864")
        c.alignment = ctr
        c.number_format = "0.0000"
        c.fill   = fill("FFFF99")
        c.border = highlight_border

    # 更新公式引用的 Wire R 欄位（現在是 per-port）
    # H欄(col 8) = C1, I欄(col 9) = C2, J欄(col 10) = C3, K欄(col 11) = A1
    WIRE_R_CELLS = {
        "C1": f"${get_column_letter(WIRE_R_COLS['C1'])}$2",
        "C2": f"${get_column_letter(WIRE_R_COLS['C2'])}$2",
        "C3": f"${get_column_letter(WIRE_R_COLS['C3'])}$2",
        "A1": f"${get_column_letter(WIRE_R_COLS['A1'])}$2",
    }

    # ------------------------------------------------------------------
    # 各 allocation 區塊（每個 allocation 包含：
    #   模式標題 + allocation 功率 + 欄位標題 + 數據行）
    # ------------------------------------------------------------------
    for alloc_name, alloc_results in all_allocations:

        active_ports = sorted(
            set(r["port"] for r in alloc_results if r.get("port") != "NO_LOAD"),
            key=lambda p: PORT_ORDER.index(p) if p in PORT_ORDER else 99
        )
        n_ports = len(active_ports)
        mode_label_alloc = (
            "Single port mode" if n_ports == 1 else
            "Dual port mode"   if n_ports == 2 else
            "Three port mode"  if n_ports == 3 else
            "Quad Port Mode"
        )

        combos = _group_by_combo(alloc_results)

        # --- 模式標題列 ---
        row += 1
        ws.row_dimensions[row].height = 16
        wc(row, 1, mode_label_alloc, f=mode_fill, fnt=mode_font, aln=lft)
        wc(row, 6, "Input",          f=mode_fill, fnt=mode_font)
        wc(row, 8, "Output(V)",      f=mode_fill, fnt=mode_font)
        wc(row, 12, "Output(I)",     f=mode_fill, fnt=mode_font)
        fill_row(row, mode_fill)

        # --- allocation 功率列 + Pout 範圍標籤 ---
        row += 1
        ws.row_dimensions[row].height = 16

        # alloc_name 格式是 profile 名稱組合（如 PD45+PD20）
        alloc_parts = alloc_name.split("+")
        alloc_watts = {}
        for idx, pname in enumerate(active_ports):
            if idx < len(alloc_parts):
                profile_name = alloc_parts[idx].strip()
                # 顯示 profile 名稱（如 PD45），不轉換成數字
                alloc_watts[pname] = profile_name

        # 【改進】根據 PORT_ORDER 位置填入埠口名稱，只有在 active_ports 中的埠口才顯示埠口名
        for col_i, pname in enumerate(PORT_ORDER, start=1):
            if col_i <= 4:  # 只處理前 4 欄
                if pname in active_ports:
                    # 這個埠口參與測試，顯示埠口名稱（如 A1）
                    wc(row, col_i, pname,
                       f=port_fill, fnt=Font(bold=True, size=9))
                else:
                    # 這個埠口沒參與測試，顯示 X
                    wc(row, col_i, "X", f=empty_fill, fnt=Font(bold=True, size=9))
        fill_row(row, port_fill)

        # 在埠口標籤行加上 Pout 範圍標籤（合併T:V 和 W:Y）
        # 合併 T:V，放「1w<Pout≦49w」
        ws.merge_cells(f'T{row}:V{row}')
        c = ws.cell(row, 20, value="1w<Pout≦49w")
        c.font = Font(bold=True, size=9, color="1F3864")
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = bdr()
        c.fill = port_fill
        
        # 合併 W:Y，放「49w<Pout≦250w」
        ws.merge_cells(f'W{row}:Y{row}')
        c = ws.cell(row, 23, value="49w<Pout≦250w")
        c.font = Font(bold=True, size=9, color="1F3864")
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = bdr()
        c.fill = port_fill

        # --- 欄位標題列 ---
        row += 1
        ws.row_dimensions[row].height = 32

        # 【改進】根據 active_ports 動態生成標籤
        def get_port_label(port_name):
            """根據埠口名稱和類型生成標籤（例如 C1 → Type-C\n#1）"""
            if port_name.startswith("C"):
                port_num = port_name[1]  # 取 C 後面的數字
                return f"Type-C\n#{port_num}"
            elif port_name.startswith("A"):
                port_num = port_name[1]  # 取 A 後面的數字
                return f"Type-A\n#{port_num}"
            else:
                return port_name

        # 為每個 PORT_ORDER 位置建立標籤（根據是否在 active_ports 中）
        port_positions = {}  # col_idx -> (port_name or None)
        for col_idx, pname in enumerate(PORT_ORDER, start=1):
            if col_idx <= 4:  # 只處理前 4 列
                # 【改進】總是保留所有 4 個埠口的標籤（不管是否參與測試）
                port_positions[col_idx] = pname

        # 建立動態標籤字典（用於標題行）
        dynamic_labels = {}
        
        # 第 1-4 欄：埠口標籤（總是顯示所有 4 個埠口）
        for col_idx in range(1, 5):
            pname = port_positions.get(col_idx)
            if pname:
                # 有埠口在這位置，顯示標籤
                if pname.startswith("C"):
                    port_num = pname[1]
                    dynamic_labels[col_idx] = f"Type-C\n#{port_num}"
                elif pname.startswith("A"):
                    port_num = pname[1]
                    dynamic_labels[col_idx] = f"Type-A\n#{port_num}"
            else:
                # 沒有埠口在這位置
                dynamic_labels[col_idx] = ""

        # 第 5-7 欄：Load, Pi, PF
        dynamic_labels[5] = "Load"
        dynamic_labels[6] = "Pi"
        dynamic_labels[7] = "PF"

        # 第 8-11 欄：PDO 電流（埠口標籤，與第 1-4 欄相同）
        for col_idx in range(8, 12):
            col_offset = col_idx - 8 + 1
            if col_offset <= 4:
                pname = port_positions.get(col_offset)
                if pname:
                    if pname.startswith("C"):
                        port_num = pname[1]
                        dynamic_labels[col_idx] = f"Type-C\n#{port_num}"
                    elif pname.startswith("A"):
                        port_num = pname[1]
                        dynamic_labels[col_idx] = f"Type-A\n#{port_num}"
                else:
                    dynamic_labels[col_idx] = ""

        # 第 12-15 欄：量測電壓（埠口標籤，與第 1-4 欄相同）
        for col_idx in range(12, 16):
            col_offset = col_idx - 12 + 1
            if col_offset <= 4:
                pname = port_positions.get(col_offset)
                if pname:
                    if pname.startswith("C"):
                        port_num = pname[1]
                        dynamic_labels[col_idx] = f"Type-C\n#{port_num}"
                    elif pname.startswith("A"):
                        port_num = pname[1]
                        dynamic_labels[col_idx] = f"Type-A\n#{port_num}"
                else:
                    dynamic_labels[col_idx] = ""

        # 第 16-26 欄：其他欄位
        dynamic_labels[16] = "Po"
        dynamic_labels[17] = "η"
        dynamic_labels[18] = "Load\nRegulation"
        dynamic_labels[19] = "η(Avg.)"
        dynamic_labels[20] = "Single-Voltage\nLow Voltage"
        dynamic_labels[21] = "Single-Voltage\nBasic Voltage"
        dynamic_labels[22] = "Multiple-Voltage"
        dynamic_labels[23] = "Single-Voltage\nLow Voltage"
        dynamic_labels[24] = "Single-Voltage\nBasic Voltage"
        dynamic_labels[25] = "Multiple-Voltage"
        dynamic_labels[26] = "Pass/Fail"

        for col, label in dynamic_labels.items():
            if label:  # 只寫非空標籤
                wc(row, col, label, f=hdr_fill, fnt=hdr_font)

        # --- 數據行：每個 combo 4 行 ---
        for combo_idx, combo in enumerate(combos):
            pm          = combo["ports"]
            combo_aps   = combo["active_ports"]
            load_pcts   = combo["load_pcts"]

            is_alt = (combo_idx % 2 == 1)
            d_fill = alt_fill if is_alt else data_fill

            r100 = {p: pm[p].get(1.0, {}) for p in combo_aps}

            has_error = any(r100[p].get("error") for p in combo_aps)
            r_fill = err_fill if has_error else d_fill
            r_font = err_font if has_error else data_font

            def calc_po(lp):
                """返回 None，让后面用公式填入"""
                return None
            
            def gen_po_formula(row_num, lp):
                """生成 Po 的公式（相乘加總）
                Po = (線補V1)*I1 + (線補V2)*I2 + (線補V3)*I3 + (線補V4)*I4
                其中線補V = Chroma_V + Chroma_I × Wire_R
                """
                terms = []  # 儲存每個 port 的 (線補V)*I 項
                
                for p in combo_aps:
                    rd = pm[p].get(lp, {})
                    ch_v = rd.get("chroma_voltage")
                    ch_i = rd.get("chroma_current")
                    
                    if ch_v is not None and ch_i is not None:
                        # 找該 port 的 Chroma V 和 I 在 H~K, L~O 的列位置
                        port_idx = PORT_ORDER.index(p) if p in PORT_ORDER else 0
                        v_col = 8 + port_idx      # H=8(C1), I=9(C2), J=10(C3), K=11(A1)
                        i_col = 12 + port_idx     # L=12(C1), M=13(C2), N=14(C3), O=15(A1)
                        wire_r_cell = WIRE_R_CELLS.get(p, "$AC$2")
                        
                        v_col_letter = get_column_letter(v_col)
                        i_col_letter = get_column_letter(i_col)
                        
                        # 線補後的電壓 = V + I × Wire_R
                        # 項 = (V + I × Wire_R) * I
                        term = f"({v_col_letter}{row_num}+{i_col_letter}{row_num}*{wire_r_cell})*{i_col_letter}{row_num}"
                        terms.append(term)
                
                # 生成相乘加總公式
                if terms:
                    return "=" + "+".join(terms)
                else:
                    return None

            for sub_row in range(4):
                row += 1
                ws.row_dimensions[row].height = 15

                row_fill = r_fill if sub_row == 0 else d_fill
                row_font = r_font if sub_row == 0 else data_font

                def wr(c, val=None, fmt=None):
                    return wc(row, c, val, f=row_fill, fnt=row_font, fmt=fmt)

                def wr_empty(c):
                    cell = ws.cell(row=row, column=c, value=None)
                    cell.fill = empty_fill
                    cell.font = data_font
                    cell.alignment = ctr
                    cell.border = bdr()

                # 【先定義 lp】讓它可以被後續使用
                lp = load_pcts[sub_row] if sub_row < len(load_pcts) else None

                # A~D 欄
                for col_i, pname in enumerate(PORT_ORDER, start=1):
                    # 【先檢查 sub_row==3 且 col_i==1 的特殊情況（合計行）】
                    if sub_row == 3 and col_i == 1:
                        # A 欄：合計公式（必須執行，不管 rd 是否為 None）
                        rated_w_row = row - 1  # 額定瓦數在 sub_row==2 (row-1)
                        formula = f'=SUM(A{rated_w_row}:D{rated_w_row})'
                        cell = ws.cell(row=row, column=col_i, value=formula)
                        cell.fill = row_fill; cell.font = row_font
                        cell.alignment = ctr; cell.border = bdr()
                        cell.number_format = "0.0##"
                    # 【其他情況】正常處理
                    elif pname in combo_aps:
                        rd = pm[pname].get(lp, {})
                        if rd is not None:
                            pdo_v = float(rd.get("pdo_voltage") or 0)
                            pdo_i = float(rd.get("pdo_current") or 0)
                            rated_w = pdo_v * pdo_i  # 額定瓦數 = V × I

                            if sub_row == 0:
                                wr(col_i, pdo_v, "0.0##")
                            elif sub_row == 1:
                                wr(col_i, pdo_i, "0.00##")
                            elif sub_row == 2:
                                # 【修正】第 3 行：使用公式計算額定瓦數
                                # A~D 欄：顯示該埠口的額定瓦數公式（如果埠口被測試）
                                col_letter = get_column_letter(col_i)
                                v_row = row - 2  # 電壓行
                                i_row = row - 1  # 電流行
                                
                                formula = (
                                    f'=IF({col_letter}{i_row}="",'
                                    f'"",'
                                    f'{col_letter}{v_row}*{col_letter}{i_row})'
                                )
                                cell = ws.cell(row=row, column=col_i, value=formula)
                                cell.fill = row_fill; cell.font = row_font
                                cell.alignment = ctr; cell.border = bdr()
                                cell.number_format = "0.0##"
                            else:
                                # sub_row == 3（B~D 欄：空白）
                                wr(col_i, None)
                        else:
                            wr_empty(col_i)
                    else:
                        wr_empty(col_i)

                # E：Load
                wr(5, lp, "0.00")

                # F, G：Pi, PF（WT310）
                if lp is not None:
                    rd_pi    = pm[combo_aps[0]].get(lp, {}) if combo_aps else {}
                    wt_power = rd_pi.get("wt310_power")
                    wt_pf    = rd_pi.get("wt310_pf")
                    wr(6, round(wt_power, 3) if wt_power is not None else None, "0.000")
                    wr(7, round(wt_pf, 4)    if wt_pf    is not None else None, "0.0000")
                else:
                    wr(6, None)
                    wr(7, None)

                # H~K：Chroma V + Chroma I × Wire R per port
                for col_i, pname in enumerate(PORT_ORDER, start=8):
                    if pname in combo_aps and lp is not None:
                        rd   = pm[pname].get(lp, {})
                        ch_v = rd.get("chroma_voltage")
                        ch_i = rd.get("chroma_current")
                        wire_r_cell = WIRE_R_CELLS.get(pname, "$AC$2")
                        if ch_v is not None and ch_i is not None:
                            formula = f"={round(ch_v, 4)}+{round(ch_i, 4)}*{wire_r_cell}"
                            cell = ws.cell(row=row, column=col_i, value=formula)
                            cell.fill = row_fill; cell.font = row_font
                            cell.alignment = ctr; cell.border = bdr()
                            cell.number_format = "0.000"
                        elif ch_v is not None:
                            formula = f"={round(ch_v, 4)}+0*{wire_r_cell}"
                            cell = ws.cell(row=row, column=col_i, value=formula)
                            cell.fill = row_fill; cell.font = row_font
                            cell.alignment = ctr; cell.border = bdr()
                            cell.number_format = "0.000"
                        else:
                            wr(col_i, None)
                    elif pname in combo_aps:
                        wr(col_i, None)
                    else:
                        wr_empty(col_i)

                # L~O：量測電流
                for col_i, pname in enumerate(PORT_ORDER, start=12):
                    if pname in combo_aps and lp is not None:
                        rd   = pm[pname].get(lp, {})
                        ch_i = rd.get("chroma_current")
                        wr(col_i, round(ch_i, 3) if ch_i is not None else None, "0.000")
                    elif pname in combo_aps:
                        wr(col_i, None)
                    else:
                        wr_empty(col_i)

                # P：Po（使用公式，含線補）
                if lp is not None:
                    po_formula = gen_po_formula(row, lp)
                    if po_formula:
                        c = ws.cell(row=row, column=16)
                        c.value = po_formula
                        c.fill = row_fill; c.font = row_font
                        c.alignment = ctr; c.border = bdr()
                        c.number_format = "0.000"
                    else:
                        wr(16, None)
                else:
                    wr(16, None)

                # Q：η = Po/Pi（每個載點）
                pi_ref = f"F{row}"
                po_ref = f"P{row}"
                c = ws.cell(row, ETA_COL)
                c.value = f'=IF(AND(ISNUMBER({pi_ref}),{pi_ref}>0),{po_ref}/{pi_ref},"")'
                c.number_format = "0.0000"
                c.alignment = ctr
                c.border = Border(left=thin, right=thin, top=thin, bottom=thin)
                c.fill = row_fill
                c.font = row_font

                # R：空
                wr(18, None)

                # S：η(Avg.)，只在 100% 行（sub_row==0）計算
                if sub_row == 0:
                    r75, r50, r25 = row+1, row+2, row+3
                    c = ws.cell(row, ETA_A_COL)

                    # R 欄：Load Regulation = |V_25% - V_100%| / V_nom（只在 100% 行，且只有單 port）
                    r25_row = row + 3
                    
                    # 只在單 port 時計算，否則空白
                    if n_ports == 1:
                        # 找到該埠口在 H~K 欄的位置（H=C1, I=C2, J=C3, K=A1）
                        active_port = active_ports[0] if active_ports else None
                        port_col_map = {"C1": 8, "C2": 9, "C3": 10, "A1": 11}
                        v_col = port_col_map.get(active_port, 8)  # 預設 H 欄
                        v_col_letter = get_column_letter(v_col)
                        
                        # 找到該埠口在 A~D 欄的位置（A=C1, B=C2, C=C3, D=A1）
                        port_idx = PORT_ORDER.index(active_port) if active_port in PORT_ORDER else 0
                        vnom_col = port_idx + 1  # A~D 對應 col 1~4
                        vnom_col_letter = get_column_letter(vnom_col)
                        
                        v_100 = f"{v_col_letter}{row}"
                        v_25  = f"{v_col_letter}{r25_row}"
                        vnom  = f"{vnom_col_letter}{row}"
                        
                        lr_cell = ws.cell(row, 18)
                        lr_cell.value = (
                            f'=IF(AND(ISNUMBER({v_100}),ISNUMBER({v_25}),{vnom}>0),'
                            f'ABS({v_25}-{v_100})/{vnom},"N/A")'
                        )
                    else:
                        # 多 port 時空白
                        lr_cell = ws.cell(row, 18)
                        lr_cell.value = ""
                    
                    lr_cell.number_format = "0.00%"
                    lr_cell.alignment = ctr
                    lr_cell.border = bdr()
                    lr_cell.fill = row_fill
                    lr_cell.font = row_font
                    c.value = (
                        f'=IF(COUNTA(Q{row},Q{r75},Q{r50},Q{r25})=4,'
                        f'AVERAGE(Q{row},Q{r75},Q{r50},Q{r25}),"")'
                    )
                    c.number_format = "0.0000"
                    c.alignment = ctr
                    c.border = bdr()
                    c.fill = row_fill
                    c.font = row_font

                    # T~Y：6 種判定條件（對齊參考 Excel）
                    max_v_ref = f"MAX(A{row},B{row},C{row},D{row})"

                    # 【先計算判定條件】判定要用哪個標準
                    # 【修正】定義額定瓦數引用（用於 T/U/V/W/X/Y/Z 公式）
                    # 100% load 行在 sub_row==0，合計瓦數行在 row+3（該 combo 的第 4 行）
                    rated_w_row = row + 3  # 合計瓦數行（該 combo 的第 4 行）
                    rated_w_ref = f"A{rated_w_row}"
                    
                    # 決定使用哪個限值欄（T/U/V/W/X/Y）
                    # 邏輯來自 Z 欄：
                    # - Single-Voltage + 額定P<49 + Max_V<6 → T
                    # - Single-Voltage + 額定P<49 + Max_V≥6 → U
                    # - Single-Voltage + 額定P≥49 + Max_V<6 → W
                    # - Single-Voltage + 額定P≥49 + Max_V≥6 → X
                    # - Multiple-Voltage + 額定P<49 → V
                    # - Multiple-Voltage + 額定P≥49 → Y
                    
                    # T：Single-Voltage Low Voltage limit
                    # 【修正】使用額定瓦數而非實測 Po
                    c = ws.cell(row, 20)
                    c.value = (
                        f'=IF({DOE_CELL}="VI",'
                        f'IF({rated_w_ref}<=1,0.517*{rated_w_ref}+0.087,'
                        f'IF({rated_w_ref}<=49,0.0834*LN({rated_w_ref})-0.0014*{rated_w_ref}+0.609,0.87)),'
                        f'IF({rated_w_ref}<=1,0.517*{rated_w_ref}+0.091,'
                        f'IF({rated_w_ref}<=49,0.0834*LN({rated_w_ref})-0.0011*{rated_w_ref}+0.609,0.88)))'
                    )
                    c.number_format = "0.0000"; c.alignment = ctr; c.border = bdr()

                    # U：Single-Voltage Basic Voltage limit
                    # 【修正】使用額定瓦數而非實測 Po
                    c = ws.cell(row, 21)
                    c.value = (
                        f'=IF({DOE_CELL}="VI",'
                        f'IF({rated_w_ref}<=1,0.5*{rated_w_ref}+0.16,'
                        f'IF({rated_w_ref}<=49,0.071*LN({rated_w_ref})-0.0014*{rated_w_ref}+0.67,0.88)),'
                        f'IF({rated_w_ref}<=1,0.5*{rated_w_ref}+0.169,'
                        f'IF({rated_w_ref}<=49,0.071*LN({rated_w_ref})-0.00115*{rated_w_ref}+0.67,0.89)))'
                    )
                    c.number_format = "0.0000"; c.alignment = ctr; c.border = bdr()

                    # V：Multiple-Voltage limit
                    # 【修正】使用額定瓦數而非實測 Po
                    c = ws.cell(row, 22)
                    c.value = (
                        f'=IF({DOE_CELL}="VI",'
                        f'IF({rated_w_ref}<=1,0.497*{rated_w_ref}+0.067,'
                        f'IF({rated_w_ref}<=49,0.075*LN({rated_w_ref})+0.561,0.86)),'
                        f'IF({rated_w_ref}<=1,0.497*{rated_w_ref}+0.067,'
                        f'IF({rated_w_ref}<=49,0.0782*LN({rated_w_ref})-0.0013*{rated_w_ref}+0.643,0.885)))'
                    )
                    c.number_format = "0.0000"; c.alignment = ctr; c.border = bdr()

                    # W：SV Low ≥49W（固定值）
                    c = ws.cell(row, 23)
                    c.value = f'=IF({DOE_CELL}="VI",0.87,0.88)'
                    c.number_format = "0.0000"; c.alignment = ctr; c.border = bdr()

                    # X：SV Basic ≥49W（固定值）
                    c = ws.cell(row, 24)
                    c.value = f'=IF({DOE_CELL}="VI",0.88,0.89)'
                    c.number_format = "0.0000"; c.alignment = ctr; c.border = bdr()

                    # Y：MV ≥49W（固定值）
                    c = ws.cell(row, 25)
                    c.value = f'=IF({DOE_CELL}="VI",0.86,0.885)'
                    c.number_format = "0.0000"; c.alignment = ctr; c.border = bdr()

                    # Z：完整判定（對齊參考 Excel）
                    # Single: 額定Pout<49 → max_V<6→T, else→U; 額定Pout≥49 → max_V<6→W, else→X
                    # Multiple: 額定Pout<49 → V; 額定Pout≥49 → Y
                    # 【已在前面定義】rated_w_row, rated_w_ref
                    eta_a_ref = f"S{row}"
                    limit_expr = (
                        f'IF({TYPE_CELL}="Single-Voltage",'
                        f'IF({rated_w_ref}<49,'
                        f'IF({max_v_ref}<6,T{row},U{row}),'
                        f'IF({max_v_ref}<6,W{row},X{row})),'
                        f'IF({rated_w_ref}<49,V{row},Y{row}))'
                    )
                    c = ws.cell(row, PASS_COL)
                    c.value = (
                        f'=IF(ISNUMBER({eta_a_ref}),'
                        f'IF({eta_a_ref}>={limit_expr},"Pass","Fail"),"N/A")'
                    )
                    c.alignment = ctr; c.border = bdr()

                    # 【記錄被使用的判定標準條件】
                    # 根據判定邏輯，記錄每個判定標準被使用的條件
                    # 稍後用條件格式標出
                    # 【修正】使用額定瓦數而非實測 Po（row + 3）
                    cells_to_highlight['T'].append((row, f'AND({TYPE_CELL}="Single-Voltage",{rated_w_ref}<49,{max_v_ref}<6)'))
                    cells_to_highlight['U'].append((row, f'AND({TYPE_CELL}="Single-Voltage",{rated_w_ref}<49,{max_v_ref}>=6)'))
                    cells_to_highlight['V'].append((row, f'AND({TYPE_CELL}="Multiple-Voltage",{rated_w_ref}<49)'))
                    cells_to_highlight['W'].append((row, f'AND({TYPE_CELL}="Single-Voltage",{rated_w_ref}>=49,{max_v_ref}<6)'))
                    cells_to_highlight['X'].append((row, f'AND({TYPE_CELL}="Single-Voltage",{rated_w_ref}>=49,{max_v_ref}>=6)'))
                    cells_to_highlight['Y'].append((row, f'AND({TYPE_CELL}="Multiple-Voltage",{rated_w_ref}>=49)'))

                    from openpyxl.formatting.rule import FormulaRule
                    z_addr = f"Z{row}"
                    s_addr = f"S{row}"
                    ws.conditional_formatting.add(z_addr, FormulaRule(
                        formula=[f'{z_addr}="Pass"'],
                        fill=pass_fill, font=Font(bold=True, color="006100")))
                    ws.conditional_formatting.add(z_addr, FormulaRule(
                        formula=[f'{z_addr}="Fail"'],
                        fill=fail_fill_v, font=Font(bold=True, color="9C0006")))
                    ws.conditional_formatting.add(s_addr, FormulaRule(
                        formula=[f'AND(ISNUMBER({s_addr}),{s_addr}>={limit_expr})'],
                        fill=pass_fill))
                    ws.conditional_formatting.add(s_addr, FormulaRule(
                        formula=[f'AND(ISNUMBER({s_addr}),{s_addr}<{limit_expr})'],
                        fill=fail_fill_v))
                else:
                    # 75%/50%/25% 行：S/U/T~Y/Z 留空
                    for c_idx in [ETA_A_COL, AVG_LIM_COL, PASS_COL,
                                  20, 21, 22, 23, 24, 25]:
                        wr(c_idx, None)

            # combo 區塊結束後加粗底線
            for c in range(1, 27):
                ws.cell(row=row, column=c).border = bdr_bottom()
        
        row += 1

    # ------------------------------------------------------------------
    # 【標記被使用的判定標準】用條件格式標出被實際使用的欄位（藍色粗體）
    # ------------------------------------------------------------------
    col_map = {'T': 20, 'U': 21, 'V': 22, 'W': 23, 'X': 24, 'Y': 25}
    
    from openpyxl.formatting.rule import FormulaRule
    
    # 創建一個底色藍色的填充（淺藍）
    blue_fill_light = PatternFill(start_color="CCDDFF", end_color="CCDDFF", fill_type="solid")
    
    # 由於 openpyxl 有限制，我們改用底色標記
    for col_letter, cell_list in cells_to_highlight.items():
        for row_num, condition in cell_list:
            cell_ref = f"{get_column_letter(col_map[col_letter])}{row_num}"
            # 加條件格式：當該判定標準被使用時，套用淺藍底色
            ws.conditional_formatting.add(cell_ref, FormulaRule(
                formula=[condition],
                fill=blue_fill_light
            ))

    # ------------------------------------------------------------------
    # 凍結前 3 行（Wire R 標籤 + 阻值 + 空行）
    # ------------------------------------------------------------------
    ws.freeze_panes = "A5"
    
    # 【修正】強制 Excel 重新計算所有公式
    # 設置 workbook 的 calcPr 屬性，讓 Excel 開啟時自動重新計算
    wb.calculation.calcMode = 'auto'
    wb.calculation.calcOnSave = True
    
    wb.save(filepath)
    return filepath
