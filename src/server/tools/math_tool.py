import ast
import json
import math
import operator


# Supported arithmetic operators
OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


# Supported mathematical functions
FUNCTIONS = {
    "sqrt": math.sqrt,
    "abs": abs,
    "round": round,
    "ceil": math.ceil,
    "floor": math.floor,
    "log": math.log,
    "log10": math.log10,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
}


# Supported mathematical constants
CONSTANTS = {
    "pi": math.pi,
    "e": math.e,
}


def evaluate_node(node: ast.AST):
    """Recursively evaluate an approved AST node."""

    if isinstance(node, ast.Expression):
        return evaluate_node(node.body)

    if isinstance(node, ast.Constant):
        if type(node.value) in (int, float):
            return node.value

        raise ValueError("Only numeric constants are allowed.")

    if isinstance(node, ast.BinOp):
        operation = OPERATORS.get(type(node.op))

        if operation is None:
            raise ValueError("Unsupported arithmetic operator.")

        left = evaluate_node(node.left)
        right = evaluate_node(node.right)

        return operation(left, right)

    if isinstance(node, ast.UnaryOp):
        operation = OPERATORS.get(type(node.op))

        if operation is None:
            raise ValueError("Unsupported unary operator.")

        return operation(evaluate_node(node.operand))

    if isinstance(node, ast.Name):
        if node.id in CONSTANTS:
            return CONSTANTS[node.id]

        raise ValueError("Unsupported constant.")

    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name):
            raise ValueError("Unsupported function call.")

        function = FUNCTIONS.get(node.func.id)

        if function is None:
            raise ValueError("Function is not permitted.")

        if node.keywords:
            raise ValueError("Keyword arguments are not permitted.")

        arguments = [
            evaluate_node(arg) for arg in node.args
        ]

        return function(*arguments)

    raise ValueError("Unsupported expression.")


async def calculate_expression(expression: str) -> str:
    """Safely evaluate a mathematical expression.

    Supports arithmetic, parentheses, mathematical
    constants, and approved mathematical functions.

    Args:
        expression: A mathematical expression,
                    such as "5000 * 0.035".

    Returns:
        A JSON string containing the result or an error.
    """

    try:
        tree = ast.parse(expression, mode="eval")
        result = evaluate_node(tree)

        return json.dumps({
            "success": True,
            "expression": expression,
            "result": result
        })

    except (
        SyntaxError,
        ValueError,
        TypeError,
        ZeroDivisionError,
        OverflowError,
        RecursionError,
    ):
        return json.dumps({
            "success": False,
            "error": "Invalid or unsupported mathematical expression."
        })