import pytest
from xcomponent import Catalog, XNode


@pytest.fixture(autouse=True)
def components(catalog: Catalog):

    @catalog.property(namespace="app")
    def theme() -> str:
        return "light"

    @catalog.component(namespace="layout")
    def Layout(title: str, children: XNode) -> str:
        return """
        from app import theme;

        <>
            <!DOCTYPE html>
            <html>
                <head>
                    <title>{title}</title>
                </head>
                <body class={theme}>
                    {children}
                </body>
            </html>
        </>
        """

    @catalog.component
    def Page(title: str, children: XNode) -> str:
        return """
        from layout import Layout;

        <>
            <Layout title="hello">
                <div>Hello context</div>
            </Layout>
        </>
        """


def test_context_default(catalog: Catalog):
    assert catalog.render("""<Page/>""") == (
        "<!DOCTYPE html><html><head><title>hello</title></head>"
        '<body class="light"><div>Hello context</div></body></html>'
    )


def test_context_override(catalog: Catalog):
    request = object()
    catalog.property("request", namespace="http")(request)
    assert catalog.render("""<Page/>""", context={"app.theme": "dark"}) == (
        "<!DOCTYPE html><html><head><title>hello</title></head>"
        '<body class="dark"><div>Hello context</div></body></html>'
    )
