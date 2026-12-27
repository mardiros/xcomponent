use std::collections::HashMap;

use pyo3::{
    exceptions::PyTypeError,
    prelude::*,
    types::{PyAny, PyDict, PyTuple},
};

use crate::{
    context::{Literal, LiteralKey, RenderContext},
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
    pub xdoc: Py<XDocument>,
    params: Py<PyDict>,
    pub defaults: Py<PyDict>,
}

#[pymethods]
impl XTemplate {
    #[new]
    pub fn new(xdoc: Py<XDocument>, params: Py<PyDict>, defaults: Py<PyDict>) -> Self {
        XTemplate {
            xdoc,
            params,
            defaults,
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

    pub fn __str__<'py>(&self, py: Python<'py>) -> Result<String, PyErr> {
        let r = self.xdoc.getattr(py, "__repr__")?.call0(py)?;
        let res: String = r.extract(py)?;
        let p = self.params.getattr(py, "__repr__")?.call0(py)?;
        let pres: String = p.extract(py)?;
        Ok(format!("{}({})", res, pres))
    }
}

#[pyclass(skip_from_py_object)]
#[derive(Debug)]
pub struct XNamespace {
    name: String,
    components: HashMap<String, Py<XTemplate>>,
    functions: HashMap<String, Py<PyCallable>>,
    properties: HashMap<String, Py<PyCallable>>,
}

impl XNamespace {
    pub fn name(&self) -> &str {
        self.name.as_str()
    }
    pub fn copy_component(&mut self, name: String, component: Py<XTemplate>) {
        self.components.insert(name, component);
    }

    pub fn copy_function(&mut self, name: String, function: Py<PyCallable>) {
        self.functions.insert(name, function);
    }

    pub fn clone_ref(&self, py: Python<'_>) -> Self {
        Self {
            name: self.name.clone(),
            components: self
                .components
                .iter()
                .map(|(name, template)| (name.clone(), template.clone_ref(py)))
                .collect(),
            functions: self
                .functions
                .iter()
                .map(|(name, function)| (name.clone(), function.clone_ref(py)))
                .collect(),
            properties: self
                .properties
                .iter()
                .map(|(name, prop)| (name.clone(), prop.clone_ref(py)))
                .collect(),
        }
    }
}

#[pymethods]
impl XNamespace {
    #[new]
    pub fn new(name: &str) -> Self {
        XNamespace {
            name: name.to_owned(),
            components: HashMap::new(),
            functions: HashMap::new(),
            properties: HashMap::new(),
        }
    }

    pub fn add_component<'py>(
        &mut self,
        py: Python<'py>,
        name: &str,
        template: &str,
        params: Py<PyDict>,
        defaults: Py<PyDict>,
    ) -> PyResult<()> {
        let xdoc = parse_document(template, self.name()).map_err(|e| {
            pyo3::exceptions::PyValueError::new_err(format!(
                "Cannot parse component <{}/>:\n    {}",
                name, e
            ))
        })?;
        let py_xdoc = Py::new(py, xdoc)?;
        let template = XTemplate::new(py_xdoc, params, defaults);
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

    fn add_property<'py>(
        &mut self,
        py: Python<'py>,
        name: String,
        property: Py<PyAny>,
    ) -> PyResult<()> {
        info!("Registering property {}", name);
        debug!("{:?}", property);
        let func = PyCallable::new(property);
        let py_func = Py::new(py, func)?;
        self.properties.insert(name, py_func);
        Ok(())
    }

    pub fn get_component(&self, py: Python<'_>, name: &str) -> Option<Py<XTemplate>> {
        self.components
            .get(name)
            .map(|component| component.clone_ref(py))
    }

    pub fn get_function<'py>(&'py self, py: Python<'py>, name: &str) -> Option<Py<PyCallable>> {
        self.functions.get(name).map(|node| node.clone_ref(py))
    }

    pub fn get_property<'py>(&'py self, py: Python<'py>, name: &str) -> Option<Py<PyCallable>> {
        self.properties.get(name).map(|node| node.clone_ref(py))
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
        context: &mut RenderContext,
    ) -> PyResult<Bound<'py, PyAny>> {
        let func = self.get_function(py, name).or_else(|| {
            let builtins = context.get_ns(py, "builtins").ok()?;
            let builtins = builtins.borrow(py);
            builtins.get_function(py, name)
        });

        let func = func.ok_or_else(|| {
            PyErr::new::<pyo3::exceptions::PyKeyError, _>(format!("Function '{}' not found", name))
        })?;

        func.bind(py).call_method("call", (args, kwargs), None)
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
        let local_namespace = context.load_imports(py, xdoc, self)?;

        let initial_context = match context.get(&LiteralKey::Str("context".to_owned())) {
            Some(Literal::Dict(d)) => Some(d.clone()),
            Some(_) => return Err(PyTypeError::new_err("context must be a dict")),
            None => None,
        };

        if let Some(initial_context) = initial_context {
            context.set_override_properties(&initial_context);
        }

        xdoc.root.to_html(py, &local_namespace, context)
    }

    #[pyo3(signature = (template, namespaces, params))]
    pub fn render<'py>(
        &self,
        py: Python<'py>,
        template: &str,
        namespaces: Bound<'py, PyDict>,
        params: Option<Bound<'py, PyDict>>,
    ) -> PyResult<String> {
        let xdoc = parse_document(template, self.name())?;
        // let params = if let Some(params) = kwds {
        //     params
        // } else {
        //     PyDict::new(py)
        // };
        let mut context = RenderContext::new(namespaces)?;
        context.push(py, params.unwrap_or(PyDict::new(py)))?;

        self.render_doc(py, &xdoc, &mut context)
    }
}
