use std::cmp::min;
use std::collections::HashMap;

use pyo3::exceptions::{
    PyAttributeError, PyIndexError, PyKeyError, PyTypeError, PyZeroDivisionError,
};
use pyo3::prelude::*;
use pyo3::types::{PyDict, PyTuple};

use crate::context::{BuiltinCallable, Literal, LiteralKey, RenderContext, Truthy};
use crate::expression::ast::model::{AST, ASTPattern};
use crate::expression::ast::parse::parse;
use crate::expression::tokens::{ExpressionToken, ForPattern, UnaryOperator};
use crate::expression::{parser::tokenize, tokens::Operator};
use crate::markup::tokens::ToHtml;
use crate::namespace::XNamespace;

fn eval_add(l: Literal, r: Literal) -> PyResult<Literal> {
    match (l, r) {
        (Literal::Int(a), Literal::Int(b)) => Ok(Literal::Int(a + b)),
        (Literal::Int(a), Literal::Bool(b)) => Ok(Literal::Int(a + b as isize)),
        (Literal::Bool(a), Literal::Int(b)) => Ok(Literal::Int(a as isize + b)),
        (Literal::Bool(a), Literal::Bool(b)) => Ok(Literal::Int(a as isize + b as isize)),
        (Literal::Str(a), Literal::Str(b)) => Ok(Literal::Str(a + &b)),

        (Literal::Markup(a), Literal::Markup(b)) => Ok(Literal::Markup(a + &b)),
        (Literal::Markup(a), Literal::Str(b)) => {
            Ok(Literal::Markup(a + &html_escape::encode_text(&b)))
        }
        (Literal::Str(a), Literal::Markup(b)) => Ok(Literal::Markup(
            html_escape::encode_text(&a).to_string() + &b,
        )),
        (a, b) => Err(PyErr::new::<pyo3::exceptions::PyTypeError, _>(format!(
            "Cannot add {:?} + {:?}, type mismatch",
            a, b
        ))),
    }
}

fn eval_sub(l: Literal, r: Literal) -> PyResult<Literal> {
    match (l, r) {
        (Literal::Int(a), Literal::Int(b)) => Ok(Literal::Int(a - b)),
        (Literal::Int(a), Literal::Bool(b)) => Ok(Literal::Int(a - b as isize)),
        (Literal::Bool(a), Literal::Int(b)) => Ok(Literal::Int(a as isize - b)),
        (Literal::Bool(a), Literal::Bool(b)) => Ok(Literal::Int(a as isize - b as isize)),
        (a, b) => Err(PyErr::new::<pyo3::exceptions::PyTypeError, _>(format!(
            "Cannot substract {:?} - {:?}, type mismatch",
            a, b
        ))),
    }
}

fn eval_mul(l: Literal, r: Literal) -> PyResult<Literal> {
    match (l, r) {
        (Literal::Int(a), Literal::Int(b)) => Ok(Literal::Int(a * b)),
        (Literal::Int(a), Literal::Bool(b)) => Ok(Literal::Int(a * b as isize)),
        (Literal::Bool(a), Literal::Int(b)) => Ok(Literal::Int(a as isize * b)),
        (Literal::Bool(a), Literal::Bool(b)) => Ok(Literal::Int(a as isize * b as isize)),
        (Literal::Str(a), Literal::Int(b)) | (Literal::Markup(a), Literal::Int(b)) => {
            Ok(Literal::Str(if b > 0 {
                a.repeat(b as usize)
            } else {
                "".to_string()
            }))
        }
        (Literal::Str(a), Literal::Bool(b)) | (Literal::Markup(a), Literal::Bool(b)) => {
            Ok(Literal::Str(a.repeat(b as usize)))
        }
        (a, b) => Err(PyErr::new::<pyo3::exceptions::PyTypeError, _>(format!(
            "Cannot multiply {:?} * {:?}, type mismatch",
            a, b
        ))),
    }
}

