from pathlib import Path

from .yaml_repository import YamlRepository


class PowerProfileRepository:

    @staticmethod
    def load(path: str):

        data = YamlRepository.load_yaml(path)

        return data.get(
            "power_profiles",
            []
        )

    @staticmethod
    def save(
        path: str,
        profiles
    ):

        data = {
            "power_profiles": profiles
        }

        path = Path(path)

        YamlRepository.save_yaml(
            str(path),
            data
        )