"""Registry of XComponents."""

import inspect
from collections.abc import Callable, Mapping
from functools import wraps
from typing import Any, overload

from xcomponent.xcore import (
    Markup,
    RenderContext,
    XNamespace,
    XNode,
)

__all__ = ["Catalog", "Component", "Function"]


Component = Callable[..., str]
"""
A component is a function that takes parameters which are the component parameters,
and always return a string, which is the template.

Then the callable has to be decorated with the [@catalog.component](#xcomponent.Catalog.component)
"""

Function = Callable[..., Any]
"""
A function is a python function will be available in the template.

Then the callable has to be decorated with the [@catalog.function](#xcomponent.Catalog.function)
"""

Property = Callable[..., Any]
"""
A property is a function that return a value which will be used as a read-only value.

Then the callable has to be decorated with the [@catalog.property](#xcomponent.Catalog.property)
"""


class Catalog:
    """
    Store all the components and functions to render templates.
    """

    def __init__(self) -> None:
        self._namespaces: dict[str, XNamespace] = {}
        self.load_builtins()

    def render(
        self,
        content: str,
        /,
        params: Any | None = None,
        *,
        namespace: str | None = None,
        properties: Mapping[str, Any] | None = None,
    ) -> str:
        """
        Render the given markup.

        :param content: The markup to render
        :param namespace: The default namespace to use while rendering, i.e.
            where the components not imported in the content lives.
        :param params: rendering context.
            the special key "globals" of the rendering context is passed
            to all children during the rendering, other variable requires
            a "props drilling".
        :return: the rendered template.
        """
        if not namespace:
            ns = inspect.getmodule(inspect.stack()[1][0])
            if not ns:
                raise RuntimeError("Can't render from current stack.")
            namespace = ns.__name__
        if namespace not in self._namespaces:
            namespace = "builtins"
        return self._namespaces[namespace].render(
            content,
            self._namespaces,
            params,
            properties,
        )

    def register_component(
        self,
        namespace: str,
        component_name: str,
        component: Component,
    ) -> None:
        """
        Register a template.

        :param component_name: the name of the component.
        :param component: function called when a step in a scenario match the pattern.
        """
        signature = inspect.signature(component)

        kwargs: dict[str, Any] = {}
        parameters: dict[str, type | Any] = {}
        defaults: dict[str, Any] = {}

        for name, param in signature.parameters.items():
            kwargs[name] = None
            if param.default != inspect._empty:
                defaults[name] = param.default
            if param.annotation is not inspect.Parameter.empty:
                parameters[name] = param.annotation
            else:
                parameters[name] = Any

        template = component(**kwargs)
        if namespace not in self._namespaces:
            self._namespaces[namespace] = XNamespace(namespace)
        self._namespaces[namespace].add_component(
            component_name,
            template,
            parameters,
            defaults,
        )

    @overload
    def component(self, name: Component) -> Component: ...

    @overload
    def component(
        self,
        name: str = "",
        namespace: str | None = None,
    ) -> Callable[[Component], Component]: ...

    def component(
        self, name: str | Component = "", namespace: str | None = None
    ) -> Callable[[Component], Component] | Component:
        """
        Decorator to register a template with its schema parameters.

        :param name: optional name for the component, by default,
                     it is the function name.
        :param use: optional catalogs to include to render the template.
        :return: A function that render the component without global variable supports.
        """
        component_name: str = (
            name.__name__ if isinstance(name, Callable) else name  # type: ignore
        )

        def decorator(fn: Component):

            fn_name = fn.__name__  # type: ignore

            nonlocal namespace
            if namespace is None:
                namespace = fn.__module__

            if namespace not in self._namespaces:
                self._namespaces[namespace] = XNamespace(namespace)
            ns = self._namespaces[namespace]

            @wraps(fn)
            def render(*args: Any, **kwargs: Any) -> str:
                template = ns.get_component(
                    component_name or fn_name
                ) or self._namespaces["builtins"].get_component(
                    component_name or fn_name
                )
                context = RenderContext(self._namespaces)
                context.push(template.defaults)
                if args:
                    for i, key in enumerate(template.params.keys()):
                        if i < len(args):
                            kwargs[key] = args[i]
                        else:
                            break
                for key, typ in template.params.items():
                    if typ is XNode:
                        kwargs[key] = Markup(
                            ns.render(kwargs[key], self._namespaces, {}, {})
                        )

                context.push(kwargs)
                return ns.render_doc(template.xdoc, context)

            self.register_component(namespace, component_name or fn_name, fn)
            return render

        if callable(name):
            return decorator(name)  # type: ignore
        else:
            return decorator

    @overload
    def property(self, name: Property, namespace: str | None = None) -> Property: ...

    @overload
    def property(self, name: str = "", namespace: str | None = None) -> Property: ...

    def property(
        self, name: str | Property = "", namespace: str | None = None
    ) -> Property:
        """
        Decorator to register a property readable from the .

        It can be used as a decorator ( `@catalog.context` )

        :param name: name of the function in case it is the parametrized function
        :return: the decorated method.
        """
        if callable(name):
            if namespace is None:
                namespace = name.__module__

            if namespace not in self._namespaces:
                self._namespaces[namespace] = XNamespace(namespace)
            ns = self._namespaces[namespace]

            ns.add_property(name.__name__, name)  # type: ignore
            return name

        def decorator(fn: Function) -> Function:

            nonlocal namespace
            if namespace is None:
                namespace = fn.__module__
            if namespace not in self._namespaces:
                self._namespaces[namespace] = XNamespace(namespace)

            ns = self._namespaces[namespace]
            ns.add_property(name or fn.__name__, fn)  # type: ignore
            return fn

        return decorator

    @overload
    def function(self, name: Function, namespace: str | None = None) -> Function: ...

    @overload
    def function(
        self, name: str = "", namespace: str | None = None
    ) -> Callable[[Function], Function]: ...

    def function(
        self, name: str | Function = "", namespace: str | None = None
    ) -> Function:
        """
        Decorator to register a template with its schema parameters.

        It can be used as a decorator ( `@catalog.function` )
        or a parametrized decorator ( `@catalog.function(name="registered_name")` )

        :param name: name of the function in case it is the parametrized function
        :return: the decorated method.
        """
        if callable(name):
            if namespace is None:
                namespace = name.__module__

            if namespace not in self._namespaces:
                self._namespaces[namespace] = XNamespace(namespace)
            ns = self._namespaces[namespace]

            ns.add_function(name.__name__, name)  # type: ignore
            return name

        def decorator(fn: Function) -> Function:

            nonlocal namespace
            if namespace is None:
                namespace = fn.__module__
            if namespace not in self._namespaces:
                self._namespaces[namespace] = XNamespace(namespace)

            ns = self._namespaces[namespace]
            ns.add_function(name or fn.__name__, fn)  # type: ignore
            return fn

        return decorator

    def load_builtins(self):
        """Load builtins function to the builtins catalog."""
        self.function(abs)
        self.function(all)
        self.function(any)
        self.function(ascii)
        self.function(bin)
        self.function(bool)
        self.function(chr)
        self.function(dir)
        self.function(divmod)
        self.function(enumerate)
        self.function(filter)
        self.function(float)
        self.function(hash)
        self.function(hex)
        self.function(id)
        self.function(int)
        self.function(iter)
        self.function(len)
        self.function(list)
        self.function(map)
        self.function(max)
        self.function(min)
        self.function(next)
        self.function(oct)
        self.function(ord)
        self.function(pow)
        self.function(range)
        self.function(repr)
        self.function(reversed)
        self.function(round)
        self.function(slice)
        self.function(sorted)
        self.function(str)
        self.function(sum)
        self.function(type)
        self.function(vars)
        self.function(zip)
