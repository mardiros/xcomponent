from typing import Any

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
                    <head>
                        {head}
                    </head>
                    <body>
                        {children}
                    </body>
                </html>
            </>
        """

    @catalog.component(namespace="tests.unittests.conftest")
    def HtmlHead(globals: Any) -> str:
        return """
            <>
                <title>{globals.title}</title>
                {
                    if (globals.description) <>
                        <meta name="description" content={globals.description}/>
                    </>
                }
                <meta charset="UTF-8"/>
            </>
        """

    @catalog.component(namespace="tests.unittests.conftest")
    def HelloWebPage(globals: Any) -> str:
        return """
        <Layout head={<HtmlHead />}>
            <h1>Hello, world!</h1>
        </Layout>
        """

    return HelloWebPage


def test_catalog_render(HelloWebPage: Component):
    assert HelloWebPage(globals={"title": "my title", "description": ""}) == (
        "<!DOCTYPE html><html><head><title>my title</title>"
        '<meta charset="UTF-8"/>'
        "</head><body><h1>Hello, world!</h1></body></html>"
    )
