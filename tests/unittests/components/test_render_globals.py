import pytest
from xcomponent import Catalog, Component, XNode


@pytest.fixture()
def HelloWebPage(catalog: Catalog):
    @catalog.component(namespace="tests.unittests.conftest")
    def Layout(head: XNode, children: XNode) -> str:
        return """
            <>
                <!DOCTYPE html>
                <html>
                    <body>
                        {children}
                    </body>
                </html>
            </>
        """

    @catalog.component(namespace="tests.unittests.conftest")
    def HelloWebPage() -> str:
        return """
        <Layout>
            <h1>Hello, world!</h1>
        </Layout>
        """

    return HelloWebPage


def test_catalog_render(HelloWebPage: Component):
    assert HelloWebPage() == (
        "<!DOCTYPE html><html><body><h1>Hello, world!</h1></body></html>"
    )
