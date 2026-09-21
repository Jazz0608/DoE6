from drivers.test_data_models import TestResult

from drivers.report_builder import (
    build_report_row,
)

result = TestResult(
    pdo_voltage=15,
    load_current=2.0,

    kt002_voltage=14.879,

    input_power=32.950,

    output_voltage=14.791,
    output_current=1.997,
    output_power=29.607,
)

row = build_report_row(
    result=result,

    efficiency=0.8985,

    efficiency_pass=True,

    no_load_pass=True,

    final_pass=True,
)

print(row)