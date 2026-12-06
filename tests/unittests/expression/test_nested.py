import pytest
from xcomponent import Catalog, Component


@pytest.fixture(autouse=True)
def AddOp(catalog: Catalog) -> Component:
    @catalog.component
    def AddOp(a: int | bool | str, b: int | bool | str) -> str:
        return """<>{a + b}</>"""

    return AddOp


@pytest.fixture(autouse=True)
def NestedOperation(catalog: Catalog) -> Component:
    @catalog.component
    def NestedOperation(aa: str, bb: str) -> str:
        return """<AddOp a={aa} b={bb} />"""

    return NestedOperation


@pytest.fixture(autouse=True)
def NestedExpression(catalog: Catalog) -> Component:
    @catalog.component
    def NestedExpression(aa: str, bb: str) -> str:
        return """<>{<AddOp a={aa} b={bb} />}</>"""

    return NestedExpression


@pytest.fixture(autouse=True)
def NestedFunction(catalog: Catalog) -> Component:
    @catalog.function(name="max")
    def max_(a: int, b: int) -> int:
        return max(a, b)

    @catalog.component
    def NestedFunction(aa: int, bb: int) -> str:
        return """<>{<AddOp a={max(aa, 3)} b={bb} />}</>"""

    return NestedFunction


@pytest.fixture(autouse=True)
def NestedIf(catalog: Catalog) -> Component:
    @catalog.component
    def NestedIf(aa: int, bb: int) -> str:
        return """<>{<AddOp a={if aa > 3 { 6 } else { 0 }} b={bb} />}</>"""

    return NestedIf


@pytest.mark.parametrize(
    "template,expected",
    [
        pytest.param('<NestedOperation aa="1" bb="2" />', "12", id="operation"),
        pytest.param('<NestedExpression aa="1" bb="2" />', "12", id="expression"),
        pytest.param("<NestedFunction aa={6} bb={6} />", "12", id="expression"),
        pytest.param("<NestedIf aa={5}  bb={6} />", "12", id="expression"),
    ],
)
def test_nested(catalog: Catalog, template: str, expected: str):
    assert catalog.render(template) == expected
