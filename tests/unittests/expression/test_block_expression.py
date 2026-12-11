from typing import Any, Iterable

import pytest
from xcomponent import Catalog


@pytest.fixture(autouse=True)
def components(catalog: Catalog):

    @catalog.function(name="enumerate")
    def enumerate_(iterable: Iterable[Any]) -> list[tuple[int, Any]]:
        return list(enumerate(iterable))

    @catalog.component
    def ScopedVarForLoop(lst: list[str]) -> str:
        return """
            <>{
                let a = 42;
                for a in lst:
                    <>{a}</>;
                a;
            }
            </>"""

    @catalog.component
    def ScopedVarForIf(lst: list[str]) -> str:
        return """
            <>{
                let a = 42;
                for b in enumerate(lst) {
                    if b[0] > 0 {
                        <>,</>
                    };
                    {b[1]}
                };
                {a}
            }
            </>"""



@pytest.mark.parametrize(
    "template,kwargs,expected",
    [
        # pytest.param(
        #     "<ScopedVarForLoop lst={lst} />",
        #     {"lst": ["a", "b", "c"]},
        #     "abc42",
        #     id="scoped block",
        # ),
        pytest.param(
            "<ScopedVarForIf lst={lst} />",
            {"lst": ["a", "b", "c"]},
            "a,b,c,42",
            id="scoped for-if blocks",
        ),
    ],
)
def test_nested(catalog: Catalog, template: str, kwargs: dict[str, Any], expected: str):
    assert catalog.render(template, **kwargs) == expected
