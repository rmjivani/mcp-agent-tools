import ast
import json
import math
import operator


# Security and resource limits
MAX_EXPRESSION_LENGTH = 500
MAX_AST_NODES = 100
MAX_AST_DEPTH = 25
MAX_EXPONENT = 100
MAX_INTEGER_BITS = 1024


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


def validate_number(value):
    """Reject unsupported or excessively large numeric values."""

    if type(value) not in (int, float):
        raise ValueError("Only real numeric values are permitted.")

    if isinstance(value, int):
        if value.bit_length() > MAX_INTEGER_BITS:
            raise ValueError("Integer size limit exceeded.")

    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("Non-finite numbers are not permitted.")

    return value


def validate_ast(tree: ast.AST) -> None:
    """Enforce AST complexity and depth limits."""

    node_count = 0
    stack = [(tree, 1)]

    while stack:
        node, depth = stack.pop()
        node_count += 1

        if node_count > MAX_AST_NODES:
            raise ValueError("Expression complexity limit exceeded.")

        if depth > MAX_AST_DEPTH:
            raise ValueError("Expression depth limit exceeded.")

        for child in ast.iter_child_nodes(node):
            stack.append((child, depth + 1))


def evaluate_node(node: ast.AST):
    """Recursively evaluate an approved AST node."""

    if isinstance(node, ast.Expression):
        return evaluate_node(node.body)

    if isinstance(node, ast.Constant):
        return validate_number(node.value)

    if isinstance(node, ast.BinOp):
        operation = OPERATORS.get(type(node.op))

        if operation is None:
            raise ValueError("Unsupported arithmetic operator.")

        left = evaluate_node(node.left)
        right = evaluate_node(node.right)

        if isinstance(node.op, ast.Pow):
            if abs(right) > MAX_EXPONENT:
                raise ValueError("Exponent limit exceeded.")

            if (
                isinstance(left, int)
                and isinstance(right, int)
                and right > 0
                and abs(left) > 1
                and (left.bit_length() - 1) * right
                >= MAX_INTEGER_BITS
            ):
                raise ValueError("Power result size limit exceeded.")

        return validate_number(operation(left, right))

    if isinstance(node, ast.UnaryOp):
        operation = OPERATORS.get(type(node.op))

        if operation is None:
            raise ValueError("Unsupported unary operator.")

        return validate_number(
            operation(evaluate_node(node.operand))
        )

    if isinstance(node, ast.Name):
        if node.id in CONSTANTS:
            return validate_number(CONSTANTS[node.id])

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

        return validate_number(function(*arguments))

    raise ValueError("Unsupported expression.")


async def calculate_expression(expression: str) -> str:
    """Safely evaluate a bounded mathematical expression.

    Supports arithmetic, parentheses, mathematical
    constants, and approved mathematical functions.

    Args:
        expression: A mathematical expression,
            such as "5000 * 0.035".

    Returns:
        A JSON string containing the result or an error.
    """

    try:
        expression = expression.strip()

        if not expression:
            raise ValueError("Expression cannot be empty.")

        if len(expression) > MAX_EXPRESSION_LENGTH:
            raise ValueError("Expression length limit exceeded.")

        tree = ast.parse(expression, mode="eval")

        validate_ast(tree)

        result = validate_number(evaluate_node(tree))

        return json.dumps({
            "success": True,
            "expression": expression,
            "result": result,
        }, allow_nan=False)

    except ValueError as exc:
        return json.dumps({
            "success": False,
            "error": str(exc),
        })

    except (
        SyntaxError,
        TypeError,
        ZeroDivisionError,
        OverflowError,
        RecursionError,
    ):
        return json.dumps({
            "success": False,
            "error": "Invalid or unsupported mathematical expression.",
        })
