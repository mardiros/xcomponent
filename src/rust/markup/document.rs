use pyo3::prelude::*;

use crate::markup::tokens::XNode;

#[pyclass(from_py_object)]
#[derive(Debug, Clone)]
pub struct XDocument {
    pub namespace: String,
    pub imports: Vec<XImport>,
    pub root: XNode,
}

#[pymethods]
impl XDocument {
    #[getter]
    pub fn imports(&self) -> Vec<XImport> {
        self.imports.clone()
    }

    #[getter]
    pub fn root(&self) -> XNode {
        self.root.clone()
    }

    #[getter]
    pub fn namespace(&self) -> String {
        self.namespace.clone()
    }
}

#[pyclass(skip_from_py_object)]
#[derive(Debug, Clone)]
pub struct XImport {
    pub namespace: String,
    pub components: Vec<XImportItem>,
}

#[pyclass(skip_from_py_object)]
#[derive(Debug, Clone)]
pub struct XImportItem {
    pub name: String,
    pub alias: Option<String>,
}
