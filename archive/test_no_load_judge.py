from drivers.no_load_judge import (
    judge_no_load,
)

result = judge_no_load(
    no_load_power=0.17,
    limit=0.30,
)

print(
    f"PASS = {result}"
)