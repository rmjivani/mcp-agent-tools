import json
from pathlib import Path

import aiosqlite


DB_PATH = (
    Path(__file__).resolve().parents[3]
    / "data"
    / "enterprise_ops.db"
)


async def query_database(sql_query: str) -> str:
    """Execute a read-only SQL query against the enterprise database.

    Available tables:
        customers: customer_id, name, email, city
        products: product_id, sku, name, unit_price
        orders: order_id, customer_id, product_id,
                quantity, total_amount, status
        inventory: inventory_id, product_id,
                   warehouse_city, stock_quantity

    Args:
        sql_query: A SQL SELECT statement.

    Returns:
        A JSON string containing query results or an error.
    """

    query = sql_query.strip()

    if not query.lower().startswith("select"):
        return json.dumps({
            "success": False,
            "error": "Only SELECT queries are permitted."
        })

    try:
        database_uri = f"{DB_PATH.as_uri()}?mode=ro"

        async with aiosqlite.connect(
            database_uri,
            uri=True
        ) as conn:

            conn.row_factory = aiosqlite.Row

            async with conn.execute(query) as cursor:
                rows = await cursor.fetchall()

                results = [dict(row) for row in rows]

                return json.dumps({
                    "success": True,
                    "row_count": len(results),
                    "rows": results
                })

    except aiosqlite.Error:
        return json.dumps({
            "success": False,
            "error": "Database query failed."
        })