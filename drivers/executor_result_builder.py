from drivers.test_data_models import TestResult


def build_test_result(point, kt_result, load_result, power_result):
    return TestResult(
        pdo_voltage=point.voltage,
        load_current=point.current,
        kt002_voltage=kt_result.measured_voltage,
        input_power=power_result.power,
        output_voltage=load_result.voltage,
        output_current=load_result.current,
        output_power=load_result.power,
    )
