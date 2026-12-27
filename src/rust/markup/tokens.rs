use std::collections::HashMap;

use pyo3::prelude::*;

use crate::{
    context::{Literal, RenderContext},
    expression::ast::eval::eval_expression,
    markup::markup::PyMarkup,
    namespace::XNamespace,
};

#[inline]
fn render_attr<'py>(
    py: Python<'py>,
    namespace: &XNamespace,
    node: &XNode,
    name: &str,
    context: &mut RenderContext,
) -> PyResult<String> {
    let value = namespace.render_node(py, &node, context)?;
    let attr = if value.contains('"') {
        format!(" {}='{}'", name, value.replace('\'', "\\'"))
    } else {
        format!(" {}=\"{}\"", name, value)
    };
    Ok(attr)
}

pub trait ToHtml {
    fn to_html<'py>(
        &self,
        py: Python<'py>,
        namespace: &XNamespace,
        context: &mut RenderContext,
    ) -> PyResult<String>;
}

#[pyclass(from_py_object, eq, eq_int)]
#[derive(Debug, Clone, PartialEq)]
pub enum NodeType {
    DocType,
    Fragment,
    ScriptElement,
    Element,
    NSElement,
    Expression,
    Text,
    Comment,
}

#[pyclass(from_py_object, eq)]
#[derive(Debug, Clone, PartialEq)]
pub struct XFragment {
    children: Vec<XNode>,
}

#[pymethods]
impl XFragment {
    #[new]
    pub fn new(children: Vec<XNode>) -> Self {
        XFragment { children }
    }

    #[getter]
    pub fn children(&self) -> Vec<XNode> {
        self.children.clone()
    }

    #[classattr]
    fn __match_args__() -> (&'static str,) {
        ("children",)
    }
}

impl ToHtml for XFragment {
    fn to_html<'py>(
        &self,
        py: Python<'py>,
        namespace: &XNamespace,
        context: &mut RenderContext,
    ) -> PyResult<String> {
        let mut result = String::new();
        for child in self.children() {
            result.push_str(child.to_html(py, namespace, context)?.as_str())
        }
        Ok(result)
    }
}

#[pyclass(from_py_object, eq)]
#[derive(Debug, Clone, PartialEq)]
pub struct XScriptElement {
    name: String,
    attrs: HashMap<String, XNode>,
    body: String,
}
#[pymethods]
impl XScriptElement {
    #[new]
    pub fn new(name: String, attrs: HashMap<String, XNode>, body: String) -> Self {
        XScriptElement { name, attrs, body }
    }

    #[getter]
    fn name(&self) -> &str {
        self.name.as_str()
    }

    #[getter]
    fn attrs(&self) -> HashMap<String, XNode> {
        self.attrs.clone()
    }

    #[getter]
    fn body(&self) -> &str {
        self.body.as_str()
    }

    #[classattr]
    fn __match_args__() -> (&'static str, &'static str, &'static str) {
        ("name", "attrs", "body")
    }
}

impl ToHtml for XScriptElement {
    fn to_html<'py>(
        &self,
        py: Python<'py>,
        namespace: &XNamespace,
        context: &mut RenderContext,
    ) -> PyResult<String> {
        let mut result = String::new();
        result.push_str(format!("<{}", self.name()).as_str());
        for (name, node) in self.attrs() {
            let attr = match node {
                XNode::Expression(ref expr) => {
                    let v = eval_expression(py, expr.expression(), &namespace, context)?;
                    match v {
                        Literal::None(_) => "".to_string(),
                        Literal::Bool(false) => "".to_string(),
                        Literal::Bool(true) => format!(" {}", name),
                        _ => render_attr(py, namespace, &node, name.as_str(), context)?,
                    }
                }
                _ => render_attr(py, namespace, &node, name.as_str(), context)?,
            };
            result.push_str(format!("{}", attr).as_str());
        }
        result.push_str(">");
        result.push_str(format!("{}", self.body()).as_str());
        // The body ends wigh the closing tag, we don't need to add it.
        // result.push_str(format!("</{}>", self.name()).as_str());

        Ok(result)
    }
}

