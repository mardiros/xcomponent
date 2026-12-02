from typing import Any
from uuid import UUID

import pytest
from xcomponent import Catalog

catalog = Catalog()


class DummyContainer:
    def __contains__(self, item: int | bool | str | UUID) -> bool:
        return item == "42"


@catalog.component
def In(
    needle: int | bool | str | UUID | None,
    haystack: list[int | bool | str | UUID] | dict[int | bool | str | UUID, Any],
) -> str:
    return """<>{needle in haystack}</>"""


@catalog.component
def NotIn(
    needle: int | bool | str | UUID | None,
    haystack: list[int | bool | str | UUID] | dict[int | bool | str | UUID, Any],
) -> str:
    return """<>{needle not in haystack}</>"""


@pytest.mark.parametrize(
    "component,expected",
    [
        pytest.param(In(None, [None, 2, 3]), "true", id="none-in-list-true"),
        pytest.param(In(None, [1, 2, 3]), "false", id="none-in-list-false"),
        pytest.param(In(1, [1, 2, 3]), "true", id="int-in-list-true"),
        pytest.param(In(4, [1, 2, 3]), "false", id="int-in-list-false"),
        pytest.param(In(True, [True, False]), "true", id="bool-in-list-true"),
        pytest.param(In(False, [1, 2, 3]), "false", id="bool-in-list-false"),
        pytest.param(In("y", "xyz"), "true", id="str-in-str-true"),
        pytest.param(In(".", "xyz"), "false", id="str-in-str-in-list-false"),
        pytest.param(In("y", ["x", "y", "z"]), "true", id="str-in-list-true"),
        pytest.param(In("!", ["x", "y", "z"]), "false", id="str-in-list-false"),
        pytest.param(In("a", {"a": "A", "b": "B"}), "true", id="str-in-dict-true"),
        pytest.param(In("z", {"a": "A", "b": "B"}), "false", id="str-in-dict-false"),
        pytest.param(
            In(UUID(int=42), [UUID(int=40), UUID(int=42)]),
            "true",
            id="uuid-in-list-true",
        ),
        pytest.param(
            In(UUID(int=88), [UUID(int=40), UUID(int=42)]),
            "false",
            id="uuid-in-list-false",
        ),
        pytest.param(In("42", DummyContainer()), "true", id="value-in-obj-true"),
        # pytest.param(In("z", DummyContainer()), "false", id="value-in-obj-false"),
    ],
)
def test_in(component: str, expected: str):
    assert component == expected


@pytest.mark.parametrize(
    "component,expected",
    [
        pytest.param(NotIn(None, [None, 2, 3]), "false", id="none-in-list-false"),
        pytest.param(NotIn(None, [1, 2, 3]), "true", id="none-in-list-true"),
        pytest.param(NotIn(1, [1, 2, 3]), "false", id="int-in-list-false"),
        pytest.param(NotIn(4, [1, 2, 3]), "true", id="int-in-list-true"),
        pytest.param(NotIn(True, [True, False]), "false", id="bool-in-list-false"),
        pytest.param(NotIn(False, [1, 2, 3]), "true", id="bool-in-list-true"),
        pytest.param(NotIn("y", "xyz"), "false", id="str-in-str-false"),
        pytest.param(NotIn(".", "xyz"), "true", id="str-in-str-in-list-true"),
        pytest.param(NotIn("y", ["x", "y", "z"]), "false", id="str-in-list-false"),
        pytest.param(NotIn("!", ["x", "y", "z"]), "true", id="str-in-list-true"),
        pytest.param(NotIn("a", {"a": "A", "b": "B"}), "false", id="str-in-dict-false"),
        pytest.param(NotIn("z", {"a": "A", "b": "B"}), "true", id="str-in-dict-true"),
        pytest.param(
            NotIn(UUID(int=42), [UUID(int=40), UUID(int=42)]),
            "false",
            id="uuid-in-list-false",
        ),
        pytest.param(
            NotIn(UUID(int=88), [UUID(int=40), UUID(int=42)]),
            "true",
            id="uuid-in-list-true",
        ),
        # pytest.param(NotIn("42", DummyContainer()), "false", id="value-in-obj-true"),
        # pytest.param(NotIn("z", DummyContainer()), "false", id="value-in-obj-false"),
    ],
)
def test_not_in(component: str, expected: str):
    assert component == expected
