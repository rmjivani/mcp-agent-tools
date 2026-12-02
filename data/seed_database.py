import sqlite3
from pathlib import Path

# Database location
DB_PATH = Path(__file__).resolve().parent / "enterprise_ops.db"


def seed_database():
    """Create and populate the enterprise operations database."""

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    try:
        cursor = conn.cursor()

        # Reset existing tables in dependency order
        cursor.executescript("""
            DROP TABLE IF EXISTS inventory;
            DROP TABLE IF EXISTS orders;
            DROP TABLE IF EXISTS products;
            DROP TABLE IF EXISTS customers;

            CREATE TABLE customers (
                customer_id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                city TEXT NOT NULL
            );

            CREATE TABLE products (
                product_id INTEGER PRIMARY KEY,
                sku TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                unit_price REAL NOT NULL CHECK (unit_price >= 0)
            );

            CREATE TABLE orders (
                order_id INTEGER PRIMARY KEY,
                customer_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL CHECK (quantity > 0),
                total_amount REAL NOT NULL CHECK (total_amount >= 0),
                status TEXT NOT NULL CHECK (
                    status IN ('Pending', 'Processing', 'Shipped', 'Delivered')
                ),
                FOREIGN KEY (customer_id)
                    REFERENCES customers(customer_id),
                FOREIGN KEY (product_id)
                    REFERENCES products(product_id)
            );

            CREATE TABLE inventory (
                inventory_id INTEGER PRIMARY KEY,
                product_id INTEGER NOT NULL,
                warehouse_city TEXT NOT NULL,
                stock_quantity INTEGER NOT NULL CHECK (stock_quantity >= 0),
                FOREIGN KEY (product_id)
                    REFERENCES products(product_id),
                UNIQUE (product_id, warehouse_city)
            );
        """)

        # 10 fictional customers
        customers = [
            (1, "Cascade Technologies", "orders@cascade.example", "Seattle"),
            (2, "Pacific Solutions", "orders@pacific.example", "Portland"),
            (3, "Summit Systems", "orders@summit.example", "Denver"),
            (4, "Evergreen Industries", "orders@evergreen.example", "Seattle"),
            (5, "Bay Area Logistics", "orders@bayarea.example", "San Francisco"),
            (6, "Metro Enterprises", "orders@metro.example", "Chicago"),
            (7, "Horizon Networks", "orders@horizon.example", "Austin"),
            (8, "Atlas Distribution", "orders@atlas.example", "Boston"),
            (9, "Northwest Supply", "orders@northwest.example", "Bellevue"),
            (10, "Pioneer Operations", "orders@pioneer.example", "Phoenix"),
        ]

        cursor.executemany(
            "INSERT INTO customers VALUES (?, ?, ?, ?)",
            customers
        )

        # 10 products
        products = [
            (1, "SKU-90210", "Industrial Sensor", 250.00),
            (2, "SKU-90211", "Network Router", 180.00),
            (3, "SKU-90212", "Barcode Scanner", 120.00),
            (4, "SKU-90213", "Safety Helmet", 45.00),
            (5, "SKU-90214", "Portable Generator", 850.00),
            (6, "SKU-90215", "Wireless Access Point", 150.00),
            (7, "SKU-90216", "Temperature Monitor", 95.00),
            (8, "SKU-90217", "Industrial Battery", 320.00),
            (9, "SKU-90218", "Shipping Container", 75.00),
            (10, "SKU-90219", "Digital Scale", 210.00),
        ]

        cursor.executemany(
            "INSERT INTO products VALUES (?, ?, ?, ?)",
            products
        )

        # 15 orders
        # Order 4492 matches the instructor's example scenario.
        orders = [
            (4492, 1, 1, 20, 5000.00, "Pending"),
            (4493, 2, 2, 10, 1800.00, "Processing"),
            (4494, 3, 3, 15, 1800.00, "Shipped"),
            (4495, 4, 4, 50, 2250.00, "Delivered"),
            (4496, 5, 5, 4, 3400.00, "Pending"),
            (4497, 6, 6, 12, 1800.00, "Processing"),
            (4498, 7, 7, 30, 2850.00, "Shipped"),
            (4499, 8, 8, 8, 2560.00, "Delivered"),
            (4500, 9, 9, 40, 3000.00, "Pending"),
            (4501, 10, 10, 6, 1260.00, "Processing"),
            (4502, 1, 2, 5, 900.00, "Delivered"),
            (4503, 4, 1, 10, 2500.00, "Shipped"),
            (4504, 7, 5, 2, 1700.00, "Pending"),
            (4505, 9, 7, 25, 2375.00, "Processing"),
            (4506, 3, 8, 3, 960.00, "Delivered"),
        ]

        cursor.executemany(
            "INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?)",
            orders
        )

        # 20 inventory records across two warehouses
        inventory = [
            (1, 1, "Seattle", 85),
            (2, 2, "Seattle", 40),
            (3, 3, "Seattle", 65),
            (4, 4, "Seattle", 200),
            (5, 5, "Seattle", 12),
            (6, 6, "Seattle", 55),
            (7, 7, "Seattle", 90),
            (8, 8, "Seattle", 30),
            (9, 9, "Seattle", 150),
            (10, 10, "Seattle", 25),
            (11, 1, "Portland", 45),
            (12, 2, "Portland", 60),
            (13, 3, "Portland", 35),
            (14, 4, "Portland", 120),
            (15, 5, "Portland", 8),
            (16, 6, "Portland", 70),
            (17, 7, "Portland", 50),
            (18, 8, "Portland", 20),
            (19, 9, "Portland", 100),
            (20, 10, "Portland", 15),
        ]

        cursor.executemany(
            "INSERT INTO inventory VALUES (?, ?, ?, ?)",
            inventory
        )

        # Save database changes
        conn.commit()

        # Verify seeded records
        print("Database created successfully!")
        print(f"Location: {DB_PATH}")
        print("-" * 40)

        total_records = 0

        for table in ("customers", "products", "orders", "inventory"):
            count = cursor.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

            print(f"{table}: {count} records")
            total_records += count

        print("-" * 40)
        print(f"Total records: {total_records}")

    except sqlite3.Error:
        conn.rollback()
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    seed_database()