#[pyclass(from_py_object, eq)]
#[derive(Debug, Clone, PartialEq)]
pub struct XElement {
    name: String,
    attrs: HashMap<String, XNode>,
    children: Vec<XNode>,
}

#[pymethods]
impl XElement {
    #[new]
    pub fn new(name: String, attrs: HashMap<String, XNode>, children: Vec<XNode>) -> Self {
        XElement {
            name,
            attrs,
            children,
        }
    }

    #[getter]
    fn name(&self) -> &str {
        self.name.as_str()
    }

    #[getter]
    pub fn attrs(&self) -> HashMap<String, XNode> {
        self.attrs.clone()
    }

    #[getter]
    pub fn children(&self) -> Vec<XNode> {
        self.children.clone()
    }

    #[classattr]
    fn __match_args__() -> (&'static str, &'static str, &'static str) {
        ("name", "attrs", "children")
    }
}

impl ToHtml for XElement {
    fn to_html<'py>(
        &self,
        py: Python<'py>,
        namespace: &XNamespace,
        context: &mut RenderContext,
    ) -> PyResult<String> {
        let mut result = String::new();

        let component = namespace.get_component(py, self.name()).or_else(|| {
            let builtins = context.get_ns(py, "builtins").ok()?;
            let builtins = builtins.borrow(py);
            builtins.get_component(py, self.name())
        });

        match component {
            Some(py_template) => {
                debug!("Rendering template {}", py_template);
                let py_template = py_template.borrow(py);
                let xdoc = py_template.xdoc.borrow(py).clone();
                let node = xdoc.root.clone();
                let node_attrs = py_template.defaults.bind(py).copy()?;
                let ns = context.get_ns(py, xdoc.namespace.as_str())?;
                let ns = ns.borrow(py);
                let local_namespace = context.load_imports(py, &xdoc, &*ns)?;

                for (name, attrnode) in self.attrs() {
                    let name = match name.as_str() {
                        "class" => "class_".to_string(),
                        "for" => "for_".to_string(),
                        _ => name.replace('-', "_"),
                    };
                    if let XNode::Expression(ref expression) = attrnode {
                        let node_attr_v = eval_expression(
                            py,
                            expression.expression(),
                            &local_namespace,
                            context,
                        )?;

                        match node_attr_v {
                            Literal::Markup(s) => {
                                node_attrs.set_item(name, PyMarkup::new(Some(s)))?
                            }
                            Literal::XNode(e) => node_attrs.set_item(
                                name,
                                PyMarkup::new(Some(namespace.render_node(py, &e, context)?)),
                            )?,
                            _ => node_attrs.set_item(name, node_attr_v.into_py(py))?,
                        }
                    } else {
                        node_attrs.set_item(
                            name,
                            PyMarkup::new(Some(namespace.render_node(py, &attrnode, context)?)),
                        )?;
                    }
                }
                if self.children().len() > 0 {
                    let mut childchildren = String::new();
                    for child in self.children() {
                        childchildren.push_str(child.to_html(py, &namespace, context)?.as_str())
                    }
                    node_attrs.set_item("children", PyMarkup::new(Some(childchildren)))?;
                }

                let mut shadow_context = context.shadow(py);
                shadow_context.push(py, node_attrs)?;
                result.push_str(
                    local_namespace
                        .render_node(py, &node, &mut shadow_context)?
                        .as_str(),
                );
            }
            None => {
                debug!("Rendering final element <{}/>", self.name);
                result.push_str(format!("<{}", self.name).as_str());
                for (name, node) in self.attrs() {
                    let attr = match node {
                        XNode::Expression(ref expr) => {
                            let v = eval_expression(py, expr.expression(), &namespace, context)?;
                            match v {
                                Literal::None(_) => "".to_string(),
                                Literal::Bool(false) => "".to_string(),
                                Literal::Bool(true) => format!(" {}", name),
                                _ => render_attr(py, namespace, &node, name.as_str(), context)?,
                            }
                        }
                        _ => render_attr(py, namespace, &node, name.as_str(), context)?,
                    };
                    result.push_str(format!("{}", attr).as_str());
                }
                if self.children().len() > 0 {
                    result.push_str(">");
                    for child in self.children() {
                        result.push_str(child.to_html(py, namespace, context)?.as_str())
                    }
                    result.push_str(format!("</{}>", self.name).as_str());
                } else {
                    result.push_str("/>");
                }
            }
        }
        Ok(result)
    }
}

