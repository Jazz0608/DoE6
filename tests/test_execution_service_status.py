from core.services.execution_service import (
    ExecutionService,
)

service = ExecutionService()

service.device_manager.connect(
    "KT002_A"
)

service.device_manager.error(
    "KT002_A",
    "USB timeout"
)

print(
    service.device_manager.get_dashboard_data()
)