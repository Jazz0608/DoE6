from pathlib import Path

import yaml


class YamlRepository:

    @staticmethod
    def load_yaml(path: str) -> dict:
        path = Path(path)

        with open(
            path,
            "r",
            encoding="utf-8"
        ) as f:
            return yaml.safe_load(f) or {}

    @staticmethod
    def save_yaml(
        path: str,
        data: dict
    ) -> None:

        path = Path(path)

        with open(
            path,
            "w",
            encoding="utf-8"
        ) as f:
            yaml.safe_dump(
                data,
                f,
                allow_unicode=True,
                sort_keys=False,
            )