fn eval_div(l: Literal, r: Literal) -> PyResult<Literal> {
    match (l, r) {
        (Literal::Int(a), Literal::Int(b)) => {
            if b == 0 {
                Err(PyErr::new::<PyZeroDivisionError, _>("Division by zero"))
            } else {
                Ok(Literal::Int(a / b))
            }
        }
        (Literal::Int(a), Literal::Bool(b)) => {
            if b as isize == 0 {
                Err(PyErr::new::<PyZeroDivisionError, _>("Division by zero"))
            } else {
                Ok(Literal::Int(a / b as isize))
            }
        }
        (Literal::Bool(a), Literal::Int(b)) => {
            if b == 0 {
                Err(PyErr::new::<PyZeroDivisionError, _>("Division by zero"))
            } else {
                Ok(Literal::Int(a as isize / b))
            }
        }
        (Literal::Bool(a), Literal::Bool(b)) => {
            if b as isize == 0 {
                Err(PyErr::new::<PyZeroDivisionError, _>("Division by zero"))
            } else {
                Ok(Literal::Int(a as isize / b as isize))
            }
        }
        (a, b) => Err(PyErr::new::<pyo3::exceptions::PyTypeError, _>(format!(
            "Cannot divide {:?} / {:?}, type mismatch",
            a, b
        ))),
    }
}

fn eval_and(l: Literal, r: Literal) -> PyResult<Literal> {
    match (l.is_truthy(), r.is_truthy()) {
        (true, false) => Ok(r),
        (false, false) => Ok(l),
        (false, true) => Ok(l),
        (true, true) => Ok(r),
    }
}

fn eval_or(l: Literal, r: Literal) -> PyResult<Literal> {
    match (l.is_truthy(), r.is_truthy()) {
        (true, false) => Ok(l),
        (false, false) => Ok(r),
        (false, true) => Ok(r),
        (true, true) => Ok(l),
    }
}

fn literal_equals(a: &Literal, b: &Literal) -> bool {
    match (a, b) {
        (Literal::None(()), Literal::None(())) => true,
        (Literal::Bool(a), Literal::Bool(b)) => a == b,
        (Literal::Int(a), Literal::Int(b)) => a == b,
        (Literal::Str(a), Literal::Str(b)) => a == b,
        (Literal::Markup(a), Literal::Markup(b)) => a == b,

        (Literal::Str(a), Literal::Markup(b)) => &html_escape::encode_text(&a).to_string() == b,
        (Literal::Markup(a), Literal::Str(b)) => a == &html_escape::encode_text(&b).to_string(),

        (Literal::Uuid(a), Literal::Uuid(b)) => a == b,
        (Literal::List(a), Literal::List(b)) => {
            a.len() == b.len() && a.iter().zip(b).all(|(a, b)| literal_equals(a, b))
        }
        _ => false,
    }
}

fn raw_eval_in<'py>(py: Python<'py>, l: Literal, r: Literal) -> PyResult<bool> {
    let result = match (l, r) {
        // List membership
        (value, Literal::List(items)) => items.iter().any(|item| literal_equals(item, &value)),

        // Dict membership: check keys
        (Literal::Str(key), Literal::Dict(dict)) | (Literal::Markup(key), Literal::Dict(dict)) => {
            dict.contains_key(&LiteralKey::Str(key))
        }

        // String membership
        (Literal::Str(needle), Literal::Str(haystack))
        | (Literal::Markup(needle), Literal::Markup(haystack)) => haystack.contains(&needle),

        // PyObj
        (value, Literal::Object(obj)) => {
            if let Some(pyobj) = obj.clone().into_pyobject(py)?.get_item("obj")? {
                let res = pyobj.call_method1("__contains__", (value.into_pyobject(py)?,))?;
                res.extract::<bool>()?
            } else {
                false
            }
        }

        // Unsupported combinations
        (a, b) => {
            return Err(PyErr::new::<pyo3::exceptions::PyTypeError, _>(format!(
                "Cannot evaluate {:?} in {:?}, type mismatch",
                a, b
            )));
        }
    };

    Ok(result)
}

fn eval_in<'py>(py: Python<'py>, l: Literal, r: Literal) -> PyResult<Literal> {
    raw_eval_in(py, l, r).map(|b| Literal::Bool(b))
}

fn eval_not_in<'py>(py: Python<'py>, l: Literal, r: Literal) -> PyResult<Literal> {
    raw_eval_in(py, l, r).map(|b| Literal::Bool(!b))
}

