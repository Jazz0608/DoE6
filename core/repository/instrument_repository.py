from pathlib import Path

from .yaml_repository import YamlRepository


class InstrumentRepository:

    @staticmethod
    def load(path: str) -> list:
        """Load instruments from YAML.

        Returns a list of instrument dicts:
            [
                {
                    "name": "CHROMA_1",
                    "type": "chroma6312",
                    "port": "/dev/ttyUSB0",
                    "channels": [
                        {"ch": 1, "port": "C1"},
                        {"ch": 2, "port": "C2"},
                    ],
                },
                ...
            ]
        """
        data = YamlRepository.load_yaml(path)
        return data.get("instruments", [])

    @staticmethod
    def save(path: str, instruments: list) -> None:
        """Save instruments list back to YAML."""
        data = {"instruments": instruments}
        YamlRepository.save_yaml(str(Path(path)), data)
