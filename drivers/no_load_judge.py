def judge_no_load(
    no_load_power,
    limit,
):
    return (
        no_load_power <= limit
    )