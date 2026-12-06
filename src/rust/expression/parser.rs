use std::collections::HashMap;

use pest::Parser;
use pest::iterators::Pair;
use pest_derive::Parser;
use pyo3::PyErr;
use pyo3::exceptions::PySyntaxError;

use crate::expression::tokens::{ExpressionToken, MatchArm, Pattern};
use crate::markup::parser::parse_markup;

use super::tokens::{PostfixOp, UnaryOperator};

#[derive(Parser)]
#[grammar = "rust/expression/grammar.pest"]
pub struct ExpressionParser;

fn parse_pattern(pair: Pair<Rule>) -> Result<Pattern, String> {
    match pair.as_rule() {
        Rule::pattern => {
            let patterns = pair
                .into_inner()
                .map(parse_pattern)
                .collect::<Result<Vec<_>, _>>()?;

            if patterns.len() == 1 {
                Ok(patterns.into_iter().next().unwrap())
            } else {
                Ok(Pattern::Or(patterns))
            }
        }

        Rule::primary_pattern => {
            let inner = pair.into_inner().next().unwrap();

            match inner.as_rule() {
                Rule::integer => {
                    let value: isize = inner.as_str().parse().unwrap();
                    Ok(Pattern::Integer(value))
                }
                Rule::boolean => {
                    let value: bool = inner.as_str().parse().unwrap();
                    Ok(Pattern::Boolean(value))
                }
                Rule::normal_string => {
                    let value = inner.as_str();
                    let vstr = value[1..value.len() - 1].to_string();
                    Ok(Pattern::String(vstr))
                }

                Rule::wildcard_pattern => Ok(Pattern::Wildcard),

                rule => Err(format!("Unexpected pattern: {:?}", rule)),
            }
        }

        rule => Err(format!("Unexpected pattern rule: {:?}", rule)),
    }
}

fn parse_match_arm(pair: Pair<Rule>) -> Result<MatchArm, String> {
    let mut inner = pair.into_inner();

    let pattern = parse_pattern(inner.next().unwrap())?;
    let body = inner.next().unwrap();

    let body = match body.as_rule() {
        Rule::component | Rule::block_expression => parse_expression_token(body)?,

        rule => return Err(format!("Unexpected match arm body: {:?}", rule)),
    };

    Ok(MatchArm { pattern, body })
}

