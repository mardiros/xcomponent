import pytest
from xcomponent import Catalog, XNode


@pytest.fixture(autouse=True)
def ParagraphBlock(catalog: Catalog):

    @catalog.component()
    def ParagraphBlock(title: str, tagline: str, children: XNode) -> str:
        return """
        <>
            <h1>{title}</h1>
            <em>{tagline}</em>
            <p>{children}</p>
        </>
        """

    return ParagraphBlock


def test_catalog_render(catalog: Catalog):
    assert catalog.render(
        "<ParagraphBlock title='my title' tagline='the more the'>oooh</ParagraphBlock>"
    ) == ("<h1>my title</h1><em>the more the</em><p>oooh</p>")
