import pytest
from xcomponent import Catalog, Component


@pytest.fixture(autouse=True)
def UselessComponent(catalog: Catalog) -> Component:
    @catalog.component
    def UselessComponent() -> str:
        return """<>{/* I am the most useless component you ever see! */}</>"""

    return UselessComponent


@pytest.fixture(autouse=True)
def Two(catalog: Catalog) -> Component:
    @catalog.component
    def Two() -> str:
        return """<>{
            /* A boring comment that only product 2 */
            1 + 1
        }</>"""

    return Two


@pytest.mark.parametrize(
    "template,expected",
    [
        pytest.param("<UselessComponent/>", "", id="comment only"),
        pytest.param("<Two/>", "2", id="comment with binary operation"),
    ],
)
def test_comment(catalog: Catalog, template: str, expected: str):
    assert catalog.render(template) == expected
