use pyo3::prelude::*;

#[pyclass(name = "Markup")]
pub struct PyMarkup {
    #[pyo3(get)]
    value: String,
}

#[pymethods]
impl PyMarkup {
    #[new]
    pub fn new(value: String) -> Self {
        Self { value }
    }

    pub fn __str__(&self) -> &str {
        &self.value
    }

    pub fn __repr__(&self) -> String {
        format!("Markup({:?})", self.value)
    }
}
