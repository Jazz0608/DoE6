from drivers.efficiency_judge import (
    calculate_efficiency,
    judge_efficiency,
)

efficiency = calculate_efficiency(
    input_power=32.950,
    output_power=29.607,
)

print(
    f"Efficiency = "
    f"{efficiency:.6f}"
)

result = judge_efficiency(
    efficiency,
    0.86,
)

print(
    f"PASS = {result}"
)