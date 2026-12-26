use std::collections::HashMap;

use pyo3::{
    prelude::*,
    types::{PyAny, PyDict, PyTuple},
};

use crate::{
    context::RenderContext,
    markup::{
        document::XDocument,
        parser::parse_document,
        tokens::{ToHtml, XNode},
    },
};

#[pyclass(skip_from_py_object)]
pub struct PyCallable {
    callable: Py<PyAny>,
}

#[pymethods]
impl PyCallable {
    #[new]
    fn new(callable: Py<PyAny>) -> Self {
        PyCallable { callable }
    }

    fn call<'py>(
        &self,
        py: Python<'py>,
        args: Py<PyTuple>,
        kwargs: &Bound<'py, PyDict>,
    ) -> PyResult<Bound<'py, PyAny>> {
        self.callable.bind(py).call(args, Some(kwargs))
    }
}

#[pyclass(skip_from_py_object)]
#[derive(Debug)]
pub struct XTemplate {
    xdoc: Py<XDocument>,
    params: Py<PyDict>,
    defaults: Py<PyDict>,
    namespaces: Py<PyDict>,
}

#[pymethods]
impl XTemplate {
    #[new]
    pub fn new(
        xdoc: Py<XDocument>,
        params: Py<PyDict>,
        defaults: Py<PyDict>,
        namespaces: Py<PyDict>,
    ) -> Self {
        XTemplate {
            xdoc,
            params,
            defaults,
            namespaces,
        }
    }

    #[getter]
    pub fn xdoc<'py>(&self, py: Python<'py>) -> &Bound<'py, XDocument> {
        self.xdoc.bind(py)
    }

    #[getter]
    pub fn root<'py>(&self, py: Python<'py>) -> XNode {
        self.xdoc
            .getattr(py, "root")
            .unwrap()
            .extract::<XNode>(py)
            .unwrap()
    }

    #[getter]
    pub fn params<'py>(&self, py: Python<'py>) -> &Bound<'py, PyAny> {
        self.params.bind(py)
    }

    #[getter]
    pub fn defaults<'py>(&self, py: Python<'py>) -> &Bound<'py, PyAny> {
        self.defaults.bind(py)
    }

    #[getter]
    pub fn namespaces<'py>(&self, py: Python<'py>) -> &Bound<'py, PyAny> {
        self.namespaces.bind(py)
    }

    pub fn __str__<'py>(&self, py: Python<'py>) -> Result<String, PyErr> {
        let r = self.xdoc.getattr(py, "__repr__")?.call0(py)?;
        let res: String = r.extract(py)?;
        let p = self.params.getattr(py, "__repr__")?.call0(py)?;
        let pres: String = p.extract(py)?;
        Ok(format!("{}({})", res, pres))
    }
}

#[pyclass(skip_from_py_object)]
pub struct XCatalog {
    components: HashMap<String, Py<XTemplate>>,
    functions: HashMap<String, Py<PyCallable>>,
}

#[pymethods]
impl XCatalog {
    #[new]
    pub fn new() -> Self {
        XCatalog {
            components: HashMap::new(),
            functions: HashMap::new(),
        }
    }

    pub fn add_component<'py>(
        &mut self,
        py: Python<'py>,
        name: &str,
        template: &str,
        params: Py<PyDict>,
        defaults: Py<PyDict>,
        namespaces: Py<PyDict>,
    ) -> PyResult<()> {
        let xdoc = parse_document(template).map_err(|e| {
            pyo3::exceptions::PyValueError::new_err(format!(
                "Cannot parse component <{}/>:\n    {}",
                name, e
            ))
        })?;
        let py_xdoc = Py::new(py, xdoc)?;
        let template = XTemplate::new(py_xdoc, params, defaults, namespaces);
        info!("Registering node {}", name);
        debug!("{:?}", template);
        let py_template = Py::new(py, template)?;
        self.components.insert(name.to_owned(), py_template);
        Ok(())
    }

    fn add_function<'py>(
        &mut self,
        py: Python<'py>,
        name: String,
        function: Py<PyAny>,
    ) -> PyResult<()> {
        info!("Registering function {}", name);
        debug!("{:?}", function);
        let func = PyCallable::new(function);
        let py_func = Py::new(py, func)?;
        self.functions.insert(name, py_func);
        Ok(())
    }

    pub fn get<'py>(
        &'py self,
        py: Python<'py>,
        name: &'py str,
    ) -> Option<&'py Bound<'py, XTemplate>> {
        self.components.get(name).map(|node| node.bind(py))
    }

    pub fn functions(&self) -> &HashMap<String, Py<PyCallable>> {
        &self.functions
    }
    pub fn call<'py>(
        &self,
        py: Python<'py>,
        name: &str,
        args: &Bound<'py, PyTuple>,
        kwargs: &Bound<'py, PyDict>,
    ) -> PyResult<Bound<'py, PyAny>> {
        let func = self
            .functions
            .get(name)
            .ok_or_else(|| PyErr::new::<pyo3::exceptions::PyKeyError, _>("Function not found"))?;
        let res = func.bind(py).call_method("call", (args, kwargs), None);
        res
    }

    pub fn render_node<'py>(
        &self,
        py: Python<'py>,
        node: &XNode,
        context: &'py mut RenderContext,
    ) -> PyResult<String> {
        node.to_html(py, &self, context)
    }

    pub fn render_doc<'py>(
        &self,
        py: Python<'py>,
        xdoc: &XDocument,
        context: &'py mut RenderContext,
    ) -> PyResult<String> {
        context.load_imports(&xdoc)?;
        xdoc.root.to_html(py, &self, context)
    }

    #[pyo3(signature = (template, **kwds))]
    pub fn render<'py>(
        &self,
        py: Python<'py>,
        template: &str,
        kwds: Option<Bound<'py, PyDict>>,
    ) -> PyResult<String> {
        let xdoc = parse_document(template)?;
        let params = if let Some(params) = kwds {
            params
        } else {
            PyDict::new(py)
        };
        let mut context = RenderContext::new();
        context.push(py, params)?;

        self.render_doc(py, &xdoc, &mut context)
    }
}
