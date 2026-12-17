from dataclasses import asdict
import yaml


def save_configuration(configuration, filename):

    with open(filename, 'w', encoding='utf-8') as f:
        yaml.safe_dump(
            asdict(configuration),
            f,
            allow_unicode=True,
            sort_keys=False,
        )


def load_configuration(filename):

    with open(filename, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)