fn eval_raw_eq(l: Literal, r: Literal, op: String) -> PyResult<bool> {
    match (l, r) {
        (Literal::Int(a), Literal::Int(b)) => Ok(a == b),
        (Literal::Int(a), Literal::Bool(b)) => Ok(a == b as isize),
        (Literal::Bool(a), Literal::Int(b)) => Ok(a as isize == b),
        (Literal::Bool(a), Literal::Bool(b)) => Ok(a == b),
        (Literal::Str(a), Literal::Str(b)) => Ok(a == b),
        (Literal::Markup(a), Literal::Markup(b)) => Ok(a == b),
        (Literal::Markup(a), Literal::Str(b)) => Ok(a == html_escape::encode_text(b.as_str())),
        (Literal::Str(a), Literal::Markup(b)) => Ok(html_escape::encode_text(a.as_str()) == b),
        (Literal::Uuid(a), Literal::Uuid(b)) => Ok(a == b),
        (Literal::None(()), Literal::None(())) => Ok(true),
        (Literal::None(()), _) => Ok(false),
        (_, Literal::None(())) => Ok(false),
        (a, b) => Err(PyErr::new::<pyo3::exceptions::PyTypeError, _>(format!(
            "Cannot compare {:?} {} {:?}, type mismatch",
            a, op, b
        ))),
    }
}

fn eval_eq(l: Literal, r: Literal) -> PyResult<Literal> {
    return eval_raw_eq(l, r, "==".to_string()).map(|b| Literal::Bool(b));
}

fn eval_neq(l: Literal, r: Literal) -> PyResult<Literal> {
    return eval_raw_eq(l, r, "!=".to_string()).map(|b| Literal::Bool(!b));
}

fn eval_raw_gt(l: Literal, r: Literal) -> PyResult<bool> {
    match (l, r) {
        (Literal::Int(a), Literal::Int(b)) => Ok(a > b),
        (Literal::Int(a), Literal::Bool(b)) => Ok(a > b as isize),
        (Literal::Bool(a), Literal::Int(b)) => Ok(a as isize > b),
        (Literal::Bool(a), Literal::Bool(b)) => Ok(a > b),
        (Literal::Str(a), Literal::Str(b)) => Ok(a > b),
        (a, b) => Err(PyErr::new::<pyo3::exceptions::PyTypeError, _>(format!(
            "Cannot compare {:?} > {:?}, type mismatch",
            a, b
        ))),
    }
}

fn eval_raw_lt(l: Literal, r: Literal) -> PyResult<bool> {
    match (l, r) {
        (Literal::Int(a), Literal::Int(b)) => Ok(a < b),
        (Literal::Int(a), Literal::Bool(b)) => Ok(a < b as isize),
        (Literal::Bool(a), Literal::Int(b)) => Ok((a as isize) < b),
        (Literal::Bool(a), Literal::Bool(b)) => Ok(a < b),
        (Literal::Str(a), Literal::Str(b)) => Ok(a < b),
        (a, b) => Err(PyErr::new::<pyo3::exceptions::PyTypeError, _>(format!(
            "Cannot compare {:?} < {:?}, type mismatch",
            a, b
        ))),
    }
}

fn eval_gt(l: Literal, r: Literal) -> PyResult<Literal> {
    return eval_raw_gt(l, r).map(|b| Literal::Bool(b));
}

fn eval_lt(l: Literal, r: Literal) -> PyResult<Literal> {
    return eval_raw_lt(l, r).map(|b| Literal::Bool(b));
}

fn eval_gte(l: Literal, r: Literal) -> PyResult<Literal> {
    return eval_raw_lt(l, r).map(|b| Literal::Bool(!b));
}

fn eval_lte(l: Literal, r: Literal) -> PyResult<Literal> {
    return eval_raw_gt(l, r).map(|b| Literal::Bool(!b));
}

fn pattern_matches(pattern: &ASTPattern, value: &Literal) -> bool {
    match pattern {
        ASTPattern::Wildcard => true,

        ASTPattern::Literal(expected) => literal_equals(expected, value),

        ASTPattern::Or(patterns) => patterns
            .iter()
            .any(|pattern| pattern_matches(pattern, value)),
    }
}

