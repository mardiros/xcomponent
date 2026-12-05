import pytest
from xcomponent import Catalog

catalog = Catalog()


@catalog.component
def Haha():
    return "<p>Ha ha!</p>"


@catalog.component
def EasterEgg():
    return "<p>Founded!</p>"


@catalog.component
def TrustMe():
    return "<p>Boolean are fine!</p>"


@catalog.component
def Forbidden():
    return "<p>Forbiden</p>"


@catalog.component
def MatchStmt(role: str | int) -> str:
    return """
        <>
        {
            match role {
                "admin": <Haha/>
                42: <EasterEgg/>
                true: <TrustMe/>
                "expression inside": {
                    <>
                        <Haha/>
                        <EasterEgg/>
                    </>
                }
                "diamond inside": <>
                        <Haha/>
                        <Haha/>
                    </>
                _: <Forbidden/>
            }
        }
        </>
    """


@pytest.mark.parametrize(
    "result,expected",
    [
        pytest.param(MatchStmt("admin"), "<p>Ha ha!</p>", id="str"),
        pytest.param(MatchStmt(42), "<p>Founded!</p>", id="int"),
        pytest.param(MatchStmt(True), "<p>Boolean are fine!</p>", id="bool"),
        pytest.param(
            MatchStmt("expression inside"),
            "<p>Ha ha!</p><p>Founded!</p>",
            id="expression",
        ),
        pytest.param(
            MatchStmt("diamond inside"), "<p>Ha ha!</p><p>Ha ha!</p>", id="diamond"
        ),
        pytest.param(MatchStmt(None), "<p>Forbiden</p>", id="wildcard"),
    ],
)
def test_match(result: str, expected: str):
    assert result == expected
