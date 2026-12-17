from drivers.report_models import ReportRow


def build_report_row(
    result,
    efficiency,
    efficiency_pass,
    no_load_pass,
    final_pass,
):
    return ReportRow(
        pdo_voltage=result.pdo_voltage,
        load_current=result.load_current,

        input_power=result.input_power,

        output_voltage=result.output_voltage,
        output_current=result.output_current,
        output_power=result.output_power,

        efficiency=efficiency,

        efficiency_pass=efficiency_pass,
        no_load_pass=no_load_pass,
        final_pass=final_pass,
    )