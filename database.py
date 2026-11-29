
import sqlite3
from pathlib import Path

# =====================================
# CONFIGURACION DE LA BASE DE DATOS
# =====================================

BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "devan_legancy.db"


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


# =====================================
# CREAR TABLAS
# =====================================

def initialize_database():
    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT DEFAULT '',
                price REAL NOT NULL DEFAULT 0,
                stock INTEGER NOT NULL DEFAULT 0,
                image TEXT DEFAULT '',
                active INTEGER NOT NULL DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS customers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT NOT NULL,
                email TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER NOT NULL,
                delivery_date TEXT,
                total REAL NOT NULL DEFAULT 0,
                deposit REAL NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'Pendiente',
                notes TEXT DEFAULT '',
                policy_accepted INTEGER NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (customer_id)
                    REFERENCES customers(id)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS order_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL DEFAULT 1,
                unit_price REAL NOT NULL,
                FOREIGN KEY (order_id)
                    REFERENCES orders(id),
                FOREIGN KEY (product_id)
                    REFERENCES products(id)
            )
        """)

    print("Base de datos inicializada correctamente.")


# =====================================
# PRODUCTOS
# =====================================

def add_product(name, description, price, stock, image=""):
    with get_connection() as conn:
        cursor = conn.execute("""
            INSERT INTO products
            (name, description, price, stock, image)
            VALUES (?, ?, ?, ?, ?)
        """, (name, description, price, stock, image))

        return cursor.lastrowid


def get_products():
    with get_connection() as conn:
        return conn.execute("""
            SELECT *
            FROM products
            WHERE active = 1
            ORDER BY id DESC
        """).fetchall()


def update_product(
    product_id, name, description, price, stock, image=""
):
    with get_connection() as conn:
        conn.execute("""
            UPDATE products
            SET name = ?,
                description = ?,
                price = ?,
                stock = ?,
                image = ?
            WHERE id = ?
        """, (
            name, description, price,
            stock, image, product_id
        ))


def delete_product(product_id):
    with get_connection() as conn:
        conn.execute("""
            UPDATE products
            SET active = 0
            WHERE id = ?
        """, (product_id,))


# =====================================
# CLIENTES
# =====================================

def add_customer(name, phone, email=""):
    with get_connection() as conn:
        cursor = conn.execute("""
            INSERT INTO customers
            (name, phone, email)
            VALUES (?, ?, ?)
        """, (name, phone, email))

        return cursor.lastrowid


def get_customers():
    with get_connection() as conn:
        return conn.execute("""
            SELECT *
            FROM customers
            ORDER BY id DESC
        """).fetchall()


# =====================================
# PEDIDOS
# =====================================

def create_order(
    customer_id,
    delivery_date,
    items,
    deposit=0,
    notes="",
    policy_accepted=False
):

    if not items:
        raise ValueError("El pedido debe tener productos.")

    total = sum(
        float(item["price"]) * int(item["quantity"])
        for item in items
    )

    if any(int(item["quantity"]) <= 0 for item in items):
        raise ValueError("La cantidad debe ser mayor que cero.")

    if total <= 0:
        raise ValueError("El total debe ser mayor que cero.")

    if deposit < 0 or deposit > total:
        raise ValueError(
            "El anticipo no puede superar el total."
        )

    with get_connection() as conn:

        cursor = conn.execute("""
            INSERT INTO orders
            (
                customer_id,
                delivery_date,
                total,
                deposit,
                notes,
                policy_accepted
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            customer_id,
            delivery_date,
            total,
            deposit,
            notes,
            int(policy_accepted)
        ))

        order_id = cursor.lastrowid

        for item in items:
            conn.execute("""
                INSERT INTO order_items
                (
                    order_id,
                    product_id,
                    quantity,
                    unit_price
                )
                VALUES (?, ?, ?, ?)
            """, (
                order_id,
                item["product_id"],
                item["quantity"],
                item["price"]
            ))

        return order_id


# =====================================
# CONSULTAR PEDIDOS
# =====================================

def get_orders():
    with get_connection() as conn:
        return conn.execute("""
            SELECT
                orders.*,
                customers.name AS customer_name,
                customers.phone AS customer_phone,
                customers.email AS customer_email,
                (orders.total - orders.deposit) AS balance
            FROM orders
            JOIN customers
                ON orders.customer_id = customers.id
            ORDER BY orders.id DESC
        """).fetchall()


# =====================================
# DETALLES DE LOS PEDIDOS
# =====================================

def get_order_items(order_id):
    with get_connection() as conn:
        return conn.execute("""
            SELECT
                order_items.quantity,
                order_items.unit_price,
                products.name AS product_name,
                (
                    order_items.quantity *
                    order_items.unit_price
                ) AS subtotal
            FROM order_items
            JOIN products
                ON order_items.product_id = products.id
            WHERE order_items.order_id = ?
        """, (order_id,)).fetchall()


# =====================================
# ACTUALIZAR ESTADO DEL PEDIDO
# =====================================

def update_order_status(order_id, status):
    with get_connection() as conn:
        conn.execute("""
            UPDATE orders
            SET status = ?
            WHERE id = ?
        """, (status, order_id))


# =====================================
# ACTUALIZAR ABONOS
# =====================================

def update_order_deposit(order_id, deposit):

    with get_connection() as conn:

        order = conn.execute("""
            SELECT total
            FROM orders
            WHERE id = ?
        """, (order_id,)).fetchone()

        if order is None:
            raise ValueError("El pedido no existe.")

        if deposit < 0 or deposit > order["total"]:
            raise ValueError("Anticipo inválido.")

        conn.execute("""
            UPDATE orders
            SET deposit = ?
            WHERE id = ?
        """, (deposit, order_id))


# =====================================
# ESTADISTICAS DEL NEGOCIO
# =====================================

def get_statistics():

    with get_connection() as conn:

        products = conn.execute("""
            SELECT COUNT(*)
            FROM products
            WHERE active = 1
        """).fetchone()[0]

        orders = conn.execute("""
            SELECT COUNT(*)
            FROM orders
        """).fetchone()[0]

        revenue = conn.execute("""
            SELECT COALESCE(SUM(deposit), 0)
            FROM orders
        """).fetchone()[0]

        pending = conn.execute("""
            SELECT COUNT(*)
            FROM orders
            WHERE status = 'Pendiente'
        """).fetchone()[0]

        return {
            "products": products,
            "orders": orders,
            "revenue": revenue,
            "pending": pending
        }
