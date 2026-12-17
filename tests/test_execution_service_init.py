from core.services.execution_service import (
    ExecutionService,
)

service = ExecutionService()

print(
    service.device_manager.get_all()
)