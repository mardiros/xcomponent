import pytest
from pydantic import BaseModel, ByteSize, Field
from xcomponent import Catalog, Component


class Storage(BaseModel):
    name: str = Field()
    size: ByteSize = Field(...)


@pytest.fixture()
def StoragePage(catalog: Catalog):

    @catalog.component(namespace="tests.unittests.conftest")
    def StoragePage(storage: Storage) -> str:
        return """
        <dl>
            <dt>name</dt>
            <dd>{storage.name}</dd>

            <dt>size</dt>
            <dd>{storage.size.human_readable(separator="\u00a0")}</dd>
        </dl>
        """

    return StoragePage


def test_catalog_render(StoragePage: Component):
    assert StoragePage(Storage(name="disk", size=ByteSize(2**16))) == (
        "<dl><dt>name</dt><dd>disk</dd><dt>size</dt><dd>64.0\u00a0KiB</dd></dl>"
    )
