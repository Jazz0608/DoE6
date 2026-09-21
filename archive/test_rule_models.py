from drivers.rule_models import RuleSet


rule = RuleSet(
    standard="DOE_VI",
    power_type="Multiple-Voltage",
    efficiency_limit=0.86,
    no_load_limit=0.30,
)

print(rule)