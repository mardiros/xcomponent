from dataclasses import dataclass
from typing import Any

import pytest
from xcomponent import Catalog, XNode


@dataclass
class App:
    name: str


@pytest.fixture
def catalog():
    return Catalog()


@pytest.fixture(autouse=True)
def base_catalog(catalog: Catalog):

    @catalog.component(namespace="base")
    def Header(title: str) -> str:
        return "<h1 class='xl'>{title}</h1>"

    @catalog.component(namespace="base")
    def Content(children: XNode) -> str:
        return "<div>{children}</div>"


@pytest.fixture(autouse=True)
def layout_catalog(catalog: Catalog):

    @catalog.component(namespace="layout")
    def Header(title: str) -> str:
        return """
            <head>
                <title>{title}</title>
            </head>
            """

    @catalog.component(namespace="layout")
    def Html(children: XNode, title: str) -> str:
        return """
            from base import Header as BaseHeader, Content;
            <html>
                <Header title={title}/>
                <body>
                    <BaseHeader title={title} />
                    <Content>{children}</Content>
                </body>
            </html>
            """

    @catalog.component(namespace="layout")
    def Layout(children: XNode, title: str, side_bar: XNode) -> str:
        return """
            from layout import Html;

            <Html title={title}>
                <aside>{side_bar}</aside>
                <div>{children}</div>
            </Html>
        """


@pytest.fixture(autouse=True)
def app_catalog(catalog: Catalog):

    @catalog.component(namespace="app")
    def Sidebar() -> str:
        return """<menu><li><a href="#">Parameters</a></li></menu>"""

    return catalog


@pytest.fixture(autouse=True)
def page_catalog(catalog: Catalog):

    @catalog.component()
    def Page1(children: XNode, title: str) -> str:
        return """
        from base import Header;

        <html><Header title={title} /></html>
        """

    @catalog.component()
    def Page2(children: XNode, title: str) -> str:
        return """
            from base import Header, Content;

            <html>
                <Header title={title} />
                <Content>{children}</Content>
            </html>
        """

    @catalog.component()
    def Page3(children: XNode, title: str) -> str:
        return """
            from layout import Html;

            <Html title={title}>{children}</Html>
        """

    @catalog.component()
    def Page4(children: XNode, title: str) -> str:
        return """
            from layout import Layout;
            from app import Sidebar;

            <Layout
                title={title}
                side_bar={<Sidebar/>}
                >
                {children}
            </Layout>
        """

    @catalog.component()
    def Page5(children: XNode, title: str, apps: list[App]) -> str:
        return """
            from layout import Layout;
            from app import Sidebar;

            <Layout
                title={title}
                side_bar={<Sidebar/>}
                >
                {
                    for (app in globals.apps) {
                        <p>{app.name}</p>
                    }
                }
            </Layout>
        """

    @catalog.component()
    def P(children: XNode) -> str:
        return "<p>{children}</p>"

    @catalog.component()
    def Page6(children: XNode, title: str, apps: list[App]) -> str:
        return """
        from layout import Layout;
        from app import Sidebar;

        <Layout
            title={title}
            side_bar={<Sidebar/>}
            >
            {
                for (app in globals.apps) {
                    <P>{app.name}</P>
                }
            }
        </Layout>
        """


@pytest.mark.parametrize(
    "doc,expected",
    [
        pytest.param(
            "<Page1 title='yolo' />",
            '<html><h1 class="xl">yolo</h1></html>',
            id="attrs",
        ),
        pytest.param(
            "from app import Page2; <Page2 title='yolo'>You only</Page2>",
            '<html><h1 class="xl">yolo</h1><div>You only</div></html>',
            id="children",
        ),
        pytest.param(
            "from app import Page3; <Page3 title='yolo'>You only</Page3>",
            "<html><head><title>yolo</title></head>"
            '<body><h1 class="xl">yolo</h1><div>You only</div></body></html>',
            id="nested",
        ),
        pytest.param(
            "from app import Page4; <Page4 title='yolo'>You only</Page4>",
            "<html><head><title>yolo</title></head>"
            '<body><h1 class="xl">yolo</h1><div><aside><menu>'
            '<li><a href="#">Parameters</a></li></menu></aside>'
            "<div>You only</div></div></body></html>",
            id="nested-expression",
        ),
    ],
)
def test_namespace(catalog: Catalog, doc: str, expected: str):
    page = catalog.render(doc)
    assert page == expected


@pytest.mark.parametrize(
    "doc,params,expected",
    [
        pytest.param(
            "from app import Page5; <Page5 title='yolo'/>",
            {"globals": {"apps": [App(name="foo"), App(name="bar")]}},
            '<html><head><title>yolo</title></head><body><h1 class="xl">yolo</h1>'
            '<div><aside><menu><li><a href="#">Parameters</a></li></menu></aside>'
            "<div><p>foo</p><p>bar</p></div></div></body></html>",
            id="override-local-name",
        ),
        pytest.param(
            "from app import Page6; <Page6 title='yolo'/>",
            {"globals": {"apps": [App(name="foo"), App(name="bar")]}},
            '<html><head><title>yolo</title></head><body><h1 class="xl">yolo</h1>'
            '<div><aside><menu><li><a href="#">Parameters</a></li></menu></aside>'
            "<div><p>foo</p><p>bar</p></div></div></body></html>",
            id="override-local-name-with-component",
        ),
    ],
)
def test_namespace_params(catalog: Catalog, doc: str, params: Any, expected: str):
    page = catalog.render(doc, **params)
    assert page == expected
