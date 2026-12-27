from dataclasses import dataclass
from typing import Any, TypedDict
from uuid import UUID

import pytest
from xcomponent import Catalog, Component


class User(TypedDict):
    username: str


class Product(TypedDict):
    owner: User


@pytest.fixture
def DummyNode(catalog: Catalog) -> Component:
    @catalog.component(namespace="tests.unittests.conftest")
    def DummyNode(a: int) -> str:
        return """<p>{a}</p>"""

    return DummyNode


@pytest.fixture
def TypeToStr(catalog: Catalog) -> Component:
    @catalog.component(namespace="tests.unittests.conftest")
    def TypeToStr(a: Any) -> str:
        return """<>{a}</>"""

    return TypeToStr


@pytest.fixture
def DictComplexType(catalog: Catalog) -> Component:
    @catalog.component(namespace="tests.unittests.conftest")
    def DictComplexType(u: User) -> str:
        return """<>{u.username}</>"""

    return DictComplexType


@pytest.fixture
def NestedDictComplexType(catalog: Catalog) -> Component:
    @catalog.component(namespace="tests.unittests.conftest")
    def NestedDictComplexType(product: Product) -> str:
        return """<>{product.owner.username}</>"""

    return NestedDictComplexType


@pytest.fixture
def DynamicKeyDictComplexType(catalog: Catalog) -> Component:
    @catalog.component(namespace="tests.unittests.conftest")
    def DynamicKeyDictComplexType(
        products: dict[UUID | int, Product], product_id: UUID | int
    ) -> str:
        return """<>{products[product_id].owner.username}</>"""

    return DynamicKeyDictComplexType


@dataclass
class UserModel:
    username: str


@dataclass
class ProductModel:
    user_id: UUID


@pytest.fixture
def DynamicKeyDictComplexType2(catalog: Catalog) -> Component:
    @catalog.component(namespace="tests.unittests.conftest")
    def DynamicKeyDictComplexType2(
        users: dict[UUID, UserModel], product: ProductModel
    ) -> str:
        return """<>{users[product.user_id].username}</>"""

    return DynamicKeyDictComplexType2


@pytest.fixture
def DynamicKeyListComplexType(catalog: Catalog) -> Component:
    @catalog.component(namespace="tests.unittests.conftest")
    def DynamicKeyListComplexType(users: list[User], user_id: int) -> str:
        return """<>{users[user_id].username}</>"""

    return DynamicKeyListComplexType


@pytest.mark.parametrize(
    "arg,expected",
    [
        pytest.param(False, "false", id="false"),
        pytest.param(True, "true", id="true"),
        pytest.param(2, "2", id="int"),
        pytest.param("3", "3", id="str"),
        pytest.param(UUID(int=4), "00000000-0000-0000-0000-000000000004", id="uuid"),
        pytest.param(None, "", id="null"),
    ],
)
def test_simple_types(TypeToStr: Component, arg: Any, expected: str):
    assert TypeToStr(arg) == expected


@pytest.mark.parametrize(
    "arg,expected",
    [
        pytest.param({"username": "bob"}, "bob", id="dict"),
    ],
)
def test_dict_type(DictComplexType: Component, arg: Any, expected: str):
    assert DictComplexType(arg) == expected


@pytest.mark.parametrize(
    "arg,expected",
    [
        pytest.param(Product(owner=User(username="alice")), "alice", id="nested"),
    ],
)
def test_nested_dict_type(NestedDictComplexType: Component, arg: Any, expected: str):
    assert NestedDictComplexType(arg) == expected


@pytest.mark.parametrize(
    "args,expected",
    [
        pytest.param(
            (
                {
                    UUID(int=1): Product(owner=User(username="alice")),
                    UUID(int=2): Product(owner=User(username="bob")),
                    UUID(int=3): Product(owner=User(username="bernard")),
                },
                UUID(int=3),
            ),
            "bernard",
            id="uuid",
        ),
        pytest.param(
            (
                {
                    1: Product(owner=User(username="alice")),
                    2: Product(owner=User(username="bob")),
                    3: Product(owner=User(username="bernard")),
                },
                3,
            ),
            "bernard",
            id="int",
        ),
    ],
)
def test_dynamic_key(
    DynamicKeyDictComplexType: Component, args: list[Any], expected: str
):
    assert DynamicKeyDictComplexType(*args) == expected


@pytest.mark.parametrize(
    "args,expected",
    [
        pytest.param(
            (
                [
                    User(username="alice"),
                    User(username="bob"),
                    User(username="bernard"),
                ],
                2,
            ),
            "bernard",
            id="idx",
        ),
        pytest.param(
            (
                [
                    User(username="alice"),
                    User(username="bob"),
                    User(username="bernard"),
                ],
                -1,
            ),
            "bernard",
            id="-idx",
        ),
    ],
)
def test_dynamic_key_list(
    DynamicKeyListComplexType: Component, args: list[Any], expected: str
):
    assert DynamicKeyListComplexType(*args) == expected


@pytest.mark.parametrize(
    "args,expected",
    [
        pytest.param(
            (
                {
                    UUID(int=1): User(username="alice"),
                    UUID(int=2): User(username="bob"),
                    UUID(int=3): User(username="bernard"),
                },
                ProductModel(user_id=UUID(int=3)),
            ),
            "bernard",
            id="nested-attribute-with-dataclass",
        ),
    ],
)
def test_dynamic_key_nested_dataclass(
    DynamicKeyDictComplexType2: Component, args: list[Any], expected: str
):
    assert DynamicKeyDictComplexType2(*args) == expected