fn parse_expression_token(pair: Pair<Rule>) -> Result<ExpressionToken, String> {
    match pair.as_rule() {
        Rule::expression => parse_expression_token(pair.into_inner().next().unwrap()),
        Rule::block_expression => {
            let expressions = pair
                .into_inner()
                .filter(|pair| pair.as_rule() == Rule::expression)
                .map(parse_expression_token)
                .collect::<Result<Vec<_>, _>>()?;

            Ok(ExpressionToken::BlockExpression(expressions))
        }
        Rule::field => {
            let inner = pair.into_inner().next().unwrap();
            let postfix = inner.as_str();
            Ok(ExpressionToken::PostfixOp(PostfixOp::Field(
                postfix.to_string(),
            )))
        }
        Rule::index => {
            let mut inner = pair.into_inner();
            let postfix = parse_expression_token(inner.next().unwrap())?;
            Ok(ExpressionToken::PostfixOp(PostfixOp::Index(Box::new(
                postfix,
            ))))
        }
        Rule::call => {
            let inner = pair.into_inner();
            let mut args = Vec::new();
            let mut kwargs = HashMap::new();
            for arg in inner {
                match arg.as_rule() {
                    Rule::kw_arg => {
                        let mut kw_inner = arg.into_inner();
                        let key = kw_inner.next().unwrap().as_str().to_string();
                        let value = parse_expression_token(kw_inner.next().unwrap())?;
                        kwargs.insert(key, value);
                    }
                    Rule::pos_arg => {
                        let arg_inner = arg.into_inner().next().unwrap();
                        let value = parse_expression_token(arg_inner)?;
                        args.push(value);
                    }
                    _ => return Err(format!("Unexpected rule in call: {:?}", arg.as_rule()).into()),
                }
            }

            Ok(ExpressionToken::PostfixOp(PostfixOp::Call { args, kwargs }))
        }
        Rule::binary_expression => {
            let mut inner = pair.into_inner();
            let mut tokens = Vec::new();

            while let Some(p) = inner.next() {
                tokens.push(parse_expression_token(p)?);
            }
            Ok(ExpressionToken::BinaryExpression(tokens))
        }
        Rule::unary_expression => {
            let mut inner = pair.into_inner();

            // Since the rule is: "not" ~ binary_expression
            // We don't need to parse the "not" token explicitly; it's implicit in the rule
            let expr = parse_expression_token(inner.next().unwrap())?;

            Ok(ExpressionToken::UnaryExpression {
                op: UnaryOperator::Not,
                expr: Box::new(expr),
            })
        }
        Rule::if_expression => {
            let mut inner = pair.into_inner();

            let condition_pair = inner.next().unwrap(); // expression
            let then_pair = inner.next().unwrap(); // block_expression

            let condition = Box::new(parse_expression_token(condition_pair)?);

            let then_branch = match then_pair.as_rule() {
                Rule::component => Box::new(parse_expression_token(then_pair)?),
                Rule::block_expression => Box::new(parse_expression_token(
                    then_pair.into_inner().next().unwrap(),
                )?),
                rule => return Err(format!("Unexpected then body: {:?}", rule)),
            };

            // let then_branch = Box::new(parse_expression_token(
            //     then_pair.into_inner().next().unwrap(),
            // )?);
            let else_branch = if let Some(else_block) = inner.next() {
                Some(match else_block.as_rule() {
                    Rule::component => Box::new(parse_expression_token(else_block)?),
                    Rule::block_expression => Box::new(parse_expression_token(
                        else_block.into_inner().next().unwrap(),
                    )?),
                    rule => return Err(format!("Unexpected then body: {:?}", rule)),
                })
            } else {
                None
            };

            Ok(ExpressionToken::IfExpression {
                condition,
                then_branch,
                else_branch,
            })
        }
        Rule::for_expression => {
            let mut inner = pair.into_inner();
            let ident = inner.next().unwrap().as_str().to_string();

            let iterable_expr = inner.next().unwrap();
            let iterable = Box::new(parse_expression_token(iterable_expr)?);

            let body_pair = inner.next().unwrap(); // block
            let body = match body_pair.as_rule() {
                Rule::component => Box::new(parse_expression_token(body_pair)?),
                Rule::block_expression => Box::new(parse_expression_token(
                    body_pair.into_inner().next().unwrap(),
                )?),
                rule => return Err(format!("Unexpected then body: {:?}", rule)),
            };

            Ok(ExpressionToken::ForExpression {
                ident,
                iterable,
                body,
            })
        }

        Rule::match_expression => {
            let mut inner = pair.into_inner();

            let value = parse_expression_token(inner.next().unwrap())?;
            let arms = inner.map(parse_match_arm).collect::<Result<Vec<_>, _>>()?;

            Ok(ExpressionToken::MatchExpression {
                value: Box::new(value),
                arms,
            })
        }

        Rule::let_expression => {
            let mut inner = pair.into_inner();
            let ident = inner.next().unwrap().as_str().to_string();
            let expr_expr = inner.next().unwrap();
            let expr = Box::new(parse_expression_token(expr_expr)?);

            Ok(ExpressionToken::LetExpression { ident, expr })
        }
        Rule::ident => {
            let content = pair.as_str();
            debug!("Pushing ident {}", content);
            Ok(ExpressionToken::Ident(content.to_string()))
        }
        Rule::operator => {
            let op = pair.as_str();
            debug!("Pushing operator {}", op);
            Ok(ExpressionToken::Operator(op.parse().unwrap()))
        }
        Rule::integer => {
            let value: isize = pair.as_str().parse().unwrap();
            debug!("Pushing integer {}", value);
            Ok(ExpressionToken::Integer(value))
        }
        Rule::boolean => {
            let value: bool = pair.as_str().parse().unwrap();
            debug!("Pushing boolean {}", value);
            Ok(ExpressionToken::Boolean(value))
        }
        Rule::dedent_string => {
            let value = pair.as_str();
            let mut vstr = value[3..value.len() - 3].to_string();
            if vstr.starts_with('\n') {
                let lines: Vec<&str> = vstr[1..].split('\n').collect();
                if !lines.is_empty() {
                    // Find the minimum leading whitespace from non-empty lines
                    let min_lpad = lines
                        .iter()
                        .filter(|line| !line.trim().is_empty())
                        .map(|line| line.chars().take_while(|c| c.is_whitespace()).count())
                        .min()
                        .unwrap_or(0);

                    // Dedent all lines by min_lpad
                    let dedented_lines: Vec<String> = lines
                        .iter()
                        .map(|line| {
                            if line.chars().take_while(|c| c.is_whitespace()).count() >= min_lpad {
                                line[min_lpad..].to_string()
                            } else {
                                line.to_string()
                            }
                        })
                        .collect();
                    vstr = dedented_lines.join("\n");
                }
            }

            debug!("Pushing dedent string {}", vstr);
            Ok(ExpressionToken::String(vstr))
        }
        Rule::normal_string => {
            let value = pair.as_str();
            let vstr = value[1..value.len() - 1].to_string();
            debug!("Pushing string {}", vstr);
            Ok(ExpressionToken::String(vstr))
        }
        Rule::component => {
            debug!("Pushing component");
            let raw = pair.as_str();
            debug!("Pushing component {}", raw);
            parse_markup(raw)
                .map(|n| ExpressionToken::XNode(n))
                .map_err(|e| format!("Syntax error: {}", e))
        }
        Rule::comment => {
            debug!("Ignoring comment");
            Ok(ExpressionToken::Noop)
        }
        _ => {
            warn!("No rule defined for {:?}", pair.as_rule());
            Ok(ExpressionToken::Noop)
        }
    }
}

pub(crate) fn tokenize(raw: &str) -> Result<ExpressionToken, PyErr> {
    let pairs = ExpressionParser::parse(Rule::expression_sequence, raw.trim())
        .map_err(|e| PySyntaxError::new_err(format!("{}", e)))?;

    let expressions: Vec<ExpressionToken> = pairs
        .map(|pair| parse_expression_token(pair).map_err(|e| PySyntaxError::new_err(e)))
        .collect::<Result<Vec<_>, _>>()?;

    if expressions.len() == 1 {
        Ok(expressions.into_iter().next().unwrap())
    } else {
        Ok(ExpressionToken::BlockExpression(expressions))
    }
}
