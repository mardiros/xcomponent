use std::collections::HashMap;
use std::fmt;

use pyo3::exceptions::{PyImportError, PyTypeError};
use pyo3::marker::Python;
use pyo3::types::{PyDict, PyInt, PyList, PyNone, PyString, PyTuple};
use pyo3::{BoundObject, IntoPyObjectExt, prelude::*};

use crate::markup::document::XDocument;
use crate::markup::tokens::{ToHtml, XNode};
use crate::namespace::XNamespace;

pub trait Truthy {
    fn is_truthy(&self) -> bool;
}

#[pyclass(from_py_object)]
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub enum LiteralKey {
    Int(isize),
    Str(String),
    Uuid(String),
}

impl fmt::Display for LiteralKey {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            LiteralKey::Int(v) => write!(f, "{}", v),
            LiteralKey::Str(v) => write!(f, "\"{}\"", v),
            LiteralKey::Uuid(v) => write!(f, "\"{}\"", v),
        }
    }
}

impl LiteralKey {
    pub fn downcast<'py>(py: Python<'py>, value: Bound<'py, PyAny>) -> Result<Self, PyErr> {
        if let Ok(v) = value.cast::<LiteralKey>() {
            return Ok(v.as_unbound().extract(py).unwrap());
        } else if let Ok(v) = value.cast::<PyInt>() {
            return Ok(LiteralKey::Int(v.extract::<isize>()?));
        } else if let Ok(v) = value.cast::<PyString>() {
            return Ok(LiteralKey::Str(v.to_string()));
        } else if value.cast::<PyAny>()?.get_type().name()? == "UUID" {
            let uuid_str = value.getattr("hex")?;
            Ok(LiteralKey::Uuid(uuid_str.to_string()))
        } else {
            let err: PyErr = PyTypeError::new_err(format!("Can't use {:?} as LiteralKey", value));
            return Err(err);
        }
    }
    pub fn into_py<'py>(&self, py: Python<'py>) -> pyo3::Bound<'py, PyAny> {
        match self {
            LiteralKey::Int(v) => v.clone().into_pyobject(py).unwrap().into_any(),
            LiteralKey::Uuid(v) => v.clone().into_pyobject(py).unwrap().into_any(),
            LiteralKey::Str(v) => v.clone().into_pyobject(py).unwrap().into_any(),
        }
    }
}

impl TryFrom<Literal> for LiteralKey {
    type Error = PyErr;

    fn try_from(lit: Literal) -> Result<Self, Self::Error> {
        match lit {
            Literal::Int(i) => Ok(LiteralKey::Int(i)),
            Literal::Str(s) => Ok(LiteralKey::Str(s)),
            Literal::Uuid(u) => Ok(LiteralKey::Uuid(u)),
            _ => Err(PyTypeError::new_err(format!(
                "Unsupported literal type for key {:?}",
                lit
            ))),
        }
    }
}

#[derive(Debug, IntoPyObject)]
pub struct PyObj {
    obj: Py<PyAny>,
}

impl PyObj {
    pub fn new(obj: Py<PyAny>) -> Self {
        PyObj { obj }
    }
    pub fn obj(&self) -> &Py<PyAny> {
        &self.obj
    }
}

impl Clone for PyObj {
    fn clone(&self) -> Self {
        Python::attach(|py| PyObj {
            obj: self.obj.clone_ref(py),
        })
    }
}

#[derive(Debug, Clone, IntoPyObject)]
pub enum BuiltinCallable {
    DictItems(HashMap<LiteralKey, Literal>),
    DictKeys(HashMap<LiteralKey, Literal>),
    DictValues(HashMap<LiteralKey, Literal>),
}

#[derive(Debug, Clone, IntoPyObject)]
pub enum Literal {
    None(()),
    Bool(bool),
    Int(isize),
    Str(String),
    Markup(String),
    Uuid(String), // Uuid type does not support IntoPyObject
    XNode(XNode),
    List(Vec<Literal>),
    Dict(HashMap<LiteralKey, Literal>),
    Callable(String), // the name of the callable
    Object(PyObj),
    BuiltinCallable(BuiltinCallable),
}

impl TryFrom<LiteralKey> for Literal {
    type Error = PyErr;

