from drivers.profile_loader import load_profile
from drivers.result_repository import TestResultRepository
from drivers.test_data_models import TestResult

repo = TestResultRepository()
profile = load_profile("demo_pd_charger")

for point in profile.test_points:
    repo.add(
        TestResult(
            pdo_voltage=point.voltage,
            load_current=point.current,
            kt002_voltage=point.voltage,
            input_power=0.0,
            output_voltage=0.0,
            output_current=0.0,
            output_power=0.0,
        )
    )

print(f"Results: {len(repo.all())}")
for r in repo.all():
    print(r)
