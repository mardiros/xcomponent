import pytest
from fastapi import Request as FastApiRequest
from fastlife import (
    Configurator,
    GenericRequest,
    Request,
    Settings,
    XTemplate,
    x_component,
)
from fastlife.adapters.xcomponent.renderer import XTemplateRenderer
from xcomponent import Catalog


@x_component(namespace="lib")
def Gettext():
    return """
    from fastlife import i18n;
    <>{
        i18n.gettext('The lazy dog')
    }</>"""


@x_component(namespace="lib")
def Dgettext():
    return """
    from fastlife import i18n;
    <>{
        i18n.dgettext('mydomain', 'The lazy dog')
    }</>"""


@x_component(namespace="lib")
def Ngettext():
    return """
    from fastlife import i18n;
    <>{
        i18n.ngettext('The lazy dog', 'The lazy dogs', 1)
    }</>"""


@x_component(namespace="lib")
def Dngettext():
    return """
    from fastlife import i18n;
    <>{
        i18n.dngettext('mydomain', 'The lazy dog', 'The lazy dogs', 1)
    }</>"""


@x_component(namespace="lib")
def Pgettext():
    return """
    from fastlife import i18n;
    <>{
        i18n.pgettext('animal', 'The lazy dog')
    }</>"""


@x_component(namespace="lib")
def Dpgettext():
    return """
    from fastlife import i18n;
    <>{
        i18n.dpgettext('mydomain', 'animal', 'The lazy dog')
    }</>"""


@x_component(namespace="lib")
def Npgettext():
    return """
    from fastlife import i18n;
    <>{
        i18n.npgettext('animal', 'The lazy dog', 'The lazy dogs', 1)
    }</>"""


@x_component(namespace="lib")
def Dnpgettext():
    return """
        from fastlife import i18n;
        <>
            {
                i18n.dnpgettext(
                    'mydomain',
                    'animal',
                    'The lazy dog',
                    'The lazy dogs',
                    1)
            }
        </>
        """


@x_component(namespace="app")
def App():
    return """
    from lib import Gettext;
    <>
        <Gettext/>
    </>
    """


@x_component(namespace="app")
def AppAttribute():
    return """
    from fastlife import i18n;
    <>
        <div aria-label={i18n.pgettext("aria-label", "The lazy dog")}/>
    </>
    """


@pytest.fixture(scope="module")
def config() -> Configurator:
    config = Configurator(Settings())
    config.set_locale_negociator(lambda r: "fr")
    config.include("fastlife.adapters.xcomponent.renderer")
    config.include(".")
    config.add_translation_dirs("tests.functionals:i18n")
    return config


@pytest.fixture(scope="module")
def catalog(config: Configurator) -> Catalog:
    return config.build_catalog()


@pytest.fixture()
def dummy_request(config: Configurator) -> Request:
    scope = {
        "type": "http",
        "headers": [("user-agent", "Mozilla/5.0"), ("accept", "text/html")],
        "query_string": b"",
        "scheme": "http",
        "server": ("testserver", 80),
        "path": "/",
        # "app": app,
    }
    req = GenericRequest(
        config.registry,
        FastApiRequest(scope),
    )
    req.csrf_token.value = "CsRfT"
    return req


@pytest.fixture()
def renderer(catalog: Catalog, dummy_request: Request) -> XTemplateRenderer:
    return XTemplateRenderer(
        dummy_request,
        catalog,
    )


@pytest.mark.parametrize(
    "tpl",
    [
        pytest.param("<Gettext/>", id="gettext"),
        pytest.param("<Dgettext/>", id="dgettext"),
        pytest.param("<Ngettext/>", id="ngettext"),
        pytest.param("<Dngettext/>", id="dngettext"),
        pytest.param("<Pgettext/>", id="pgettext"),
        pytest.param("<Dpgettext/>", id="dpgettext"),
        pytest.param("<Npgettext/>", id="npgettext"),
        pytest.param("<Dnpgettext/>", id="dnpgettext"),
    ],
)
def test_localize(renderer: XTemplateRenderer, tpl: str):

    class Page(XTemplate):
        namespace = "lib"
        template = tpl

    assert renderer.render_template(Page()) == "Le chien fénéant"


@pytest.mark.parametrize(
    "tpl",
    [
        pytest.param("<App/>", id="gettext"),
    ],
)
def test_localize_for_ns(renderer: XTemplateRenderer, tpl: str):

    class Page(XTemplate):
        namespace = "app"
        template = tpl

    assert renderer.render_template(Page()) == "Le chien fénéant"


@pytest.mark.parametrize(
    "tpl",
    [
        pytest.param("<AppAttribute/>", id="pgettext"),
    ],
)
def test_localize_attrs(renderer: XTemplateRenderer, tpl: str):

    class Page(XTemplate):
        namespace = "app"
        template = tpl

    assert renderer.render_template(Page()) == '<div aria-label="Le chien fénéant"/>'
