use pyo3::prelude::*;

#[pyclass(name = "Markup")]
pub struct PyMarkup {
    #[pyo3(get)]
    value: String,
}

#[pymethods]
impl PyMarkup {
    #[new]
    #[pyo3(signature = (value=None))]
    pub fn new(value: Option<String>) -> Self {
        Self {
            value: value.unwrap_or_default(),
        }
    }

    #[pyo3(name = "encode")]
    #[pyo3(signature = (encoding=None))]
    pub fn encode(&self, encoding: Option<&str>) -> PyResult<Vec<u8>> {
        match encoding.unwrap_or("utf-8").to_lowercase().as_str() {
            "utf-8" | "utf8" => Ok(self.value.as_bytes().to_vec()),
            _ => Err(pyo3::exceptions::PyLookupError::new_err(
                "Unsupported encoding",
            )),
        }
    }

    #[pyo3(name = "__str__")]
    pub fn __str__(&self) -> &str {
        &self.value
    }

    #[pyo3(name = "__add__")]
    pub fn add(&self, other: &PyMarkup) -> Self {
        Self {
            value: format!("{}{}", self.value, other.value),
        }
    }

    #[pyo3(name = "__radd__")]
    pub fn radd(&self, other: &PyMarkup) -> Self {
        Self {
            value: format!("{}{}", other.value, self.value),
        }
    }

    #[pyo3(name = "__repr__")]
    pub fn __repr__(&self) -> String {
        format!("Markup({:?})", self.value)
    }

    #[pyo3(name = "__eq__")]
    pub fn __eq__(&self, other: &PyMarkup) -> bool {
        self.value == other.value
    }

}
