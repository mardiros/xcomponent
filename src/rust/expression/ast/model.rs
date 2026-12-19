use crate::context::Literal;
use crate::expression::tokens::{ForPattern, Operator, UnaryOperator};
use std::collections::HashMap;

#[derive(Debug, Clone)]
pub struct ASTMatchArm {
    pub pattern: ASTPattern,
    pub body: Box<AST>,
}

#[derive(Debug, Clone)]
pub enum ASTPattern {
    Wildcard,
    Literal(Literal),
    Or(Vec<ASTPattern>),
}

#[derive(Debug, Clone)]
pub enum AST {
    Variable(String),
    Literal(Literal),
    Block(Vec<AST>),
    Unary {
        op: UnaryOperator,
        expr: Box<AST>,
    },
    Binary {
        left: Box<AST>,
        op: Operator,
        right: Box<AST>,
    },
    FieldAccess(Box<AST>, String),
    IndexAccess(Box<AST>, Box<AST>),
    CallAccess {
        left: Box<AST>,
        args: Vec<AST>,
        kwargs: HashMap<String, AST>,
    },
    IfStatement {
        condition: Box<AST>,
        then_branch: Box<AST>,
        else_branch: Option<Box<AST>>,
    },
    MatchStatement {
        value: Box<AST>,
        arms: Vec<ASTMatchArm>,
    },
    ForStatement {
        pattern: ForPattern,
        iterable: Box<AST>,
        body: Box<AST>,
    },
    LetStatement {
        ident: String,
        expr: Box<AST>,
    },
}
