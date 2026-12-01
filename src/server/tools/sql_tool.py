
import json
import sqlite3
import time
from pathlib import Path

import aiosqlite
import sqlglot
from sqlglot import exp


DB_PATH = (
    Path(__file__).resolve().parents[3]
    / "data"
    / "enterprise_ops.db"
)

ALLOWED_TABLES = {
    "customers",
    "products",
    "orders",
    "inventory",
}

ALLOWED_FUNCTIONS = {
    "count", "sum", "avg", "min", "max",
    "round", "abs", "coalesce", "lower",
    "upper", "length", "trim", "like",
    "ifnull", "nullif",
}

MAX_ROWS = 100
MAX_QUERY_LENGTH = 5000
QUERY_TIMEOUT_SECONDS = 3


def error_response(message: str) -> str:
    return json.dumps({
        "success": False,
        "error": message,
    })


def validate_query(query: str) -> None:
    """Validate untrusted SQL using its parsed AST."""

    if not query or len(query) > MAX_QUERY_LENGTH:
        raise ValueError("Invalid SQL query length.")

    try:
        statements = sqlglot.parse(query, read="sqlite")
    except sqlglot.errors.SqlglotError:
        raise ValueError("Invalid SQL syntax.") from None

    if len(statements) != 1:
        raise ValueError(
            "Exactly one SQL statement is permitted."
        )

    statement = statements[0]

    if not isinstance(statement, exp.Select):
        raise ValueError("Only SELECT queries are permitted.")

    prohibited_nodes = (
        exp.Insert,
        exp.Update,
        exp.Delete,
        exp.Create,
        exp.Drop,
        exp.Alter,
        exp.Command,
    )

    for node in statement.walk():
        if isinstance(node, prohibited_nodes):
            raise ValueError(
                "Prohibited SQL operation."
            )

    for table in statement.find_all(exp.Table):
        if (
            table.name.lower() not in ALLOWED_TABLES
            or table.db
            or table.catalog
        ):
            raise ValueError(
                "Access to this table is not permitted."
            )

    for function in statement.find_all(exp.Func):
        if isinstance(function, (exp.And, exp.Or)):
            continue

        name = (
            function.name
            if isinstance(function, exp.Anonymous)
            else function.sql_name()
        )

        if name.lower() not in ALLOWED_FUNCTIONS:
            raise ValueError("SQL function is not permitted.")


def authorize_sql(
    action: int,
    arg1: str | None,
    arg2: str | None,
    database: str | None,
    source: str | None,
) -> int:
    """Enforce access restrictions at the SQLite layer."""

    if action == sqlite3.SQLITE_SELECT:
        return sqlite3.SQLITE_OK

    if action == sqlite3.SQLITE_READ:
        if (
            arg1
            and arg1.lower() in ALLOWED_TABLES
            and (
                database == "main"
                or (
                    database is None
                    and arg2 == ""
                    and source is None
                )
            )
        ):
            return sqlite3.SQLITE_OK

    if action == sqlite3.SQLITE_FUNCTION:
        if arg2 and arg2.lower() in ALLOWED_FUNCTIONS:
            return sqlite3.SQLITE_OK

    return sqlite3.SQLITE_DENY


async def query_database(sql_query: str) -> str:
    """Execute a validated read-only enterprise SQL query.

    Available tables:
        customers: customer_id, name, email, city
        products: product_id, sku, name, unit_price
        orders: order_id, customer_id, product_id,
                quantity, total_amount, status
        inventory: inventory_id, product_id,
                   warehouse_city, stock_quantity

    Args:
        sql_query: A single SQL SELECT statement.

    Returns:
        A JSON string containing query results or an error.
    """

    query = sql_query.strip()

    try:
        validate_query(query)
    except ValueError as exc:
        return error_response(str(exc))
    except RecursionError:
        return error_response("SQL query is too complex.")

    try:
        database_uri = f"{DB_PATH.as_uri()}?mode=ro"

        async with aiosqlite.connect(
            database_uri,
            uri=True,
        ) as conn:

            conn.row_factory = aiosqlite.Row

            await conn.set_authorizer(authorize_sql)

            deadline = (
                time.monotonic() + QUERY_TIMEOUT_SECONDS
            )

            await conn.set_progress_handler(
                lambda: int(time.monotonic() >= deadline),
                1000,
            )

            async with conn.execute(query) as cursor:
                rows = await cursor.fetchmany(MAX_ROWS + 1)

                truncated = len(rows) > MAX_ROWS

                results = [
                    dict(row) for row in rows[:MAX_ROWS]
                ]

                return json.dumps({
                    "success": True,
                    "row_count": len(results),
                    "rows": results,
                    "truncated": truncated,
                }, allow_nan=False)

    except aiosqlite.Error:
        return error_response(
            "Database query failed or exceeded execution limits."
        )

    except (TypeError, ValueError, OverflowError):
        return error_response(
            "Database results could not be serialized."
        )
