from typing import Any

import pytest
from xcomponent import Catalog, Component, XNode


class DummyObject:
    @property
    def type(self) -> str:
        return "Dummy"

    @property
    def title(self) -> str:
        return "a dummy title"


@pytest.fixture(autouse=True)
def Article(catalog: Catalog):

    @catalog.component
    def Article(globals: Any):
        return """
        <div>{globals.dummy.type}</div>
        """

    return Article


@pytest.fixture(autouse=True)
def HtmlHead(catalog: Catalog):
    @catalog.component
    def HtmlHead(title: str = "") -> str:
        """
        Component to render the root html head tag.
        """
        return """
            <head>
                <title>{title}</title>
            </head>
        """

    return HtmlHead


@pytest.fixture(autouse=True)
def Page(catalog: Catalog):
    @catalog.component
    def Page(head: XNode):
        return """
        <html>{head}<body><Article /></body></html>
        """

    return Page


def test_render_property(Article: Component):
    assert Article(globals={"dummy": DummyObject()}) == "<div>Dummy</div>"


def test_render_nested_property(catalog: Catalog):
    assert catalog.render(
        "<Page head={<HtmlHead title={globals.dummy.title}/>}/>",
        {"globals": {"dummy": DummyObject()}},
    ) == (
        "<html><head><title>a dummy title</title></head>"
        "<body><div>Dummy</div></body></html>"
    )
