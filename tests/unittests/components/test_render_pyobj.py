import pytest
from xcomponent import Catalog, Component


class MyStr(str): ...


@pytest.fixture()
def DummyStrNode(catalog: Catalog):

    @catalog.component(namespace="tests.unittests.conftest")
    def DummyStrNode(identifier: MyStr) -> str:
        return """
        <>{identifier}</>
        """

    return DummyStrNode


@pytest.mark.parametrize(
    "value,expected",
    [
        pytest.param("woot", "woot"),
        pytest.param("<woot/>", "&lt;woot/&gt;"),
    ],
)
def test_catalog_render_customstr(DummyStrNode: Component, value: str, expected: str):
    assert DummyStrNode(MyStr(value)) == expected
