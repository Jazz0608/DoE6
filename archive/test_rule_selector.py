from drivers.rule_selector import (
    select_rule,
)

rule = select_rule(
    standard="DOE_VI",
    power_type="Multiple-Voltage",
    pout=65,
)

print(rule)