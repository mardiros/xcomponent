from typing import Any

import pytest
from xcomponent import Catalog, Component


@pytest.fixture()
def MatchStmt(catalog: Catalog) -> Component:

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

    return MatchStmt


@pytest.mark.parametrize(
    "arg,expected",
    [
        pytest.param(
            "admin",
            "<p>Ha ha!</p>",
            id="str",
        ),
        pytest.param(
            42,
            "<p>Founded!</p>",
            id="int",
        ),
        pytest.param(
            True,
            "<p>Boolean are fine!</p>",
            id="bool",
        ),
        pytest.param(
            "expression inside",
            "<p>Ha ha!</p><p>Founded!</p>",
            id="expression",
        ),
        pytest.param(
            "diamond inside",
            "<p>Ha ha!</p><p>Ha ha!</p>",
            id="diamond",
        ),
        pytest.param(
            None,
            "<p>Forbiden</p>",
            id="wildcard",
        ),
    ],
)
def test_match(catalog: Catalog, MatchStmt: Component, arg: Any, expected: str):
    assert MatchStmt(arg) == expected
