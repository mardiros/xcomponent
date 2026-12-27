import pytest
from pydantic import BaseModel, ConfigDict, Field
from xcomponent import Catalog, Component, Markup


class Product(BaseModel):
    name: str = Field()
    description: Markup = Field(...)

    model_config = ConfigDict(arbitrary_types_allowed=True)


@pytest.fixture()
def ProductDescription(catalog: Catalog):

    @catalog.component(namespace="tests.unittests.conftest")
    def ProductDescription(product: Product) -> str:
        return """
        <dl>
            <dt>name</dt>
            <dd>{product.name}</dd>

            <dt>description</dt>
            <dd>{product.description}</dd>
        </dl>
        """

    return ProductDescription


def test_catalog_render_markupsafe(ProductDescription: Component):
    assert ProductDescription(
        Product(name="<h1>disk</h1>", description=Markup("<h4>NVMe disk</h4>")),
    ) == (
        "<dl><dt>name</dt><dd>&lt;h1&gt;disk&lt;/h1&gt;</dd>"
        "<dt>description</dt><dd><h4>NVMe disk</h4></dd></dl>"
    )