    fn try_from(key: LiteralKey) -> Result<Self, Self::Error> {
        match key {
            LiteralKey::Int(i) => Ok(Literal::Int(i)),
            LiteralKey::Str(s) => Ok(Literal::Str(s)),
            LiteralKey::Uuid(u) => Ok(Literal::Uuid(u)),
        }
    }
}

impl Literal {
    pub fn downcast<'py>(py: Python<'py>, value: Bound<'py, PyAny>) -> Result<Self, PyErr> {
        if let Ok(key) = value.extract::<LiteralKey>() {
            match key {
                LiteralKey::Int(v) => Ok(Literal::Int(v)),
                LiteralKey::Str(v) => Ok(Literal::Str(v)),
                LiteralKey::Uuid(v) => Ok(Literal::Uuid(v)),
            }
        } else if value.cast::<PyAny>()?.get_type().name()? == "str" {
            return Ok(Literal::Str(value.to_string()));
        } else if value.cast::<PyAny>()?.get_type().name()? == "Markup" {
            return Ok(Literal::Markup(value.to_string()));
        } else if value.cast::<PyAny>()?.get_type().name()? == "bool" {
            return Ok(Literal::Bool(value.extract::<bool>()?));
        } else if value.cast::<PyAny>()?.get_type().name()? == "int" {
            return Ok(Literal::Int(value.extract::<isize>()?));
        } else if let Ok(_) = value.cast::<PyNone>() {
            return Ok(Literal::None(()));
        } else if let Ok(v) = value.extract::<XNode>() {
            return Ok(Literal::XNode(v));
        } else if let Ok(seq) = value.cast::<PyList>() {
            let mut items = Vec::with_capacity(seq.len());
            for item in seq.iter() {
                items.push(Literal::downcast(py, item)?);
            }
            Ok(Literal::List(items))
        } else if let Ok(seq) = value.cast::<PyTuple>() {
            let mut items = Vec::with_capacity(seq.len());
            for item in seq.iter() {
                items.push(Literal::downcast(py, item)?);
            }
            Ok(Literal::List(items))
        } else if let Ok(dict) = value.cast::<PyDict>() {
            let mut map = HashMap::new();
            for (k, v) in dict {
                let key: LiteralKey = LiteralKey::downcast(py, k)?;
                let val: Literal = Literal::downcast(py, v)?;
                map.insert(key, val);
            }
            Ok(Literal::Dict(map))
        } else if value.cast::<PyAny>()?.get_type().name()? == "UUID" {
            let uuid_str = value.getattr("hex")?;
            Ok(Literal::Uuid(uuid_str.to_string()))
        } else {
            let o: Py<PyAny> = value.extract()?;
            Ok(Literal::Object(PyObj::new(o)))
        }
    }
    pub fn into_py<'py>(&self, py: Python<'py>) -> pyo3::Bound<'py, PyAny> {
        let ret = match self {
            Literal::None(_) => Python::None(py).into_pyobject(py).unwrap().into_any(),
            Literal::Bool(v) => v // wtf
                .into_pyobject(py)
                .unwrap()
                .unbind()
                .into_bound_py_any(py)
                .unwrap(),
            Literal::Uuid(v) => {
                let uuidmod = PyModule::import(py, "uuid").unwrap();
                let uuid_class = uuidmod.getattr("UUID").unwrap();
                let args = (PyString::new(py, v.as_str()),);
                uuid_class.call1(args).unwrap()
            }
            Literal::Int(v) => v.clone().into_pyobject(py).unwrap().into_any(),
            Literal::Str(v) => v.clone().into_pyobject(py).unwrap().into_any(),
            Literal::Markup(v) => v.clone().into_pyobject(py).unwrap().into_any(),
            Literal::XNode(v) => v.clone().into_pyobject(py).unwrap().into_any(),
            Literal::List(v) => {
                let vals = v
                    .iter()
                    .map(|o| o.into_py(py))
                    .collect::<Vec<pyo3::Bound<'py, pyo3::PyAny>>>();
                let lst = PyList::new(py, vals).unwrap();
                lst.into_any()

                // v.clone().into_pyobject(py).unwrap().into_any()
            }
            Literal::Callable(v) => v.clone().into_pyobject(py).unwrap().into_any(), // wrong!
            Literal::Object(v) => v.clone().obj.into_pyobject(py).unwrap().into_any(),
            Literal::Dict(map) => {
                let dict = PyDict::new(py);
                for (k, v) in map {
                    dict.set_item(
                        k.clone().into_pyobject(py).unwrap().into_any(),
                        v.into_py(py),
                    )
                    .unwrap();
                }
                dict.into_any()
            }
            Literal::BuiltinCallable(v) => v.clone().into_pyobject(py).unwrap().into_any(), // wrong ?
        };
        ret
    }
}