#[pyclass(from_py_object, eq)]
#[derive(Debug, Clone, PartialEq)]
pub struct XDocType {
    doctype: String,
}

#[pymethods]
impl XDocType {
    #[new]
    pub fn new(doctype: String) -> Self {
        XDocType { doctype }
    }

    #[getter]
    fn doctype(&self) -> &str {
        self.doctype.as_str()
    }

    #[classattr]
    fn __match_args__() -> (&'static str,) {
        ("doctype",)
    }
}

impl ToHtml for XDocType {
    fn to_html<'py>(
        &self,
        _: Python<'py>,
        _: &XNamespace,
        _: &mut RenderContext,
    ) -> PyResult<String> {
        Ok(format!("{}", self.doctype()))
    }
}

#[pyclass(from_py_object, eq)]
#[derive(Debug, Clone, PartialEq)]
pub struct XComment {
    comment: String,
}

#[pymethods]
impl XComment {
    #[new]
    pub fn new(comment: String) -> Self {
        XComment { comment }
    }

    #[getter]
    fn comment(&self) -> &str {
        self.comment.as_str()
    }

    #[classattr]
    fn __match_args__() -> (&'static str,) {
        ("comment",)
    }
}

impl ToHtml for XComment {
    fn to_html<'py>(
        &self,
        _: Python<'py>,
        _: &XNamespace,
        _: &mut RenderContext,
    ) -> PyResult<String> {
        Ok(format!(
            "<!--{}-->",
            html_escape::encode_text(self.comment())
        ))
    }
}

#[pyclass(from_py_object, eq)]
#[derive(Debug, Clone, PartialEq)]
pub struct XText {
    text: String,
}

#[pymethods]
impl XText {
    #[new]
    pub fn new(text: String) -> Self {
        XText { text }
    }

    #[getter]
    fn text(&self) -> &str {
        self.text.as_str()
    }

    #[classattr]
    fn __match_args__() -> (&'static str,) {
        ("text",)
    }
}

impl ToHtml for XText {
    fn to_html<'py>(
        &self,
        _: Python<'py>,
        _: &XNamespace,
        _: &mut RenderContext,
    ) -> PyResult<String> {
        return Ok(html_escape::encode_text(self.text()).to_string());
    }
}

#[pyclass(from_py_object, eq)]
#[derive(Debug, Clone, PartialEq)]
pub struct XExpression {
    expression: String,
}

#[pymethods]
impl XExpression {
    #[new]
    pub fn new(expression: String) -> Self {
        XExpression { expression }
    }

    #[getter]
    pub fn expression(&self) -> &str {
        self.expression.as_str()
    }

    #[classattr]
    fn __match_args__() -> (&'static str,) {
        ("expression",)
    }

    fn to_literal<'py>(
        &self,
        py: Python<'py>,
        namespace: &XNamespace,
        context: &mut RenderContext,
    ) -> PyResult<Literal> {
        eval_expression(py, self.expression(), namespace, context)
    }
}

impl ToHtml for XExpression {
    fn to_html<'py>(
        &self,
        py: Python<'py>,
        namespace: &XNamespace,
        context: &mut RenderContext,
    ) -> PyResult<String> {
        info!("Evaluating xexpression {}", self.expression());
        let res = self.to_literal(py, namespace, context)?;
        res.to_html(py, namespace, context)
    }
}

#[pyclass(from_py_object)]
#[derive(Debug, Clone, PartialEq)]
pub enum XNode {
    Fragment(XFragment),
    ScriptElement(XScriptElement),
    Element(XElement),
    DocType(XDocType),
    Text(XText),
    Comment(XComment),
    Expression(XExpression),
}

