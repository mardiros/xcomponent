from dataclasses import dataclass
from typing import Any, Literal

import pytest
from xcomponent import Catalog, XNode
from xcomponent.service.catalog import Component


@dataclass
class Person:
    name: str


@pytest.fixture(autouse=True)
def AddOp(catalog: Catalog):
    @catalog.component(namespace="tests.unittests.conftest")
    def AddOp(a: int | bool | str, b: int | bool | str) -> str:
        return """<>{a + b}</>"""

    return AddOp


@pytest.fixture(autouse=True)
def HelloWorld(catalog: Catalog) -> Component:
    @catalog.component(namespace="tests.unittests.conftest")
    def HelloWorld(person: Person | None) -> str:
        return """
        <>Hello { if (person and person.name) <>{person.name}</> else <>World</> }!</>
    """

    return HelloWorld


@pytest.fixture(autouse=True)
def LazyOr(catalog: Catalog) -> Component:
    @catalog.component(namespace="tests.unittests.conftest")
    def LazyOr(person: Person | None, person2: Person | None) -> str:
        return """
        <>Hello { person and person.name or person2.name }!</>
    """

    return LazyOr


@pytest.fixture(autouse=True)
def Button(catalog: Catalog) -> Component:
    @catalog.component(namespace="tests.unittests.conftest")
    def Button(
        children: XNode,
        type: Literal["submit", "button", "reset"] = "submit",
        id: str | None = None,
        name: str = "action",
        value: str = "submit",
        hx_target: str | None = None,
    ) -> str:
        return """
        <button
            type={type}
            name={name}
            value={value}
            id={id}
            hx-target={hx_target}
            >
            {children}
        </button>
        """

    return Button


@pytest.fixture(autouse=True)
def ExprAttr(catalog: Catalog) -> Component:
    @catalog.component(namespace="tests.unittests.conftest")
    def ExprAttr(id: str) -> str:
        return """<Button id={id} name={id + "-btn"} hx-target={'#' + id}>X</Button>"""

    return ExprAttr


@pytest.fixture(autouse=True)
def SubOp(catalog: Catalog) -> Component:
    @catalog.component(namespace="tests.unittests.conftest")
    def SubOp(a: int | bool | str, b: int | bool) -> str:
        return """<>{a - b}</>"""

    return SubOp


@pytest.fixture(autouse=True)
def MulOp(catalog: Catalog) -> Component:
    @catalog.component(namespace="tests.unittests.conftest")
    def MulOp(a: int | bool | str, b: int | bool) -> str:
        return """<>{a * b}</>"""

    return MulOp


@pytest.fixture(autouse=True)
def DivOp(catalog: Catalog) -> Component:
    @catalog.component(namespace="tests.unittests.conftest")
    def DivOp(a: int | bool | str, b: int | bool | str) -> str:
        return """<>{a / b}</>"""

    return DivOp


@pytest.fixture(autouse=True)
def AddMany(catalog: Catalog) -> Component:
    @catalog.component(namespace="tests.unittests.conftest")
    def AddMany(a: int | bool | str, b: int | bool | str, c: int | bool | str) -> str:
        return """<>{a + b + c}</>"""

    return AddMany


@pytest.fixture(autouse=True)
def ComponsedOp(catalog: Catalog) -> Component:
    @catalog.component(namespace="tests.unittests.conftest")
    def ComponsedOp(a: int, b: int, c: int) -> str:
        return """<>{(a + b) * c}</>"""

    return ComponsedOp


@pytest.fixture(autouse=True)
def ComponsedOp2(catalog: Catalog) -> Component:
    @catalog.component(namespace="tests.unittests.conftest")
    def ComponsedOp2(a: int, b: int, c: int) -> str:
        return """<>{c * (a + b) }</>"""

    return ComponsedOp2


@pytest.fixture(autouse=True)
def PriorityOp(catalog: Catalog) -> Component:
    @catalog.component(namespace="tests.unittests.conftest")
    def PriorityOp(a: int, b: int, c: int) -> str:
        return """<>{a + b*c}</>"""

    return PriorityOp


@pytest.fixture(autouse=True)
def PriorityOp2(catalog: Catalog) -> Component:
    @catalog.component(namespace="tests.unittests.conftest")
    def PriorityOp2(a: int, b: int, c: int) -> str:
        return """<>{a*b + c}</>"""

    return PriorityOp2


@pytest.mark.parametrize(
    "args,expected",
    [
        pytest.param((4, 2), "6", id="add int"),
        pytest.param((13, 5), "18", id="add int-2"),
        pytest.param((True, 2), "3", id="add bool and int"),
        pytest.param((True, False), "1", id="add true-false"),
        pytest.param((False, False), "0", id="add false-false"),
        pytest.param((True, True), "2", id="add true-true"),
        pytest.param(("1", "2"), "12", id="concat str"),
    ],
)
def test_add(AddOp: Component, args: list[Any], expected: str):
    assert AddOp(*args) == expected


def test_add_attr(ExprAttr: Component):
    resp = ExprAttr("close")
    assert 'hx-target="#close"' in resp
    assert 'name="close-btn"' in resp


