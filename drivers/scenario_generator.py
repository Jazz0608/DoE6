from itertools import combinations


def generate_scenarios(port_names):

    scenarios = []

    for size in range(1, len(port_names) + 1):

        for combo in combinations(port_names, size):

            scenarios.append(list(combo))

    return scenarios
