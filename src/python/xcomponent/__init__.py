"""XComponent library."""

from importlib import metadata

from xcomponent.adapters.babel import extract_xcomponent
from xcomponent.service.catalog import Catalog, Component, Function
from xcomponent.xcore import Markup, XNode

__all__ = ["Catalog", "Component", "Function", "Markup", "XNode", "extract_xcomponent"]
__version__ = metadata.version("xcomponent")
