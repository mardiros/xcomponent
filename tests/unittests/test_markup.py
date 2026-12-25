from typing import Any

import pytest
from xcomponent import Markup


def test_markup_data():
    assert str(Markup("<a/>")) == "<a/>"


def test_markup_empty():
    assert str(Markup()) == ""


def test_markup_add():
    assert str(Markup("<a>") + Markup("go") + Markup("</a>")) == "<a>go</a>"


def test_markup_encode():
    assert Markup("<a>").encode() == b"<a>"


def test_markup_eq():
    assert Markup("<a>") == Markup("<a>")


@pytest.mark.parametrize(
    "self,other",
    [
        (Markup("<a>"), Markup("<b>")),
        (Markup("<a>"), "<a>"),
        (Markup("<a>"), True),
        (Markup("<a>"), object()),
    ],
)
def test_markup_neq(self: Markup, other: Any):
    assert self != other
