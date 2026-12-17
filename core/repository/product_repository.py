from core.models import ProductInfo
from core.models import ProductModel
from core.models import PortModel

from .yaml_repository import YamlRepository


class ProductRepository:

    @staticmethod
    def load(path: str) -> ProductModel:

        data = YamlRepository.load_yaml(path)

        model = ProductModel()

        model.product_info = ProductInfo(
            model_name=data.get(
                "product_name",
                ""
            ),
            vendor=data.get(
                "vendor",
                ""
            ),
            total_power=float(
                data.get(
                    "total_power",
                    0
                )
            ),
        )

        for port in data.get(
            "ports",
            []
        ):
            model.ports.append(
                PortModel(
                    name=port.get(
                        "port_name",
                        ""
                    ),
                    port_type=port.get(
                        "protocol",
                        ""
                    ),
                    enabled=port.get(
                        "enabled",
                        True
                    ),
                )
            )

        return model