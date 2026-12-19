import pytest
from xcomponent import Catalog


@pytest.fixture(autouse=True)
def HelloWorld(catalog: Catalog):

    @catalog.component
    def HelloWorld(name: str = "world") -> str:
        return """<p>Hello {name}</p>"""

    return HelloWorld


@pytest.mark.parametrize(
    "component,expected",
    [
        pytest.param(
            "<HelloWorld />",
            "<p>Hello world</p>",
            id="default_args",
        ),
    ],
)
def test_types(catalog: Catalog, component: str, expected: str):
    assert catalog.render(component) == expected
