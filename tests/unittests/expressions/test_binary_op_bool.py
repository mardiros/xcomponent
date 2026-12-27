from typing import Any

import pytest
from xcomponent import Catalog, Component


@pytest.fixture()
def AndOp(catalog: Catalog) -> Component:
    @catalog.component(namespace="tests.unittests.conftest")
    def AndOp(a: int | bool | str, b: int | bool | str) -> str:
        return """<>{a and b}</>"""

    return AndOp


@pytest.fixture()
def OrOp(catalog: Catalog) -> Component:
    @catalog.component(namespace="tests.unittests.conftest")
    def OrOp(a: int | bool | str, b: int | bool | str) -> str:
        return """<>{a or b}</>"""

    return OrOp


@pytest.fixture()
def ParenthesisOp(catalog: Catalog) -> Component:
    @catalog.component(namespace="tests.unittests.conftest")
    def ParenthesisOp(a: int | bool | str, b: bool, c: int | bool | str) -> str:
        return """<>{a or (b and c)}</>"""

    return ParenthesisOp


@pytest.fixture()
def NestedParenthesisOp(catalog: Catalog) -> Component:
    @catalog.component(namespace="tests.unittests.conftest")
    def NestedParenthesisOp(a: bool, b: bool, c: bool, d: bool) -> str:
        return """<>{a or (b and (c or d))}</>"""

    return NestedParenthesisOp


@pytest.mark.parametrize(
    "args,expected",
    [
        pytest.param((8, 2), "2", id="and int"),
        pytest.param((2, 8), "8", id="and int"),
        pytest.param((3, 0), "0", id="and int"),
        pytest.param((3, False), "false", id="and int bool"),
        pytest.param((3, ""), "", id="and int str"),
        pytest.param((0, 8), "0", id="and int"),
        pytest.param((3, -3), "-3", id="and int"),
        pytest.param((True, False), "false", id="bool"),
        pytest.param((False, True), "false", id="bool"),
        pytest.param((False, False), "false", id="bool"),
    ],
)
def test_and(AndOp: Component, args: list[Any], expected: str):
    assert AndOp(*args) == expected


@pytest.mark.parametrize(
    "args,expected",
    [
        pytest.param((8, 2), "8", id="and int"),
        pytest.param((2, 8), "2", id="and int"),
        pytest.param((3, 0), "3", id="and int"),
        pytest.param((3, False), "3", id="and int bool"),
        pytest.param((3, ""), "3", id="and int str"),
        pytest.param((0, 8), "8", id="and int"),
        pytest.param((3, -3), "3", id="and int"),
        pytest.param((True, False), "true", id="bool"),
        pytest.param((False, True), "true", id="bool"),
        pytest.param((False, False), "false", id="bool"),
    ],
)
def test_or(OrOp: Component, args: list[Any], expected: str):
    assert OrOp(*args) == expected


@pytest.mark.parametrize(
    "args,expected",
    [
        pytest.param(("Yes", False, "No"), "Yes", id="Yes"),
        pytest.param(("", True, "Bis"), "Bis", id="Bis"),
        pytest.param((False, False, False), "false", id="false"),
    ],
)
def test_composed_or(ParenthesisOp: Component, args: list[Any], expected: str):
    assert ParenthesisOp(*args) == expected


@pytest.mark.parametrize(
    "args,expected",
    [
        pytest.param((False, True, False, True), "true", id="nested-true"),
        pytest.param((False, True, False, False), "false", id="nested-false"),
    ],
)
def test_composed_or_nested(
    NestedParenthesisOp: Component, args: list[Any], expected: str
):
    assert NestedParenthesisOp(*args) == expected
