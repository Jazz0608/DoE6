from openpyxl import Workbook


def export_excel(rows, filename):

    wb = Workbook()

    ws = wb.active
    ws.title = "DOE6_Result"

    ws.append(
        [
            "PDO_V",
            "LOAD_A",
            "PI_W",
            "VO_V",
            "IO_A",
            "PO_W",
            "EFFICIENCY",
            "EFF_PASS",
            "NOLOAD_PASS",
            "FINAL_PASS",
        ]
    )

    for row in rows:

        ws.append(
            [
                row.pdo_voltage,
                row.load_current,

                row.input_power,

                row.output_voltage,
                row.output_current,
                row.output_power,

                row.efficiency,

                row.efficiency_pass,
                row.no_load_pass,
                row.final_pass,
            ]
        )

    wb.save(filename)