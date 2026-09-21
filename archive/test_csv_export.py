from drivers.report_models import ReportRow
from drivers.report_csv_exporter import export_csv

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

export_csv(
    rows,
    "DOE6_Result.csv",
)

print("CSV Export Complete")