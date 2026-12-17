from datetime import datetime

class DeviceManager:

    def __init__(self):
        self._devices = {}

    def register(self, name):
        self._devices[name] = {
            "name": name,
            "connected": False,
            "error_count": 0,
            "last_error": None,
            "last_seen": None,
            "disconnect_reason": None,
        }
        return self._devices[name]

    def get(self, name):
        return self._devices[name]

    def connect(self, name):
        self._devices[name]["connected"] = True
        self._devices[name]["last_seen"] = (
            datetime.now().isoformat()
        )

    def disconnect(
        self,
        name,
        reason=None,
    ):
        self._devices[name]["connected"] = False
        self._devices[name][
            "disconnect_reason"
        ] = reason
    
    def error(self, name, message=None):
        self._devices[name]["error_count"] += 1
        self._devices[name]["last_error"] = message

    def get_all(self):
        return self._devices

    def is_connected(self, name):
        return self._devices[name]["connected"]

    def get_health_summary(
        self,
        name,
    ):
        device = self._devices[name]

        return {
            "name": device["name"],
            "connected": device["connected"],
            "error_count": device["error_count"],
            "last_error": device["last_error"],
            "last_seen": device["last_seen"],
            "disconnect_reason":
                device["disconnect_reason"],
        }

    def get_all_health_summary(
        self,
    ):
        return [
            self.get_health_summary(
                name
            )
            for name in self._devices
        ]

    def get_health_status(
        self,
        name,
    ):
        device = self._devices[name]

        if device["connected"]:
            return "ONLINE"

        if device["error_count"] > 0:
            return "ERROR"

        return "OFFLINE"

    def get_dashboard_data(
        self,
    ):
        return [
            {
                "name": name,
                "status": self.get_health_status(
                    name
                ),
                **self.get_health_summary(
                    name
                ),
            }
            for name in self._devices
        ]