import pytest
from xcomponent import Catalog, XNode


@pytest.fixture(autouse=True)
def HelloWebPage(catalog: Catalog):

    @catalog.component
    def HtmlHead(title: str, description: str = "") -> str:
        return """
        <head>
            <title>{title}</title>
        </head>
        """

    @catalog.component
    def Layout(title: str, children: XNode) -> str:
        return """
            <>
                <!DOCTYPE html>
                <html>
                    <HtmlHead title={title}/>
                    <body>
                        {children}
                    </body>
                </html>
            </>
        """

    @catalog.component()
    def HelloWebPage(title: str) -> str:
        return """
        <Layout title={title}>
            <h1>Hello, world!"</h1>
        </Layout>
        """

    return HelloWebPage


def test_catalog_render(catalog: Catalog):
    assert catalog.render("<HelloWebPage title='my title'/>") == (
        "<!DOCTYPE html><html><head><title>my title</title>"
        '</head><body><h1>Hello, world!"</h1></body></html>'
    )
