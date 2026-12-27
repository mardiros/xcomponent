from typing import Any
from uuid import UUID

import pytest
from xcomponent import Catalog, Component


class DummyContainer:
    def __contains__(self, item: int | bool | str | UUID) -> bool:
        return item == "42"


@pytest.fixture()
def In(catalog: Catalog) -> Component:
    @catalog.component(namespace="tests.unittests.conftest")
    def In(
        needle: int | bool | str | UUID | None,
        haystack: list[int | bool | str | UUID] | dict[int | bool | str | UUID, Any],
    ) -> str:
        return """<>{needle in haystack}</>"""

    return In


@pytest.fixture()
def NotIn(catalog: Catalog) -> Component:
    @catalog.component(namespace="tests.unittests.conftest")
    def NotIn(
        needle: int | bool | str | UUID | None,
        haystack: list[int | bool | str | UUID] | dict[int | bool | str | UUID, Any],
    ) -> str:
        return """<>{needle not in haystack}</>"""

    return NotIn


@pytest.mark.parametrize(
    "args,expected",
    [
        pytest.param((None, [None, 2, 3]), "true", id="none-in-list-true"),
        pytest.param((None, [1, 2, 3]), "false", id="none-in-list-false"),
        pytest.param((1, [1, 2, 3]), "true", id="int-in-list-true"),
        pytest.param((4, [1, 2, 3]), "false", id="int-in-list-false"),
        pytest.param((True, [True, False]), "true", id="bool-in-list-true"),
        pytest.param((False, [1, 2, 3]), "false", id="bool-in-list-false"),
        pytest.param(("y", "xyz"), "true", id="str-in-str-true"),
        pytest.param((".", "xyz"), "false", id="str-in-str-in-list-false"),
        pytest.param(("y", ["x", "y", "z"]), "true", id="str-in-list-true"),
        pytest.param(("!", ["x", "y", "z"]), "false", id="str-in-list-false"),
        pytest.param(("a", {"a": "A", "b": "B"}), "true", id="str-in-dict-true"),
        pytest.param(("z", {"a": "A", "b": "B"}), "false", id="str-in-dict-false"),
        pytest.param(
            (UUID(int=42), [UUID(int=40), UUID(int=42)]),
            "true",
            id="uuid-in-list-true",
        ),
        pytest.param(
            (UUID(int=88), [UUID(int=40), UUID(int=42)]),
            "false",
            id="uuid-in-list-false",
        ),
        pytest.param(("42", DummyContainer()), "true", id="value-in-obj-true"),
        # pytest.param(In("z", DummyContainer()), "false", id="value-in-obj-false"),
    ],
)
def test_in(In: Component, args: list[Any], expected: str):
    assert In(*args) == expected


@pytest.mark.parametrize(
    "args,expected",
    [
        pytest.param((None, [None, 2, 3]), "false", id="none-in-list-false"),
        pytest.param((None, [1, 2, 3]), "true", id="none-in-list-true"),
        pytest.param((1, [1, 2, 3]), "false", id="int-in-list-false"),
        pytest.param((4, [1, 2, 3]), "true", id="int-in-list-true"),
        pytest.param((True, [True, False]), "false", id="bool-in-list-false"),
        pytest.param((False, [1, 2, 3]), "true", id="bool-in-list-true"),
        pytest.param(("y", "xyz"), "false", id="str-in-str-false"),
        pytest.param((".", "xyz"), "true", id="str-in-str-in-list-true"),
        pytest.param(("y", ["x", "y", "z"]), "false", id="str-in-list-false"),
        pytest.param(("!", ["x", "y", "z"]), "true", id="str-in-list-true"),
        pytest.param(("a", {"a": "A", "b": "B"}), "false", id="str-in-dict-false"),
        pytest.param(("z", {"a": "A", "b": "B"}), "true", id="str-in-dict-true"),
        pytest.param(
            (UUID(int=42), [UUID(int=40), UUID(int=42)]),
            "false",
            id="uuid-in-list-false",
        ),
        pytest.param(
            (UUID(int=88), [UUID(int=40), UUID(int=42)]),
            "true",
            id="uuid-in-list-true",
        ),
        # pytest.param(("42", DummyContainer()), "false", id="value-in-obj-true"),
        # pytest.param(("z", DummyContainer()), "false", id="value-in-obj-false"),
    ],
)
def test_not_in(NotIn: Component, args: list[str], expected: str):
    assert NotIn(*args) == expected
