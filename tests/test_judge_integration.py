from drivers.test_data_models import TestResult
from drivers.result_repository import TestResultRepository

from drivers.efficiency_judge import (
    calculate_efficiency,
    judge_efficiency,
)

from drivers.no_load_judge import (
    judge_no_load,
)

from drivers.final_judge import (
    judge_final,
)

from drivers.rule_selector import (
    select_rule,
)


repo = TestResultRepository()

repo.add(
    TestResult(
        pdo_voltage=15,
        load_current=2.0,

        kt002_voltage=14.879,

        input_power=32.950,

        output_voltage=14.791,
        output_current=1.997,
        output_power=29.607,
    )
)

rule = select_rule(
    standard="DOE_VI",
    power_type="Multiple-Voltage",
    pout=65,
)

for result in repo.all():

    efficiency = calculate_efficiency(
        input_power=result.input_power,
        output_power=result.output_power,
    )

    efficiency_pass = judge_efficiency(
        efficiency,
        rule.efficiency_limit,
    )

    no_load_pass = judge_no_load(
        no_load_power=0.17,
        limit=rule.no_load_limit,
    )

    final_pass = judge_final(
        efficiency_pass,
        no_load_pass,
    )

    print()
    print("Judge Result")
    print("-" * 40)

    print(
        f"Efficiency      = {efficiency:.6f}"
    )

    print(
        f"Efficiency PASS = {efficiency_pass}"
    )

    print(
        f"No Load PASS    = {no_load_pass}"
    )

    print(
        f"Final PASS      = {final_pass}"
    )