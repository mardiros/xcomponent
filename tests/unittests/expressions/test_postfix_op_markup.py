from typing import TypedDict

import pytest
from xcomponent import Catalog

OptionItem = str | int


class Option(TypedDict):
    value: OptionItem
    text: OptionItem


@pytest.fixture(autouse=True)
def DropDownWidgetOption(catalog: Catalog):

    @catalog.component
    def DropDownWidgetOption(id: str, opt: Option, value: OptionItem) -> str:
        return """
        <Option
            id={id + "-" + opt.value.replace(" ", "-")}
            value={opt.value}
            selected={value and value == opt.value}
            >
          {opt.text}
        </Option>
        """

    return DropDownWidgetOption


def test_render_dropdown(catalog: Catalog):
    rendered = catalog.render(
        "<DropDownWidgetOption id={id} opt={opt} value={value} />",
        params={
            "id": "foo",
            "opt": {
                "value": "1",
                "text": "foo",
            },
            "value": "2",
        },
    )
    assert (
        # hashmap are not ordered in rust
        rendered == '<Option id="foo-1" value="1">foo</Option>'
        or rendered == '<Option value="1" id="foo-1">foo</Option>'
    )