impl Truthy for Literal {
    fn is_truthy(&self) -> bool {
        match self {
            Literal::None(_) => false,
            Literal::Bool(bool) => bool.clone(),
            Literal::Int(i) => *i != 0,
            Literal::Str(s) => !s.is_empty(),
            Literal::Markup(s) => !s.is_empty(),
            Literal::Uuid(_) => true,
            Literal::XNode(_) => true,
            Literal::Callable(_) | Literal::BuiltinCallable(_) => true,
            Literal::Object(o) => Python::attach(|py| {
                let builtins = PyModule::import(py, "builtins").unwrap();
                let boolcls = builtins.getattr("bool").unwrap();
                let v = o.obj().into_pyobject(py).unwrap();
                let ret: bool = boolcls.call1((v,)).unwrap().extract().unwrap();
                ret
            }),
            Literal::List(items) => !items.is_empty(),
            Literal::Dict(d) => !d.is_empty(),
        }
    }
}

impl ToHtml for Literal {
    fn to_html<'py>(
        &self,
        py: Python<'py>,
        namespace: &XNamespace,
        context: &mut RenderContext,
    ) -> PyResult<String> {
        debug!("Rendering Literal {:?}", self);
        match self {
            Literal::None(_) => Ok("".to_string()),
            Literal::Bool(b) => Ok(format!("{}", b)),
            Literal::Int(i) => Ok(format!("{}", i)),
            Literal::Str(s) => Ok(html_escape::encode_text(s).to_string()),
            Literal::Markup(s) => Ok(format!("{}", s)),
            Literal::Callable(s) => Ok(format!("{}()", s)),
            Literal::BuiltinCallable(callable) => Ok(match callable {
                BuiltinCallable::DictKeys(_) => ".keys()".to_string(),
                BuiltinCallable::DictValues(_) => ".values()".to_string(),
                BuiltinCallable::DictItems(_) => ".items()".to_string(),
            }),
            Literal::Uuid(uuid) => Ok(format!(
                "{}-{}-{}-{}-{}",
                &uuid[0..8],
                &uuid[8..12],
                &uuid[12..16],
                &uuid[16..20],
                &uuid[20..32]
            )),
            Literal::List(l) => {
                let mut out = String::new();
                for item in l {
                    out.push_str(item.to_html(py, namespace, context)?.as_str());
                }
                Ok(out)
            }
            Literal::Dict(d) => {
                let mut out = String::new();
                out.push_str("<dl>");
                for (k, item) in d {
                    out.push_str("<dt>");
                    out.push_str(format!("{}", k).as_str());
                    out.push_str("</dt>");
                    out.push_str("<dt>");
                    out.push_str(item.to_html(py, namespace, context)?.as_str());
                    out.push_str("</dt>");
                }
                out.push_str("</dl>");
                Ok(out)
            }
            Literal::Object(o) => Ok(format!(
                "{}",
                Python::attach(|py| {
                    match o
                        .obj()
                        .into_pyobject(py)
                        .unwrap()
                        .call_method("__str__", (), None)
                    {
                        Ok(b) => {
                            let s = b.extract::<String>().unwrap();
                            html_escape::encode_text(s.as_str()).to_string()
                        }
                        Err(_) => "".to_string(),
                    }
                })
            )),
            Literal::XNode(n) => namespace.render_node(py, &n, context),
        }
    }
}

#[pyclass(skip_from_py_object)]
#[derive(Debug)]
pub struct RenderContext {
    stack: Vec<HashMap<LiteralKey, Literal>>,
    override_properties: HashMap<LiteralKey, Literal>,
    properties: HashMap<LiteralKey, Literal>,
    namespaces: Py<PyDict>,
}

impl RenderContext {
    pub fn set_override_properties(&mut self, context: &HashMap<LiteralKey, Literal>) {
        info!("Initilize properties from context");
        for (key, value) in context.iter() {
            debug!("Initialize property {} with {:?}", key, value);
            self.override_properties.insert(key.clone(), value.clone());
        }
    }
}

