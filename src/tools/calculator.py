from __future__ import annotations

import ast
import hashlib
import math
import operator


_BINARY_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
}

_UNARY_OPS = {
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

_NAMES = {
    "pi": math.pi,
    "e": math.e,
}

_FUNCS = {
    "sqrt": math.sqrt,
    "abs": abs,
    "round": round,
    "floor": math.floor,
    "ceil": math.ceil,
}


def arguments_hash(expression: str) -> str:
    return "sha256:" + hashlib.sha256(expression.encode("utf-8")).hexdigest()


def _eval_node(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.Name) and node.id in _NAMES:
        return float(_NAMES[node.id])
    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPS:
        return float(_BINARY_OPS[type(node.op)](_eval_node(node.left), _eval_node(node.right)))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
        return float(_UNARY_OPS[type(node.op)](_eval_node(node.operand)))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _FUNCS:
        args = [_eval_node(arg) for arg in node.args]
        return float(_FUNCS[node.func.id](*args))
    raise ValueError(f"Unsupported expression node: {type(node).__name__}")


def calculate(expression: str) -> float:
    tree = ast.parse(expression.strip(), mode="eval")
    return _eval_node(tree.body)