fn bind_pattern(
    py: Python<'_>,
    pattern: &ForPattern,
    value: Literal,
    context: &mut RenderContext,
) -> PyResult<()> {
    match pattern {
        ForPattern::Ident(ident) => {
            context.insert(LiteralKey::Str(ident.clone()), value);
        }
        ForPattern::Tuple(patterns) => {
            let values = match value.clone() {
                Literal::List(values) => values,
                Literal::Object(pyobj) => {
                    let mut values = Vec::new();
                    for item in pyobj.obj().bind(py).try_iter()? {
                        let value = Literal::downcast(py, item?)?;
                        values.push(value);
                    }
                    values
                }
                _ => return Err(PyTypeError::new_err("Cannot destructure non-list value")),
            };

            if patterns.len() != values.len() {
                return Err(PyTypeError::new_err(format!(
                    "Destructuring length mismatch : {} with values {:?}",
                    pattern, value
                )));
            }

            for (pattern, value) in patterns.iter().zip(values) {
                bind_pattern(py, pattern, value, context)?;
            }
        }
    }

    Ok(())
}

pub fn eval_ast<'py>(
    py: Python<'py>,
    ast: &'py AST,
    namespace: &XNamespace,
    context: &mut RenderContext,
) -> Result<Literal, PyErr> {
    match ast {
        AST::Literal(lit) => match lit {
            Literal::Str(s) => Ok(Literal::Markup(html_escape::encode_text(s).to_string())),
            _ => Ok(lit.clone()),
        },
        AST::Block(expressions) => {
            let mut result: Vec<Literal> = Vec::new();

            context.push(py, PyDict::new(py))?;
            for expression in expressions {
                result.push(eval_ast(py, expression, namespace, context)?);
            }
            context.pop();
            Ok(Literal::List(result))
        }
        AST::Unary { op, expr } => {
            let value = eval_ast(py, expr, namespace, context)?;
            match (op, value) {
                (UnaryOperator::Not, Literal::Bool(b)) => Ok(Literal::Bool(!b)),
                (UnaryOperator::Not, Literal::Int(i)) => Ok(Literal::Bool(i == 0)),
                (UnaryOperator::Not, Literal::Str(s))
                | (UnaryOperator::Not, Literal::Markup(s)) => Ok(Literal::Bool(s.len() == 0)),
                (UnaryOperator::Not, other) => Err(PyErr::new::<pyo3::exceptions::PyTypeError, _>(
                    format!("Cannot apply 'not' to {:?}", other),
                )),
            }
        }

        AST::Binary { left, op, right } => {
            let l = eval_ast(py, left, namespace, context)?;
            match op {
                Operator::And => {
                    if !l.is_truthy() {
                        return Ok(l);
                    }
                }
                Operator::Or => {
                    if l.is_truthy() {
                        return Ok(l);
                    }
                }
                _ => (),
            }
            let r = eval_ast(py, right, namespace, context)?;
            match op {
                Operator::Add => eval_add(l, r),
                Operator::Sub => eval_sub(l, r),
                Operator::Mul => eval_mul(l, r),
                Operator::Div => eval_div(l, r),
                Operator::And => eval_and(l, r),
                Operator::Or => eval_or(l, r),
                Operator::In => eval_in(py, l, r),
                Operator::NotIn => eval_not_in(py, l, r),
                Operator::Eq => eval_eq(l, r),
                Operator::Neq => eval_neq(l, r),
                Operator::Gt => eval_gt(l, r),
                Operator::Lt => eval_lt(l, r),
                Operator::Gte => eval_gte(l, r),
                Operator::Lte => eval_lte(l, r),
            }
        }

        AST::Variable(name) => {
            let val = context.get(&LiteralKey::Str(name.clone())).cloned();
            match val {
                Some(Literal::None(_)) => Ok(Literal::None(())),
                Some(Literal::Bool(v)) => Ok(Literal::Bool(v.clone())),
                Some(Literal::Int(v)) => Ok(Literal::Int(v.clone())),
                Some(Literal::Str(v)) => Ok(Literal::Str(v.clone())),
                Some(Literal::Markup(v)) => Ok(Literal::Markup(v.clone())),
                Some(Literal::Callable(v)) => Ok(Literal::Callable(v.clone())),
                Some(Literal::BuiltinCallable(v)) => Ok(Literal::BuiltinCallable(v.clone())),
                Some(Literal::Uuid(v)) => Ok(Literal::Uuid(v.clone())),
                Some(Literal::List(v)) => Ok(Literal::List(v.clone())),
                Some(Literal::Dict(v)) => Ok(Literal::Dict(v.clone())),
                Some(Literal::Object(v)) => Ok(Literal::Object(v.clone())),
                Some(Literal::XNode(ref node)) => {
                    debug!("Rendering node from expression with context {:?}", context);
                    let resp = namespace.render_node(py, node, context);
                    resp.map(|markup| Literal::Markup(markup))
                }
                None => {
                    let function = namespace.get_function(py, name).or_else(|| {
                        let builtins = context.get_ns(py, "builtins").ok()?;
                        let builtins = builtins.borrow(py);
                        builtins.get_function(py, name)
                    });

                    if function.is_some() {
                        Ok(Literal::Callable(name.clone()))
                    } else {
                        Err(PyErr::new::<pyo3::exceptions::PyUnboundLocalError, _>(
                            format!("{:?} is undefined", name),
                        ))
                    }
                }
            }
        }
        AST::FieldAccess(obj, field) => {
            let base = eval_ast(py, &obj, &namespace, context)?;
            match base {
                Literal::Dict(map) => {
                    match field.as_str() {
                        "items" => {
                            return Ok(Literal::BuiltinCallable(BuiltinCallable::DictItems(map)));
                        }
                        "keys" => {
                            return Ok(Literal::BuiltinCallable(BuiltinCallable::DictKeys(map)));
                        }
                        "values" => {
                            return Ok(Literal::BuiltinCallable(BuiltinCallable::DictValues(map)));
                        }
                        _ => {
                            // no integer cannot be a field name here
                            if let Some(val) = map.get(&LiteralKey::Str(field.clone())) {
                                return Ok(val.clone());
                            }
                            if let Some(val) = map.get(&LiteralKey::Uuid(field.clone())) {
                                return Ok(val.clone());
                            }
                        }
                    }
                    Err(PyErr::new::<pyo3::exceptions::PyKeyError, _>(format!(
                        "Field '{}' not found in {:?}",
                        field, map
                    )))
                }
                Literal::Object(o) => {
                    // only string here. maybe callable
                    let item = o.obj().getattr(py, field)?.into_bound(py);

                    Literal::downcast(py, item)
                }
                _ => {
                    let item = base.into_py(py).getattr(field)?;
                    Literal::downcast(py, item)
                }
            }
        }

        AST::IndexAccess(obj, index) => {
            // obj[index]
            let base = eval_ast(py, obj, namespace, context)?;
            let key = eval_ast(py, index, namespace, context)?;
            match base {
                Literal::Dict(map) => {
                    let value = map
                        .get(&LiteralKey::try_from(key.clone())?)
                        .ok_or_else(|| PyKeyError::new_err(format!("{:?}", key)))?;
                    Ok(value.clone())
                }
                Literal::List(lst) => match key {
                    Literal::Int(idx) => {
                        let real_index = if idx >= 0 {
                            idx as isize
                        } else {
                            (lst.len() as isize + idx) as isize
                        };
                        if real_index < 0 {
                            Err(PyIndexError::new_err(format!(
                                "Negative index out of range {}",
                                idx
                            )))
                        } else {
                            let value = lst.get(real_index as usize).ok_or_else(|| {
                                PyIndexError::new_err(format!("Index out of range {}", idx))
                            })?;
                            Ok(value.clone())
                        }
                    }
                    _ => Err(PyTypeError::new_err(format!("{:?}", key))),
                },
                Literal::Object(o) => {
                    let item = match key {
                        Literal::Int(idx) => {
                            // FIXME, add len call here for negatif index
                            o.obj().into_pyobject(py).unwrap().call_method(
                                "__getitem__",
                                (idx,),
                                None,
                            )
                        }
                        _ => Err(PyTypeError::new_err(format!("Index access{:?}", key))),
                    }?;
                    Literal::downcast(py, item)
                }
                _ => Err(PyErr::new::<PyTypeError, _>(format!(
                    "Cannot access index '{:?}' on non-object",
                    base
                ))),
            }
        }

        AST::CallAccess { left, args, kwargs } => {
            // left(*args, **kwargs)
            let base = eval_ast(py, left, namespace, context)?;

            let lit_args = args
                .iter()
                .map(|arg| eval_ast(py, arg, namespace, context))
                .collect::<Result<Vec<_>, _>>()?;

            let lit_kwargs = kwargs
                .iter()
                .map(|(name, arg)| Ok((name.clone(), eval_ast(py, arg, namespace, context)?)))
                .collect::<Result<HashMap<String, Literal>, PyErr>>()?;
            let py_args = PyTuple::new(py, lit_args.iter().map(|v| v.into_py(py)))?;
            let py_kwargs = PyDict::new(py);
            for (k, v) in lit_kwargs {
                py_kwargs.set_item(k, v.into_py(py))?;
            }
            match base {
                Literal::Callable(ident) => {
                    let res = namespace.call(py, ident.as_str(), &py_args, &py_kwargs, context)?;
                    Literal::downcast(py, res)
                }
                Literal::BuiltinCallable(callable) => {
                    if !args.is_empty() || !kwargs.is_empty() {
                        return Err(PyTypeError::new_err(
                            "Dictionary methods do not accept arguments",
                        ));
                    }
                    match callable {
                        BuiltinCallable::DictItems(map) => Ok(Literal::List(
                            map.into_iter()
                                .map(|(k, v)| Literal::List(vec![k.try_into().unwrap(), v]))
                                .collect(),
                        )),
                        BuiltinCallable::DictKeys(map) => Ok(Literal::List(
                            map.into_iter()
                                .map(|(k, _)| k.try_into().unwrap())
                                .collect(),
                        )),
                        BuiltinCallable::DictValues(map) => {
                            Ok(Literal::List(map.into_values().collect()))
                        }
                    }
                }
                Literal::Object(o) => Python::attach(|py| {
                    let res = o.obj().call(py, py_args, Some(&py_kwargs))?;
                    Literal::downcast(py, res.into_bound(py))
                }),
                _ => Err(PyAttributeError::new_err(format!(
                    "{:?} is not callable",
                    base
                ))),
            }
        }

        AST::IfStatement {
            condition,
            then_branch,
            else_branch,
        } => {
            let is_then = eval_ast(py, condition, namespace, context)?;
            if is_then.is_truthy() {
                eval_ast(py, then_branch, namespace, context)
            } else {
                if let Some(else_) = else_branch {
                    eval_ast(py, else_, namespace, context)
                } else {
                    Ok(Literal::Str("".to_string()))
                }
            }
        }

        AST::MatchStatement { value, arms } => {
            let value = eval_ast(py, value, namespace, context)?;

            for arm in arms {
                if pattern_matches(&arm.pattern, &value) {
                    return eval_ast(py, &arm.body, namespace, context);
                }
            }

            Err(PyErr::new::<pyo3::exceptions::PyValueError, _>(
                "No matching pattern in match statement",
            ))
        }

        AST::ForStatement {
            pattern,
            iterable,
            body,
        } => {
            let iter_lit = eval_ast(py, iterable, namespace, context)?;
            let mut res = String::new();

            let mut eval_item = |value: Literal| -> PyResult<()> {
                bind_pattern(py, pattern, value, context)?;

                let item = eval_ast(py, body, namespace, context)?;
                res.push_str(item.to_html(py, namespace, context)?.as_str());

                context.pop();
                Ok(())
            };

            match iter_lit {
                Literal::List(iter) => {
                    for value in iter {
                        eval_item(value)?;
                    }
                }
                Literal::Dict(hashmap) => {
                    for key in hashmap.keys() {
                        eval_item(key.clone().try_into()?)?;
                    }
                }
                Literal::Object(pyobj) => {
                    for item in pyobj.obj().bind(py).try_iter()? {
                        let value = Literal::downcast(py, item?)?;
                        eval_item(value)?;
                    }
                }
                _ => {
                    return Err(PyTypeError::new_err(format!(
                        "{} {:?} is not iterable",
                        pattern, iter_lit
                    )));
                }
            }

            Ok(Literal::Markup(res))
        }

        AST::LetStatement { ident, expr } => {
            let value = eval_ast(py, expr, namespace, context)?;
            context.insert_current(LiteralKey::Str(ident.clone()), value);
            Ok(Literal::Str("".to_string()))
        }
    }
}

pub fn eval_expression<'py>(
    py: Python<'py>,
    expression: &str,
    namespace: &XNamespace,
    context: &mut RenderContext,
) -> Result<Literal, PyErr> {
    info!(
        "Evaluating expression {}...",
        &expression[..min(expression.len(), 24)]
    );
    let token = tokenize(expression)?;
    match token {
        ExpressionToken::Noop => Ok(Literal::Str("".to_string())),
        _ => {
            let ast = parse(&[token], 0)?;
            eval_ast(py, &ast, namespace, context)
        }
    }
}
