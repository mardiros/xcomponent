"""Typing for the rust code."""

from collections.abc import Callable, Mapping
from enum import Enum
from typing import Any, Self

class NodeType(Enum):
    Element = "Element"
    ScriptElement = "ScriptElement"
    Comment = "Comment"
    Text = "Text"
    Expression = "Expression"
    Fragment = "Fragment"

class XFragment:
    children: list[XNode]
    __match_args__ = ("children",)

    def __init__(self, children: list[XNode]) -> None: ...

class XElement:
    name: str
    attrs: dict[str, XNode]
    children: list[XNode]

    __match_args__ = ("name", "attrs", "children")

    def __init__(
        self, name: str, attrs: dict[str, XNode], children: list[XNode]
    ) -> None: ...

class XNSElement:
    namespace: str
    name: str
    attrs: dict[str, XNode]
    children: list[XNode]

    __match_args__ = ("namespace", "name", "attrs", "children")

    def __init__(
        self, namespace: str, name: str, attrs: dict[str, XNode], children: list[XNode]
    ) -> None: ...

class XScriptElement:
    name: str
    attrs: dict[str, XNode]
    body: str

    __match_args__ = ("name", "attrs", "body")

    def __init__(self, name: str, attrs: dict[str, XNode], body: str) -> None: ...

class XText:
    text: str

    __match_args__ = ("text",)

    def __init__(self, text: str) -> None: ...

class XComment:
    comment: str

    __match_args__ = ("comment",)

    def __init__(self, comment: str) -> None: ...

class XExpression:
    expression: str

    __match_args__ = ("expression",)

    def __init__(self, expression: str) -> None: ...

class XNode:
    """Represent a node in the markup."""

    @staticmethod
    def Fragment(fragment: XFragment, /) -> XNode: ...
    @staticmethod
    def Element(element: XElement, /) -> XNode: ...
    @staticmethod
    def ScriptElement(element: XScriptElement, /) -> XNode: ...
    @staticmethod
    def Comment(text: XComment) -> XNode: ...
    @staticmethod
    def Text(text: XText) -> XNode: ...
    @staticmethod
    def Expression(expression: XExpression) -> XNode: ...
    def __init__(self) -> None: ...
    def kind(self) -> NodeType: ...
    def __eq__(self, other: object) -> bool: ...
    def unwrap(
        self,
    ) -> XFragment | XElement | XNSElement | XComment | XText | XExpression: ...

class XDocument:
    root: XNode

class Markup:
    """A string like object that hold markup safe node."""

    def __init__(self, value: str | None = None) -> None: ...
    def __add__(self, other: Self) -> Self: ...
    def __radd__(self, other: Self) -> Self: ...
    def encode(self, encoding: str | None = None) -> bytes: ...

def parse_document(raw: str) -> XDocument:
    """
    Parse the given markup and return the root XNode.

    If the raw template is not valid, then a ValueError exception is raised,
    with an invalid markup hint message.
    """

def extract_expr_i18n_messages(
    raw: str,
) -> list[Any]:
    """
    Used for i18n extraction message purpose.
    """

class XTemplate:
    xdoc: XDocument
    root: XNode
    params: Mapping[str, type | Any]
    defaults: Mapping[str, Any]

class XNamespace:
    """Catalog of templates en functions."""

    def __init__(self) -> None: ...
    def add_component(
        self,
        name: str,
        template: str,
        params: Mapping[str, type | Any],
        defaults: Mapping[str, Any],
    ) -> None: ...
    def add_function(self, name: str, fn: Callable[..., Any]) -> None: ...
    def get(self, name: str) -> XTemplate: ...
    def render_node(self, node: XNode, params: RenderContext) -> str: ...
    def render_doc(self, xdoc: XDocument, params: RenderContext) -> str: ...
    def render(
        self, template: str, namespaces: dict[str, XNamespace], params: dict[str, Any]
    ) -> str: ...

class RenderContext:
    def __init__(self) -> None: ...
    def push(self, params: Mapping[str, Any]) -> None: ...
    def pop(self) -> None: ...
