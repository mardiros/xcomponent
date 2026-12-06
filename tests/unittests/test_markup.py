from xcomponent import Markup


def test_markup_data():
    assert str(Markup("<a/>")) == "<a/>"


def test_markup_empty():
    assert str(Markup()) == ""


def test_markup_add():
    assert str(Markup("<a>") + Markup("go") + Markup("</a>")) == "<a>go</a>"


def test_markup_encode():
    assert Markup("<a>").encode() == b"<a>"
