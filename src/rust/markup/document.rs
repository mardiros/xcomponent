use pyo3::prelude::*;

use crate::markup::tokens::XNode;

#[pyclass]
#[derive(Debug)]
pub struct XDocument {
    pub imports: Vec<XImport>,
    pub root: XNode,
}

#[pymethods]
impl XDocument {
    #[getter]
    fn root(&self) -> XNode {
        self.root.clone()
    }
}

#[pyclass]
#[derive(Debug)]
pub struct XImport {
    pub namespace: String,
    pub components: Vec<XImportItem>,
}

#[pyclass]
#[derive(Debug)]
pub struct XImportItem {
    pub name: String,
    pub alias: Option<String>,
}
