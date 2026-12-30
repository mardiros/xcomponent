from typing import Any

import pytest
from xcomponent import Catalog


@pytest.fixture(autouse=True)
def components(catalog: Catalog):

    @catalog.component
    def IfStmt(a: bool, b: str) -> str:
        return """<p>{if (a) { b }}</p>"""

    @catalog.component
    def IfElseStmt(a: bool, b: str, c: str) -> str:
        return """<p>{ if (a) { b } else { c } }</p>"""

    @catalog.component
    def IfNotStmt(a: bool, b: str) -> str:
        return """<p>{ if (not a) { b } }</p>"""

    @catalog.component
    def IfNotElseStmt(a: bool, b: str, c: str) -> str:
        return """<p>{ if (not a) { b } else { c } }</p>"""

    @catalog.component
    def IfListStmt(a: list[str], b: str) -> str:
        return """<p>{if (a) { for (x in a) { a } } else { b } }</p>"""

    @catalog.component
    def IfInListStmt(a: str, lst: list[str]) -> str:
        return """<>{if (a in lst) <>OK</> else <>KO</>}</>"""

    @catalog.component
    def Haha():
        return "<p>Ha ha!</p>"

    @catalog.component
    def IfSelfClosedComponent(a: bool) -> str:
        return """<>{if (a) <> <Haha /> </>}</>"""

    @catalog.component
    def IfComponent(a: Any) -> str:
        return """<>{if (a) { <p>Ha ha!</p> } }</>"""

    @catalog.component
    def IfMarkup(a: Any) -> str:
        return """<>{if (a) <><p>Ha ha!</p></>}</>"""

    @catalog.component
    def IfElseMarkup(a: Any) -> str:
        return """<>{if (a) <><p>ok</p></> else <><Haha/></>}</>"""

    @catalog.component
    def Hint(text: str | None = None) -> str:
        return """
        <>
        {
            if (text) <>
                <span>
                    {text}
                </span>
            </>
        }
        </>
        """


@pytest.mark.parametrize(
    "template,kwargs,expected",
    [
        pytest.param("<IfStmt a={a} b={b}/>", {"a": True, "b": "Yes"}, "<p>Yes</p>"),
        pytest.param("<IfStmt a={a} b={b}/>", {"a": False, "b": "Yes"}, "<p></p>"),
        pytest.param(
            "<IfElseStmt a={a} b={b} c={c} />",
            {"a": True, "b": "Yes", "c": "No"},
            "<p>Yes</p>",
        ),
        pytest.param(
            "<IfElseStmt a={a} b={b} c={c} />",
            {"a": False, "b": "Yes", "c": "No"},
            "<p>No</p>",
        ),
        pytest.param(
            "<IfNotStmt a={a} b={b} />", {"a": False, "b": "Yes"}, "<p>Yes</p>"
        ),
        pytest.param("<IfNotStmt a={a} b={b} />", {"a": True, "b": "Yes"}, "<p></p>"),
        pytest.param(
            "<IfNotElseStmt a={a} b={b} c={c} />",
            {"a": True, "b": "No", "c": "Yes"},
            "<p>Yes</p>",
        ),
        pytest.param(
            "<IfNotElseStmt a={a} b={b} c={c} />",
            {"a": False, "b": "No", "c": "Yes"},
            "<p>No</p>",
        ),
        pytest.param(
            "<IfNotElseStmt a={a} b={b} c={c} />",
            {"a": 0, "b": "No", "c": "Yes"},
            "<p>No</p>",
        ),
        pytest.param(
            "<IfNotElseStmt a={a} b={b} c={c} />",
            {"a": 1, "b": "No", "c": "Yes"},
            "<p>Yes</p>",
        ),
        pytest.param(
            "<IfNotElseStmt a={a} b={b} c={c} />",
            {"a": 42, "b": "No", "c": "Yes"},
            "<p>Yes</p>",
        ),
        pytest.param(
            "<IfNotElseStmt a={a} b={b} c={c} />",
            {"a": "", "b": "No", "c": "Yes"},
            "<p>No</p>",
        ),
        pytest.param(
            "<IfNotElseStmt a={a} b={b} c={c} />",
            {"a": "0", "b": "No", "c": "Yes"},
            "<p>Yes</p>",
        ),
        pytest.param(
            "<IfNotElseStmt a={a} b={b} c={c} />",
            {"a": "that's it", "b": "No", "c": "Yes"},
            "<p>Yes</p>",
        ),
        pytest.param(
            "<IfListStmt a={a} b={b} />",
            {"a": ["a"], "b": "b"},
            "<p>a</p>",
        ),
        pytest.param(
            "<IfListStmt a={a} b={b} />",
            {"a": [], "b": "b"},
            "<p>b</p>",
        ),
        pytest.param(
            "<IfSelfClosedComponent a={a}/>",
            {"a": True},
            "<p>Ha ha!</p>",
            id="if-self-closed-true",
        ),
        pytest.param(
            "<IfSelfClosedComponent a={a}/>",
            {"a": False},
            "",
            id="if-self-closed-false",
        ),
        pytest.param(
            "<IfComponent a={a} />",
            {"a": True},
            "<p>Ha ha!</p>",
            id="if-block-component-true",
        ),
        pytest.param(
            "<IfComponent a={a} />",
            {"a": False},
            "",
            id="if-block-component-false",
        ),
        pytest.param(
            "<IfComponent a={a} />",
            {"a": object()},
            "<p>Ha ha!</p>",
            id="if-block-component-truthy",
        ),
        pytest.param(
            "<IfComponent a={a} />",
            {"a": None},
            "",
            id="if-block-component-none",
        ),
        pytest.param(
            "<IfInListStmt a={a} lst={lst} />",
            {"a": "b", "lst": ["a", "b", "c"]},
            "OK",
            id="if-in-list-true",
        ),
        pytest.param(
            "<IfInListStmt a={a} lst={lst} />",
            {"a": "d", "lst": ["a", "b", "c"]},
            "KO",
            id="if-in-list-false",
        ),
        pytest.param(
            "<Hint text={text} />",
            {"text": ""},
            "",
        ),
        pytest.param(
            "<Hint text={text} />",
            {"text": "I exist"},
            "<span>I exist</span>",
        ),
        pytest.param(
            "<IfMarkup a={a} />",
            {"a": True},
            "<p>Ha ha!</p>",
            id="if-markup-true",
        ),
        pytest.param(
            "<IfMarkup a={a} />",
            {"a": False},
            "",
            id="if-markup-false",
        ),
        pytest.param(
            "<IfElseMarkup a={a} />",
            {"a": True},
            "<p>ok</p>",
            id="if-else-markup-true",
        ),
        pytest.param(
            "<IfElseMarkup a={a} />",
            {"a": False},
            "<p>Ha ha!</p>",
            id="if-else-markup-false",
        ),
    ],
)
def test_if(catalog: Catalog, template: str, kwargs: dict[str, str], expected: str):
    assert catalog.render(template, params=kwargs) == expected
