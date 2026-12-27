from typing import Any
from uuid import UUID

import pytest
from xcomponent import Catalog, Component


@pytest.fixture
def Eq(catalog: Catalog) -> Component:
    @catalog.component(namespace="tests.unittests.conftest")
    def Eq(a: int | bool | str, b: int | bool | str | UUID) -> str:
        return """<>{a == b}</>"""

    return Eq


@pytest.fixture
def Neq(catalog: Catalog) -> Component:
    @catalog.component(namespace="tests.unittests.conftest")
    def Neq(a: int | bool | str, b: int | bool | str) -> str:
        return """<>{a != b}</>"""

    return Neq


@pytest.fixture
def Gt(catalog: Catalog) -> Component:
    @catalog.component(namespace="tests.unittests.conftest")
    def Gt(a: int | bool | str, b: int | bool | str) -> str:
        return """<>{a > b}</>"""

    return Gt


@pytest.fixture
def Lt(catalog: Catalog) -> Component:
    @catalog.component(namespace="tests.unittests.conftest")
    def Lt(a: int | bool | str, b: int | bool | str) -> str:
        return """<>{a < b}</>"""

    return Lt


@pytest.fixture
def Gte(catalog: Catalog) -> Component:
    @catalog.component(namespace="tests.unittests.conftest")
    def Gte(a: int | bool | str, b: int | bool | str) -> str:
        return """<>{a >= b}</>"""

    return Gte


@pytest.fixture
def Lte(catalog: Catalog) -> Component:
    @catalog.component(namespace="tests.unittests.conftest")
    def Lte(a: int | bool | str, b: int | bool | str) -> str:
        return """<>{a <= b}</>"""

    return Lte


@pytest.mark.parametrize(
    "args,expected",
    [
        pytest.param((4, 2), "false", id="int-false"),
        pytest.param((5, 5), "true", id="int-true"),
        pytest.param((4, None), "false", id="int-None"),
        pytest.param((True, 2), "false", id="bool and int-false"),
        pytest.param((True, 1), "true", id="bool and int-true"),
        pytest.param((False, 0), "true", id="bool and int-true"),
        pytest.param((False, None), "false", id="bool-None"),
        pytest.param((True, False), "false", id="true-false"),
        pytest.param((False, False), "true", id="false-false"),
        pytest.param((True, True), "true", id="add true-true"),
        pytest.param(("1", "2"), "false", id="str-false"),
        pytest.param(("1", "1"), "true", id="str-true"),
        pytest.param((UUID(int=1), UUID(int=1)), "true", id="uuid-true"),
        pytest.param((UUID(int=1), UUID(int=2)), "false", id="uuid-false"),
        pytest.param(("", None), "false", id="str-None"),
        pytest.param((None, None), "true", id="None-None"),
    ],
)
def test_eq(Eq: Component, args: list[Any], expected: str):
    assert Eq(*args) == expected


@pytest.mark.parametrize(
    "args,expected",
    [
        pytest.param((4, 2), "true", id="int-true"),
        pytest.param((5, 5), "false", id="int-false"),
        pytest.param((5, None), "true", id="int-None"),
        pytest.param((True, 2), "true", id="bool and int-true"),
        pytest.param((True, 1), "false", id="bool and int-false"),
        pytest.param((True, None), "true", id="bool-None"),
        pytest.param((False, 0), "false", id="bool and int-false"),
        pytest.param((True, False), "true", id="true-false is true"),
        pytest.param((False, False), "false", id="false-false is false"),
        pytest.param((True, True), "false", id="add true-true is true"),
        pytest.param(("1", "2"), "true", id="str-true"),
        pytest.param(("1", "1"), "false", id="str-false"),
        pytest.param(("1", None), "true", id="str-None"),
        pytest.param((None, None), "false", id="None-None"),
    ],
)
def test_neq(Neq: Component, args: list[Any], expected: str):
    assert Neq(*args) == expected


@pytest.mark.parametrize(
    "args,expected",
    [
        pytest.param((4, 2), "true", id="int-true"),
        pytest.param((5, 5), "false", id="int-false"),
        pytest.param((5, True), "true", id="int-bool-true"),
        pytest.param((-5, True), "false", id="int-bool-false"),
        pytest.param((True, 0), "true", id="bool and int-true"),
        pytest.param((True, 1), "false", id="bool and int-false"),
        pytest.param((False, 2), "false", id="bool and int-false"),
        pytest.param((True, False), "true", id="false-true"),
        pytest.param((False, False), "false", id="false-false"),
        pytest.param((True, True), "false", id="add true-true"),
    ],
)
def test_gt(Gt: Component, args: list[Any], expected: str):
    assert Gt(*args) == expected


@pytest.mark.parametrize(
    "args,expected",
    [
        pytest.param((2, 4), "true", id="int-true"),
        pytest.param((5, 5), "false", id="int-false"),
        pytest.param((-5, True), "true", id="int-bool-true"),
        pytest.param((5, True), "false", id="int-bool-false"),
        pytest.param((False, 1), "true", id="bool and int-true"),
        pytest.param((True, 1), "false", id="bool and int-false"),
        pytest.param((False, 2), "true", id="bool and int-true"),
        pytest.param((True, False), "false", id="false-true"),
        pytest.param((False, False), "false", id="false-false"),
        pytest.param((True, True), "false", id="add true-true"),
    ],
)
def test_lt(Lt: Component, args: list[Any], expected: str):
    assert Lt(*args) == expected


@pytest.mark.parametrize(
    "args,expected",
    [
        pytest.param((4, 2), "true", id="int-true"),
        pytest.param((5, 5), "true", id="int-eq-true"),
        pytest.param((5, 6), "false", id="int-false"),
        pytest.param((5, True), "true", id="int-bool-true"),
        pytest.param((-5, True), "false", id="int-bool-false"),
        pytest.param((True, 0), "true", id="bool and int-true"),
        pytest.param((True, 1), "true", id="bool and int-false"),
        pytest.param((False, 2), "false", id="bool and int-false"),
        pytest.param((True, False), "true", id="false-true"),
        pytest.param((False, False), "true", id="false-false"),
        pytest.param((True, True), "true", id="add true-true"),
        pytest.param((False, True), "false", id="false-true"),
    ],
)
def test_gte(Gte: Component, args: list[Any], expected: str):
    assert Gte(*args) == expected


@pytest.mark.parametrize(
    "args,expected",
    [
        pytest.param((2, 4), "true", id="int-true"),
        pytest.param((5, 5), "true", id="int-false"),
        pytest.param((-5, True), "true", id="int-bool-true"),
        pytest.param((5, True), "false", id="int-bool-false"),
        pytest.param((False, 1), "true", id="bool and int-true"),
        pytest.param((True, 1), "true", id="bool and int-false"),
        pytest.param((False, 2), "true", id="bool and int-true"),
        pytest.param((True, False), "false", id="true-false"),
        pytest.param((False, False), "true", id="false-false"),
        pytest.param((True, True), "true", id="add true-true"),
        pytest.param((False, True), "true", id="false-true"),
    ],
)
def test_lte(Lte: Component, args: list[Any], expected: str):
    assert Lte(*args) == expected
