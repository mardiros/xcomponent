import pytest
from xcomponent import Catalog


@pytest.fixture(autouse=True)
def components(catalog: Catalog):

    @catalog.component
    def Head():
        return """
        <head>
            <script src="/static/htmx.2.0.1.min.js"></script>
        </head>
        """

    @catalog.component
    def Body(data_id: str):
        return """
        <body>
            <script data-id={data_id}>
                document.getElementById(document.currentScript.dataset.id)
            </script>
        </body>
        """


@pytest.mark.parametrize(
    "template,expected",
    [
        pytest.param(
            "<Head />", '<head><script src="/static/htmx.2.0.1.min.js"></script></head>'
        ),
        pytest.param(
            "<Body data_id={42}/>", '<script data-id="42">'
        ),
    ],
)
def test_render_script(catalog: Catalog, template: str, expected: str):
    assert expected in catalog.render(template)
