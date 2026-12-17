from dataclasses import dataclass, field

from core.models import ProductModel


@dataclass
class ProjectSession:
    product_model: ProductModel = field(
        default_factory=ProductModel
    )

    filename: str | None = None

    modified: bool = False