impl std::fmt::Display for XNode {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            XNode::Element(XElement {
                name,
                attrs,
                children,
            }) => {
                let joined_attrs = attrs
                    .iter()
                    .map(|(k, v)| format!(" {}=\"{}\"", k, v.__repr__()))
                    .collect::<String>();

                if children.is_empty() {
                    write!(f, "<{}{}/>", name, joined_attrs)
                } else {
                    write!(f, "<{}{}>", name, joined_attrs)?;
                    for child in children {
                        write!(f, "{}", child)?;
                    }
                    write!(f, "</{}>", name)
                }
            }

            XNode::ScriptElement(XScriptElement { name, attrs, body }) => {
                let joined_attrs = attrs
                    .iter()
                    .map(|(k, v)| format!(" {}=\"{}\"", k, v.__repr__()))
                    .collect::<String>();

                write!(f, "<{}{}>", name, joined_attrs)?;
                write!(f, "{}", body)?;
                write!(f, "</{}>", name)
            }

            XNode::Fragment(XFragment { children }) => {
                write!(
                    f,
                    "<>{}</>",
                    children.iter().map(|v| v.__repr__()).collect::<String>()
                )
            }
            XNode::DocType(XDocType { doctype }) => write!(f, "{}", doctype),
            XNode::Text(XText { text }) => write!(f, "{}", text),
            XNode::Comment(XComment { comment }) => write!(f, "<!--{}-->", comment),
            XNode::Expression(XExpression { expression }) => write!(f, "{{{}}}", expression),
        }
    }
}

#[pymethods]
impl XNode {
    #[getter]
    fn kind(&self) -> NodeType {
        match self {
            XNode::Fragment(_) => NodeType::Fragment,
            XNode::ScriptElement(_) => NodeType::ScriptElement,
            XNode::Element(_) => NodeType::Element,
            XNode::DocType(_) => NodeType::DocType,
            XNode::Text(_) => NodeType::Text,
            XNode::Comment(_) => NodeType::Comment,
            XNode::Expression(_) => NodeType::Expression,
        }
    }

    fn __repr__(&self) -> String {
        format!("{}", self)
    }
    fn __eq__(&self, other: &XNode) -> bool {
        self == other
    }

    #[pyo3(signature = ())]
    pub fn unwrap(&self, py: Python<'_>) -> Py<PyAny> {
        match self {
            XNode::Fragment(children) => children
                .clone()
                .into_pyobject(py)
                .unwrap()
                .into_any()
                .unbind(),
            XNode::ScriptElement(element) => element
                .clone()
                .into_pyobject(py)
                .unwrap()
                .into_any()
                .unbind(),
            XNode::Element(element) => element
                .clone()
                .into_pyobject(py)
                .unwrap()
                .into_any()
                .unbind(),
            XNode::DocType(doctype) => doctype
                .clone()
                .into_pyobject(py)
                .unwrap()
                .into_any()
                .unbind(),
            XNode::Comment(comment) => comment
                .clone()
                .into_pyobject(py)
                .unwrap()
                .into_any()
                .unbind(),
            XNode::Text(text) => text.clone().into_pyobject(py).unwrap().into_any().unbind(),
            XNode::Expression(expression) => expression
                .clone()
                .into_pyobject(py)
                .unwrap()
                .into_any()
                .unbind(),
        }
    }
}

impl<'py> IntoPyObject<'py> for &'py XNode {
    type Target = XNode;

    type Output = Bound<'py, Self::Target>;

    type Error = PyErr;

    #[inline]
    fn into_pyobject(self, py: Python<'py>) -> Result<Self::Output, Self::Error> {
        (&self).into_pyobject(py)
    }
}

impl ToHtml for XNode {
    fn to_html<'py>(
        &self,
        py: Python<'py>,
        namespace: &XNamespace,
        context: &mut RenderContext,
    ) -> PyResult<String> {
        debug!("Rendering {:?} with {:?}", self, context);
        match self {
            XNode::Fragment(f) => f.to_html(py, namespace, context),
            XNode::Element(e) => e.to_html(py, namespace, context),
            XNode::ScriptElement(e) => e.to_html(py, namespace, context),
            XNode::DocType(d) => d.to_html(py, namespace, context),
            XNode::Text(t) => t.to_html(py, namespace, context),
            XNode::Comment(c) => c.to_html(py, namespace, context),
            XNode::Expression(e) => e.to_html(py, namespace, context),
        }
    }
}
