def calculate_efficiency(
    input_power,
    output_power,
):
    return (
        output_power /
        input_power
    )


def judge_efficiency(
    efficiency,
    limit,
):
    return (
        efficiency >= limit
    )