from drivers.product_profile_models import (
    ProductProfile,
    TestPoint,
)

PROFILE = ProductProfile(
    name="Demo PD Charger",

    test_points=[
        TestPoint(5, 0.5),
        TestPoint(9, 1.0),
        TestPoint(12, 2.0),
        TestPoint(15, 2.0),
    ],
)