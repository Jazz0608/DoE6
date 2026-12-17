from drivers.product_builder import create_product_configuration
from drivers.allocation_builder import create_empty_allocations

config = create_product_configuration(
    "100W_2C2A",
    [
        ("C1", "PD"),
        ("C2", "PD"),
        ("A1", "QC"),
        ("A2", "QC"),
    ],
)

allocations = create_empty_allocations(config)

print(f"Allocations: {len(allocations)}")

for item in allocations:
    print(item)