#[pymethods]
impl RenderContext {
    #[new]
    pub fn new(namespaces: Bound<'_, PyDict>) -> PyResult<Self> {
        Ok(Self {
            stack: vec![],
            override_properties: HashMap::new(),
            properties: HashMap::new(),
            namespaces: namespaces.unbind(),
        })
    }
    pub fn shadow<'py>(&self, py: Python<'py>) -> RenderContext {
        let mut shadow_context = Self {
            stack: vec![],
            properties: self.properties.clone(),
            override_properties: self.override_properties.clone(),
            namespaces: self.namespaces.clone_ref(py),
        };
        let gblk = LiteralKey::Str("globals".to_string());
        if let Some(glb) = self.get(&gblk) {
            shadow_context.insert(gblk, glb.clone());
        }
        shadow_context
    }
    pub fn load_imports<'py>(
        &mut self,
        py: Python<'py>,
        xdoc: &XDocument,
        namespace: &XNamespace,
    ) -> PyResult<XNamespace> {
        let mut local_namespace = namespace.clone_ref(py);
        let namespaces = self.namespaces.bind(py);

        for import in &xdoc.imports {
            let namespace = namespaces
                .get_item(import.namespace.as_str())?
                .ok_or_else(|| {
                    PyImportError::new_err(format!("No xmodule named '{}'", import.namespace))
                })?;

            let ns: PyRef<'_, XNamespace> = namespace.extract()?;

            for comp_imported in &import.components {
                let key = comp_imported
                    .alias
                    .as_deref()
                    .unwrap_or(&comp_imported.name)
                    .to_string();

                if let Some(component) = ns.get_component(py, &comp_imported.name) {
                    local_namespace.copy_component(key, component);
                } else if let Some(function) = ns.get_function(py, &comp_imported.name) {
                    local_namespace.copy_function(key, function);
                } else if let Some(function) = ns.get_property(py, &comp_imported.name) {
                    let ns_key = format!("{}.{}", import.namespace, key);
                    debug!("Loading property {}", ns_key);
                    if let Some(value) = self.override_properties.get(&LiteralKey::Str(ns_key)) {
                        debug!("Property found from initial context");
                        self.properties.insert(LiteralKey::Str(key), value.clone());
                    } else {
                        debug!("Property initialized with default value");
                        let obj = function
                            .bind(py)
                            .call_method("call", ((), PyDict::new(py)), None)?
                            .unbind();
                        self.properties
                            .insert(LiteralKey::Str(key), Literal::Object(PyObj { obj }));
                    }
                } else {
                    return Err(PyImportError::new_err(format!(
                        "Cannot import {} from {}",
                        comp_imported.name, import.namespace
                    )));
                }
            }
        }
        Ok(local_namespace)
    }

    pub fn push<'py>(&mut self, py: Python<'py>, params: Bound<'py, PyDict>) -> PyResult<()> {
        let anyparams: Bound<'py, PyAny> = params.extract()?;
        if let Literal::Dict(d) = Literal::downcast(py, anyparams)? {
            self.stack.push(d);
            debug!("stack updated {:?}", self.stack);
            Ok(())
        } else {
            // we comme from a Pydict, so this is dead code, right?
            Err(PyTypeError::new_err(format!("Invalid rendering type")))
        }
    }

    pub fn pop(&mut self) {
        self.stack.pop();
        debug!("stack popped {:?}", self.stack);
    }

    pub fn get_ns<'py>(&self, py: Python<'py>, name: &str) -> PyResult<Py<XNamespace>> {
        let namespaces = self.namespaces.bind(py);

        let namespace = namespaces
            .get_item(name)?
            .ok_or_else(|| PyImportError::new_err(format!("No xmodule named '{}'", name)))?;

        Ok(namespace.extract()?)
    }
}

impl RenderContext {
    pub fn insert(&mut self, key: LiteralKey, value: Literal) {
        let mut d = HashMap::new();
        d.insert(key, value);
        self.stack.push(d);
    }
    pub fn insert_current(&mut self, key: LiteralKey, value: Literal) {
        self.stack.last_mut().unwrap().insert(key, value);
    }
    pub fn get(&self, key: &LiteralKey) -> Option<&Literal> {
        if let Some(value) = self.stack.iter().rev().find_map(|scope| scope.get(key)) {
            Some(value)
        } else {
            self.properties.get(key)
        }
    }
}
