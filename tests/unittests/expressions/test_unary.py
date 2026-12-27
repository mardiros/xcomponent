import pytest
from xcomponent import Catalog, Component


@pytest.fixture()
def Neq(catalog: Catalog) -> Component:
    @catalog.component(namespace="tests.unittests.conftest")
    def Neq(a: int | bool | str, b: int | bool | str) -> str:
        return """<>{not a == b}</>"""

    return Neq


@pytest.fixture()
def Eq(catalog: Catalog) -> Component:
    @catalog.component(namespace="tests.unittests.conftest")
    def Eq(a: int | bool | str, b: int | bool | str) -> str:
        return """<>{not a != b}</>"""

    return Eq


@pytest.mark.parametrize(
    "args,expected",
    [
        pytest.param((4, 2), "false", id="int-false"),
        pytest.param((5, 5), "true", id="int-true"),
        pytest.param((True, 2), "false", id="bool and int-false"),
        pytest.param((True, 1), "true", id="bool and int-true"),
        pytest.param((False, 0), "true", id="bool and int-true"),
        pytest.param((True, False), "false", id="true-false"),
        pytest.param((False, False), "true", id="false-false"),
        pytest.param((True, True), "true", id="add true-true"),
        pytest.param(("1", "2"), "false", id="str-false"),
        pytest.param(("1", "1"), "true", id="str-true"),
    ],
)
def test_eq(Eq: Component, args: list[str], expected: str):
    assert Eq(*args) == expected


@pytest.mark.parametrize(
    "args,expected",
    [
        pytest.param((4, 2), "true", id="int-true"),
        pytest.param((5, 5), "false", id="int-false"),
        pytest.param((True, 2), "true", id="bool and int-true"),
        pytest.param((True, 1), "false", id="bool and int-false"),
        pytest.param((False, 0), "false", id="bool and int-false"),
        pytest.param((True, False), "true", id="true-false is true"),
        pytest.param((False, False), "false", id="false-false is false"),
        pytest.param((True, True), "false", id="add true-true is true"),
        pytest.param(("1", "2"), "true", id="str-true"),
        pytest.param(("1", "1"), "false", id="str-false"),
    ],
)
def test_neq(Neq: Component, args: list[str], expected: str):
    assert Neq(*args) == expected
