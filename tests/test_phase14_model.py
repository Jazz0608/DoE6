from drivers.test_data_models import TestResult
from drivers.result_repository import TestResultRepository


repo = TestResultRepository()

repo.add(
    TestResult(
        pdo_voltage=5,
        load_current=0.5,
        kt002_voltage=5.104,
        input_power=3.032,
        output_voltage=5.084,
        output_current=0.500,
        output_power=2.539,
    )
)

for result in repo.all():
    print(result)