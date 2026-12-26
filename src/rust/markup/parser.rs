use std::cmp::min;
use std::collections::HashMap;

use pyo3::prelude::*;

use pest::Parser;
use pest::iterators::{Pair, Pairs};
use pest_derive::Parser;

use crate::markup::document::{XDocument, XImport, XImportItem};
use crate::markup::tokens::{
    XComment, XDocType, XElement, XExpression, XFragment, XNSElement, XNode, XScriptElement, XText,
};

#[derive(Parser)]
#[grammar = "rust/markup/grammar.pest"]
pub struct XParser;

fn parse_nodes(pairs: Pairs<Rule>) -> Vec<XNode> {
    let mut result = Vec::new();

    for pair in pairs {
        if let Some(node) = parse_node(pair) {
            result.push(node);
        }
    }
    return result;
}

fn parse_node(pair: Pair<Rule>) -> Option<XNode> {
    match pair.as_rule() {
        Rule::normal_element => {
            debug!("Pushing normal_element");
            let mut inner = pair.into_inner();
            let open_tag = inner.next().unwrap();
            match parse_open_tag(open_tag) {
                OpenTag::Element(name, attrs) => {
                    match name.as_str() {
                        "script" | "style" => {
                            let body = inner.as_str();
                            Some(XNode::ScriptElement(XScriptElement::new(
                                name,
                                attrs,
                                body.to_string(),
                            )))
                        }
                        _ => {
                            let mut children = parse_nodes(inner);
                            // we make the distinctions between self closing element
                            // and normal element from the user input, we must ensure that
                            // the normal element are still rendered as normal element since
                            // it is a user choice.
                            if children.len() == 0 {
                                children.push(XNode::Text(XText::new("".to_string())));
                            }

                            Some(XNode::Element(XElement::new(name, attrs, children)))
                        }
                    }
                }
                OpenTag::NSElement(ns, name, attrs) => {
                    let mut children = parse_nodes(inner);
                    // we make the distinctions between self closing element
                    // and normal element from the user input, we must ensure that
                    // the normal element are still rendered as normal element since
                    // it is a user choice.
                    if children.len() == 0 {
                        children.push(XNode::Text(XText::new("".to_string())));
                    }
                    Some(XNode::NSElement(XNSElement::new(ns, name, attrs, children)))
                }
            }
        }
        Rule::fragment => {
            debug!("Pushing fragment");
            let inner = pair.into_inner();
            let children = parse_nodes(inner);
            Some(XNode::Fragment(XFragment::new(children)))
        }
        Rule::self_closing_element => {
            debug!("Pushing self_closing_element");
            match parse_open_tag(pair) {
                OpenTag::Element(name, attrs) => {
                    Some(XNode::Element(XElement::new(name, attrs, Vec::new())))
                }
                OpenTag::NSElement(ns, name, attrs) => Some(XNode::NSElement(XNSElement::new(
                    ns,
                    name,
                    attrs,
                    Vec::new(),
                ))),
            }
        }
        Rule::doctype => {
            debug!("Pushing doctype");
            let content = pair.as_str();
            Some(XNode::DocType(XDocType::new(content.to_string())))
        }
        Rule::comment => {
            debug!("Pushing comment");
            let content = pair.as_str();
            let trimmed = content.trim_start_matches("<!--").trim_end_matches("-->");
            Some(XNode::Comment(XComment::new(trimmed.to_string())))
        }
        Rule::expression => {
            debug!("Pushing expression");
            let content = pair.as_str();
            Some(XNode::Expression(XExpression::new(
                content[1..content.len() - 1].to_string(),
            )))
        }
        Rule::text => {
            debug!("Pushing text");
            let text = pair.as_str();
            if text.trim().len() > 0 {
                Some(XNode::Text(XText::new(text.to_string())))
            } else {
                None
            }
        }
        _ => {
            debug!("No rule defined for {:?}", pair.as_rule());
            None
        }
    }
}

enum OpenTag {
    Element(String, HashMap<String, XNode>),
    NSElement(String, String, HashMap<String, XNode>),
}
fn parse_open_tag(pair: Pair<Rule>) -> OpenTag {
    let mut inner = pair.into_inner();
    let name = inner.next().unwrap().as_str().to_string();

    let mut attrs = HashMap::new();
    for attr in inner {
        if attr.as_rule() == Rule::attribute {
            let mut parts = attr.into_inner();
            let key = parts.next().unwrap().as_str().to_string();
            if let Some(value_pair) = parts.next() {
                let value = value_pair.as_str();
                if value.starts_with('{') {
                    attrs.insert(
                        key,
                        XNode::Expression(XExpression::new(value[1..value.len() - 1].to_string())),
                    );
                } else {
                    attrs.insert(
                        key,
                        XNode::Text(XText::new(value[1..value.len() - 1].to_string())),
                    );
                }
            } else {
                attrs.insert(key, XNode::Expression(XExpression::new("true".to_string())));
            }
        }
    }

    if name.contains(':') {
        let parts: Vec<&str> = name.split(':').collect();
        OpenTag::NSElement(parts[0].to_string(), parts[1].to_string(), attrs)
    } else {
        OpenTag::Element(name, attrs)
    }
}

fn parse_import(pair: Pair<Rule>) -> XImport {
    let mut namespace = String::new();
    let mut components = Vec::new();

    for inner in pair.into_inner() {
        match inner.as_rule() {
            Rule::import_namespace => {
                namespace = inner.as_str().to_string();
            }
            Rule::import_list => {
                components = inner
                    .into_inner()
                    .filter(|p| p.as_rule() == Rule::import_item)
                    .map(parse_import_item)
                    .collect();
            }
            _ => {}
        }
    }

    XImport {
        namespace,
        components,
    }
}

fn parse_import_item(pair: Pair<Rule>) -> XImportItem {
    let mut inner = pair.into_inner();

    let name = inner
        .next()
        .expect("Expected import name")
        .as_str()
        .to_string();

    let alias = inner.next().map(|p| p.as_str().to_string());

    XImportItem { name, alias }
}

#[pyfunction]
pub fn parse_document(raw: &str) -> PyResult<XDocument> {
    let raw = raw.trim();

    info!("Parsing document {}...", &raw[..min(raw.len(), 24)]);
    debug!("{}", raw);

    let mut pairs = XParser::parse(Rule::document, raw)
        .map_err(|e| pyo3::exceptions::PyValueError::new_err(format!("Invalid Markup: {}", e)))?;

    let pair = pairs
        .next()
        .ok_or_else(|| pyo3::exceptions::PyValueError::new_err("Expected a document"))?;

    let mut imports = Vec::new();
    let mut root = None;

    for pair in pair.into_inner() {
        match pair.as_rule() {
            Rule::import => {
                imports.push(parse_import(pair));
            }
            Rule::fragment | Rule::self_closing_element | Rule::normal_element => {
                root = parse_node(pair);
            }
            _ => unreachable!("Unexpected rule: {:?}", pair.as_rule()),
        }
    }

    let root = root.ok_or_else(|| {
        pyo3::exceptions::PyValueError::new_err(
            "Expected one node, use <></> to represent an empty node",
        )
    })?;

    let document = XDocument { imports, root };

    debug!("Document parsed {:?}", document);

    Ok(document)
}
