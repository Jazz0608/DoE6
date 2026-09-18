from drivers.final_judge import (
    judge_final,
)

result = judge_final(
    efficiency_pass=True,
    no_load_pass=True,
)

print(
    f"FINAL PASS = {result}"
)