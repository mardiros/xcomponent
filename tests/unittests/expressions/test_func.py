import pytest
from xcomponent import Catalog


@pytest.fixture(autouse=True)
def functions(catalog: Catalog):

    catalog.function(max)

    @catalog.function
    def my_max(i: int, j: int):
        return max(i, j)

    @catalog.function("my_max2")
    def my_dummy_max(i: int, j: int):
        return max(i, j)

    @catalog.function
    def lower(s: str):
        return s.lower()

    @catalog.function
    def upper(s: str):
        return s.upper()

    @catalog.component
    def FuncCall(a: int, b: int) -> str:
        return """from builtins import max; <>{max(a, b)}</>"""

    @catalog.component
    def FuncCall2(a: int, b: int) -> str:
        return """<>{my_max(a, b)}</>"""

    @catalog.component
    def FuncCall3(a: int, b: int) -> str:
        return """<>{my_max2(a, b)}</>"""

    @catalog.component
    def FuncCall4(a: int, b: int) -> str:
        return """<>{my_max(i=a, j=b)}</>"""

    @catalog.component
    def HelloWorld(name: str) -> str:
        return """<>{lower("HELLO " + name)}</>"""

    @catalog.component
    def HelloWorld2(name: str) -> str:
        return """<>{lower("Hello ") + name}</>"""

    @catalog.component
    def HelloWorld3(name: str) -> str:
        return """<>{"Hello " + lower(name)}</>"""

    @catalog.component
    def HelloWorld4(name: str) -> str:
        return """<>{upper("Hello " + lower(name))}</>"""


@pytest.mark.parametrize(
    "template",
    [
        pytest.param("<FuncCall a={a} b={b}/>", id="native"),
        pytest.param("<FuncCall2 a={a} b={b}/>", id="funcname"),
        pytest.param("<FuncCall3 a={a} b={b}/>", id="renamed"),
        pytest.param("<FuncCall4 a={a} b={b}/>", id="kwargs"),
    ],
)
def test_call(catalog: Catalog, template: str):
    assert catalog.render(template, a=1, b=2) == "2"


@pytest.mark.parametrize(
    "template,expected",
    [
        pytest.param("<HelloWorld name={name}/>", "hello world", id="binary"),
        pytest.param("<HelloWorld2 name={name}/>", "hello WORLD", id="left"),
        pytest.param("<HelloWorld3 name={name}/>", "Hello world", id="right"),
        pytest.param("<HelloWorld4 name={name}/>", "HELLO WORLD", id="nested"),
    ],
)
def test_call_in_expression(catalog: Catalog, template: str, expected: str):
    assert catalog.render(template, name="WORLD") == expected
