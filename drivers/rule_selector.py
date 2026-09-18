from drivers.rule_models import RuleSet


def select_rule(
    standard,
    power_type,
    pout,
):
    if (
        standard == "DOE_VI"
        and power_type == "Multiple-Voltage"
    ):

        if pout <= 49:

            return RuleSet(
                standard=standard,
                power_type=power_type,
                efficiency_limit=0.86,
                no_load_limit=0.30,
            )

        return RuleSet(
            standard=standard,
            power_type=power_type,
            efficiency_limit=0.86,
            no_load_limit=0.30,
        )

    raise ValueError(
        "Rule not implemented"
    )