@pytest.mark.parametrize(
    "args,expected",
    [
        pytest.param((8, 2), "6", id="sub int"),
        pytest.param((23, 5), "18", id="sub int-2"),
        pytest.param((True, 2), "-1", id="sub bool and int"),
        pytest.param((True, False), "1", id="sub true-false"),
        pytest.param((False, False), "0", id="sub false-false"),
        pytest.param((True, True), "0", id="sub true-true"),
    ],
)
def test_sub(SubOp: Component, args: list[int], expected: str):
    assert SubOp(*args) == expected


@pytest.mark.parametrize(
    "args,expected",
    [
        pytest.param((8, 2), "16", id="mul int"),
        pytest.param((4, 5), "20", id="mul int"),
        pytest.param((True, 2), "2", id="mul bool and int"),
        pytest.param((True, False), "0", id="mul true-false"),
        pytest.param((False, False), "0", id="mul false-false"),
        pytest.param((True, True), "1", id="mul true-true"),
        pytest.param(("*", 5), "*****", id="mul int-str"),
        pytest.param(("+-", 3), "+-+-+-", id="mul int-str"),
        pytest.param(("+", -13), "", id="mul int-str"),
    ],
)
def test_mul(MulOp: Component, args: list[Any], expected: str):
    assert MulOp(*args) == expected


@pytest.mark.parametrize(
    "args,expected",
    [
        pytest.param((8, 2), "4", id="mul int"),
        pytest.param((2, 3), "0", id="mul int-2/3"),
        pytest.param((True, 3), "0", id="mul bool and int"),
        pytest.param((2, True), "2", id="mul true-true"),
    ],
)
def test_div(DivOp: Component, args: list[int], expected: str):
    assert DivOp(*args) == expected


@pytest.mark.parametrize(
    "args,expected",
    [
        pytest.param(
            (4, "2"),
            'Cannot add Int(4) + Str("2"), type mismatch',
            id="add int-str",
        ),
    ],
)
def test_type_error_add(AddOp: Component, args: Any, expected: str):
    with pytest.raises(TypeError) as exc:
        AddOp(*args)

    assert str(exc.value) == expected


@pytest.mark.parametrize(
    "args,expected",
    [
        pytest.param(
            ("1", "2"),
            'Cannot substract Str("1") - Str("2"), type mismatch',
            id="sub str",
        ),
    ],
)
def test_type_error_sub(SubOp: Component, args: Any, expected: str):
    with pytest.raises(TypeError) as exc:
        SubOp(*args)

    assert str(exc.value) == expected


@pytest.mark.parametrize(
    "args,expected",
    [
        pytest.param((4, 0), "Division by zero", id="int"),
        pytest.param((1, False), "Division by zero", id="bool"),
    ],
)
def test_div_by_0(DivOp: Component, args: Any, expected: str):
    with pytest.raises(ZeroDivisionError) as exc:
        DivOp(*args)

    assert str(exc.value) == expected


@pytest.mark.parametrize(
    "args,expected",
    [
        pytest.param((1, 2, 3), "6", id="add int"),
    ],
)
def test_multiple_op(AddMany: Component, args: list[Any], expected: str):
    assert AddMany(*args) == expected


@pytest.mark.parametrize(
    "args,expected",
    [
        pytest.param((1, 2, 3), "9", id="composed operation (a + b) * c"),
        pytest.param((2, 2, 3), "12", id="composed operation (a + b) * c"),
    ],
)
def test_precendence_op(ComponsedOp: Component, args: list[Any], expected: str):
    assert ComponsedOp(*args) == expected


@pytest.mark.parametrize(
    "args,expected",
    [
        pytest.param((1, 2, 3), "9", id="composed operation c * (a + b) "),
        pytest.param((2, 2, 3), "12", id="composed operation c * (a + b) "),
    ],
)
def test_precendence_op_2(ComponsedOp2: Component, args: list[Any], expected: str):
    assert ComponsedOp2(*args) == expected


@pytest.mark.parametrize(
    "args,expected",
    [
        # a + b*c
        pytest.param((3, 2, 4), "11", id="composed operation"),
    ],
)
def test_priority_op(PriorityOp: Component, args: list[str], expected: str):
    assert PriorityOp(*args) == expected


@pytest.mark.parametrize(
    "args,expected",
    [
        # a*b + c
        pytest.param((3, 2, 4), "10", id="composed operation, multiply left"),
    ],
)
def test_priority_op2(PriorityOp2: Component, args: list[str], expected: str):
    assert PriorityOp2(*args) == expected


def test_lazy_evaluation_none(HelloWorld: Component):
    assert HelloWorld(None) == "Hello World!"


def test_lazy_evaluation_empty_string(HelloWorld: Component):
    assert HelloWorld(Person(name="")) == "Hello World!"


@pytest.mark.parametrize(
    "args,expected",
    [
        pytest.param((None,), "Hello World!"),
        pytest.param((Person(name=""),), "Hello World!"),
    ],
)
def test_lazy_evaluation(HelloWorld: Component, args: list[str], expected: str):
    assert HelloWorld(*args) == expected


@pytest.mark.parametrize(
    "args,expected",
    [
        pytest.param((Person(name="Alice"), None), "Hello Alice!"),
        pytest.param((None, Person(name="Bob")), "Hello Bob!"),
    ],
)
def test_lazy_evaluation_or(LazyOr: Component, args: list[str], expected: str):
    assert LazyOr(*args) == expected
