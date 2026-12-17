from drivers.report_models import ReportRow

from drivers.report_excel_exporter import (
    export_excel,
)

rows = [

    ReportRow(
        pdo_voltage=15,
        load_current=2.0,

        input_power=32.95,

        output_voltage=14.791,
        output_current=1.997,
        output_power=29.607,

        efficiency=0.8985,

        efficiency_pass=True,
        no_load_pass=True,
        final_pass=True,
    )

]

export_excel(
    rows,
    "DOE6_Result.xlsx",
)

print("Excel Export Complete")