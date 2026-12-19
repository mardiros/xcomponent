from typing import Any

import pytest
from xcomponent import Catalog, Component


@pytest.fixture(autouse=True)
def Item(catalog: Catalog) -> Component:
    @catalog.component
    def Item(name: str) -> str:
        return """<li>{name}</li>"""

    return Item


@pytest.fixture(autouse=True)
def ForStmt(catalog: Catalog) -> Component:
    @catalog.component
    def ForStmt(lst: list[str]) -> str:
        return """<ul>{for (x in lst) { <Item name={x} /> }}</ul>"""

    return ForStmt


@pytest.fixture(autouse=True)
def ForBlockStmt(catalog: Catalog) -> Component:
    @catalog.component
    def ForBlockStmt(lst: list[str]) -> str:
        return """<ul>{for (x in lst) <><Item name={x} /></>}</ul>"""

    return ForBlockStmt


@pytest.fixture(autouse=True)
def ForDiamondStmt(catalog: Catalog) -> Component:
    @catalog.component
    def ForDiamondStmt(lst: list[str]) -> str:
        return """
        <ul>
            {
                for (x in lst) <>
                    <Item name={x} />
                </>
            }
        </ul>
        """

    return ForDiamondStmt


@pytest.fixture(autouse=True)
def ForIndex(catalog: Catalog) -> Component:

    @catalog.function(name="enumerate")
    def enumerate_(lst: list[str]):
        return enumerate(lst)

    @catalog.component
    def ForIndex(lst: list[str]) -> str:
        return """
        <>
        {
            for ([i, x] in enumerate(lst)) {
                if (i > 0) <>,</>;
                <>{x}</>
            }
        }
        </>
        """

    return ForIndex


@pytest.fixture(autouse=True)
def ForNestedDestructuring(catalog: Catalog) -> Component:

    @catalog.function(name="enumerate")
    def enumerate_(lst: list[str]):
        return enumerate(lst)

    @catalog.component
    def ForNestedDestructuring(lst: list[tuple[str, str]]) -> str:
        return """
        <>
        {
            for ([i, [x,y]] in enumerate(lst)) {
                if (i > 0) <>,</>;
                <>({x},{y})</>
            }
        }
        </>
        """

    return ForNestedDestructuring


@pytest.fixture(autouse=True)
def ForDict(catalog: Catalog) -> Component:

    @catalog.component
    def ForDict(dct: dict[str, str]) -> str:
        return """
        <>|{
            for (k in dct) {
                <>"{k}":"{dct[k]}"|</>
            }
        }
        </>
        """

    return ForDict


@pytest.fixture(autouse=True)
def ForDictItems(catalog: Catalog) -> Component:

    @catalog.component
    def ForDictItems(dct: dict[str, str]) -> str:
        return """
        <>|{
            for ([k, v] in dct.items()) {
                <>"{k}":"{v}"|</>
            }
        }
        </>
        """

    return ForDictItems


@pytest.fixture(autouse=True)
def ForEnumDict(catalog: Catalog) -> Component:

    @catalog.function(name="enumerate")
    def enumerate_(lst: list[Any]):
        return list(enumerate(lst))

    @catalog.component
    def ForEnumDict(dct: dict[str, str]) -> str:
        return """
        <>
        {
            for (x in enumerate(dct)) {
                match (x[0]) {
                    0: {x[1]}
                    _: {"|" + x[1]}
                }
            }
        }
        </>
        """

    return ForEnumDict


@pytest.fixture(autouse=True)
def ForEnumDictDestructured(catalog: Catalog) -> Component:

    @catalog.component
    def ForEnumDictDestructured(dct: dict[str, str]) -> str:
        return """
        <>
        {
            for ([i, x] in enumerate(dct)) {
                match (i) {
                    0: {x}
                    _: {"|" + x}
                }
            }
        }
        </>
        """

    return ForEnumDictDestructured


@pytest.fixture(autouse=True)
def ForEnumDictItemsDestructured(catalog: Catalog) -> Component:

    @catalog.component
    def ForEnumDictDestructured(dct: dict[str, str]) -> str:
        return """
        <>
        {
            for ([i, [k,v]] in enumerate(dct.items())) {
                match (i) {
                    0: {"(" + k + "," + v + ")"}
                    _: {"|(" + k + "," + v + ")"}
                }
            }
        }
        </>
        """

    return ForEnumDictDestructured


@pytest.mark.parametrize(
    "template,lst,expected",
    [
        pytest.param(
            "<ForStmt lst={lst}/>",
            ["a", "b"],
            "<ul><li>a</li><li>b</li></ul>",
            id="for-stmt",
        ),
        pytest.param(
            "<ForBlockStmt lst={lst}/>",
            ["a", "b"],
            "<ul><li>a</li><li>b</li></ul>",
            id="for-block",
        ),
        pytest.param(
            "<ForDiamondStmt lst={lst}/>",
            ["a", "b"],
            "<ul><li>a</li><li>b</li></ul>",
            id="for-diamond",
        ),
        pytest.param(
            "<ForIndex lst={lst}/>", ["a", "b", "c"], "a,b,c", id="for-iterator"
        ),
        pytest.param(
            "<ForNestedDestructuring lst={lst}/>",
            [("a", "b"), ("c", "d"), ("y", "z")],
            "(a,b),(c,d),(y,z)",
            id="for-nested-destructuring",
        ),
    ],
)
def test_for(catalog: Catalog, template: str, lst: list[str], expected: str):
    assert catalog.render(template, lst=lst) == expected


@pytest.mark.parametrize(
    "template,lst,expected",
    [
        pytest.param(
            "<ForDict dct={lst}/>",
            {"a": "A", "m": "M", "z": "Z"},
            '|"a":"A"|"m":"M"|"z":"Z"|',
            id="for-dict-destructuring",
        ),
        pytest.param(
            "<ForDictItems dct={lst}/>",
            {"a": "A", "m": "M", "z": "Z"},
            '|"a":"A"|"m":"M"|"z":"Z"|',
            id="for-dict-items",
        ),
        pytest.param(
            "<ForEnumDict dct={lst}/>",
            {"a": "A", "m": "M", "z": "Z"},
            "a|m|z",
            id="for-enum-dict",
        ),
        pytest.param(
            "<ForEnumDictDestructured dct={lst}/>",
            {"a": "A", "m": "M", "z": "Z"},
            "(a,A)|(m,M)|(z,Z)",
            id="for-enum-dict-destructured",
        ),
    ],
)
def test_for_dict(catalog: Catalog, template: str, lst: list[str], expected: str):
    assert set(catalog.render(template, lst=lst).split("|")) == set(expected.split("|"))
