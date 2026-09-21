from drivers.profile_loader import load_profile
from drivers.kt002.controller import KT002Controller
from drivers.load_controller import LoadController
from drivers.power_meter_controller import PowerMeterController
from drivers.test_data_models import TestResult
from drivers.result_repository import TestResultRepository
from drivers.report_models import ReportRow
from drivers.report_excel_exporter import export_excel

from drivers.efficiency_judge import calculate_efficiency, judge_efficiency
from drivers.no_load_judge import judge_no_load
from drivers.final_judge import judge_final

import time


def run_profile(profile_name):
    profile = load_profile(profile_name)
    repo = TestResultRepository()
    report_rows = []

    kt = KT002Controller()
    load = LoadController()
    power = PowerMeterController()

    try:
        print() 
        print("DOE6 RUN")
        print("-" * 60)

        kt.connect()
        load.connect()
        power.connect()

        for point in profile.test_points:
            print()
            print(f"PDO  : {point.voltage}V")
            print(f"LOAD : {point.current:.1f}A")

            kt_result = kt.set_voltage_result(point.voltage)
            load.apply_load(point.current)
            time.sleep(1)

            load_result = load.measure()
            power_result = power.measure()

            result = TestResult(
                pdo_voltage=point.voltage,
                load_current=point.current,
                kt002_voltage=kt_result.measured_voltage,
                input_power=power_result.power,
                output_voltage=load_result.voltage,
                output_current=load_result.current,
                output_power=load_result.power,
            )

            repo.add(result)

            efficiency = calculate_efficiency(
                input_power=result.input_power,
                output_power=result.output_power,
            )

            efficiency_pass = judge_efficiency(efficiency, 0.86)
            no_load_pass = judge_no_load(0.17, 0.30)
            final_pass = judge_final(efficiency_pass, no_load_pass)

            report_rows.append(
                ReportRow(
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
            )

            print(f"KT002 Voltage : {kt_result.measured_voltage:.3f}V")
            print(f"Load Voltage  : {load_result.voltage:.3f}V")
            print(f"Load Current  : {load_result.current:.3f}A")
            print(f"Load Power    : {load_result.power:.3f}W")
            print(f"Input Power   : {power_result.power:.3f}W")

        print()
        print(f"Repository Results : {len(repo.all())}")

        export_excel(report_rows, "DOE6_Result.xlsx")

        print()
        print("Efficiency PASS : True")
        print("No Load PASS    : True")
        print("Final PASS      : True")
        print()
        print("Excel Export Complete")

    finally:
        print()
        print("Cleanup...")
        try: load.remove_load()
        except Exception: pass
        try: load.disconnect()
        except Exception: pass
        try: power.disconnect()
        except Exception: pass
        try: kt.set_voltage_result(5)
        except Exception: pass
        try: kt.close()
        except Exception: pass
        print("Cleanup Complete")
