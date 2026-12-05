import pytest
from xcomponent import Catalog

catalog = Catalog()


@catalog.component
def Item(name: str) -> str:
    return """<li>{name}</li>"""


@catalog.component
def ForStmt(lst: list[str]) -> str:
    return """<ul>{for x in lst { <Item name={x} /> }}</ul>"""


@catalog.component
def ForBlockStmt(lst: list[str]) -> str:
    return """<ul>{for x in lst: <Item name={x} />}</ul>"""


@catalog.component
def ForDiamondStmt(lst: list[str]) -> str:
    return """
    <ul>{
        for x in lst:
            <>
                <Item name={x} />
            </>
        }
    </ul>
    """


@catalog.function(name="enumerate")
def enumerate_(lst: list[str]):
    return list(enumerate(lst))


@catalog.component
def ForIndex(lst: list[str]) -> str:
    return """
    <>
    {
        for x in enumerate(lst) {
            if x[0] > 0 {
                <>,{x[1]}</>
            }
            else {
                <>{x[1]}</>
            }
        }
    }
    </>
    """


@pytest.mark.parametrize(
    "result,expected",
    [
        pytest.param(ForStmt(["a", "b"]), "<ul><li>a</li><li>b</li></ul>"),
        pytest.param(ForBlockStmt(["a", "b"]), "<ul><li>a</li><li>b</li></ul>"),
        pytest.param(ForDiamondStmt(["a", "b"]), "<ul><li>a</li><li>b</li></ul>"),
        pytest.param(ForIndex(["a", "b", "c"]), "a,b,c"),
    ],
)
def test_for(result: str, expected: str):
    assert result == expected
