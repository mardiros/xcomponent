import pytest
from xcomponent import Catalog, XNode


class Request:
    def url_for(self, view_name: str):
        return f"https://{view_name}"


@pytest.fixture(autouse=True)
def components(catalog: Catalog):

    @catalog.property(namespace="app")
    def theme() -> str:
        return "light"

    @catalog.property(namespace="framework")
    def request() -> Request:
        raise NotImplementedError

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

    @catalog.component
    def Page2(title: str, children: XNode) -> str:
        return """
        from framework import request;
        from layout import Layout;

        <>
            <Layout title="sign in">
                <a href={request.url_for("sign-in")}>Sign In</a>
            </Layout>
        </>
        """


def test_context_default(catalog: Catalog):
    assert catalog.render("""<Page/>""") == (
        "<!DOCTYPE html><html><head><title>hello</title></head>"
        '<body class="light"><div>Hello context</div></body></html>'
    )


def test_context_override(catalog: Catalog):
    assert catalog.render("""<Page/>""", properties={"app.theme": "dark"}) == (
        "<!DOCTYPE html><html><head><title>hello</title></head>"
        '<body class="dark"><div>Hello context</div></body></html>'
    )


@pytest.mark.parametrize("kwargs", [{}, {"context": {}}])
def test_context_no_default_raises(catalog: Catalog, kwargs: dict[str, str]):
    with pytest.raises(NotImplementedError):
        catalog.render("""<Page2/>""", params=kwargs)


def test_context_no_default(catalog: Catalog):
    assert catalog.render(
        """<Page2/>""", properties={"framework.request": Request()}
    ) == (
        "<!DOCTYPE html><html><head><title>sign in</title></head>"
        '<body class="light"><a href="https://sign-in">Sign In</a></body></html>'
    )
