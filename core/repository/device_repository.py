from pathlib import Path

from .yaml_repository import (
    YamlRepository,
)


class DeviceRepository:

    @staticmethod
    def load(path: str):
        """Load devices from YAML file.
        
        Supports:
        - New format: {load_mode: "...", devices: [...]}
        - Old format: [device1, device2, ...]
        - Missing file: returns empty list
        """
        try:
            data = YamlRepository.load_yaml(
                path
            )
        except FileNotFoundError:
            # 【改進】文件不存在時返回空列表，不拋出異常
            return []

        # 【改進】兼容新格式（dict with "devices"）和舊格式（direct list）
        if isinstance(data, dict):
            return data.get("devices", [])
        elif isinstance(data, list):
            # 舊格式：直接是 device list
            return data
        else:
            return []

    @staticmethod
    def save(
        path: str,
        devices,
    ):

        data = {
            "devices": devices
        }

        path = Path(path)

        YamlRepository.save_yaml(
            str(path),
            data
        )