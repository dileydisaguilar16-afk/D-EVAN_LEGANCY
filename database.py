
import sqlite3
from pathlib import Path
from datetime import date

# =====================================
# CONFIGURACIÓN DE LA BASE DE DATOS
# =====================================

BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "devan_legancy.db"


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


# =====================================
# CREAR Y ACTUALIZAR TABLAS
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
                cancelled_at TEXT DEFAULT NULL,
                FOREIGN KEY (customer_id) REFERENCES customers(id)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS order_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL DEFAULT 1,
                unit_price REAL NOT NULL,
                FOREIGN KEY (order_id) REFERENCES orders(id),
                FOREIGN KEY (product_id) REFERENCES products(id)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS order_payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                payment_date TEXT NOT NULL,
                notes TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (order_id) REFERENCES orders(id)
            )
        """)

        # Migración segura para bases de datos anteriores.
        columns = [
            row["name"]
            for row in conn.execute("PRAGMA table_info(orders)").fetchall()
        ]

        if "cancelled_at" not in columns:
            conn.execute("""
                ALTER TABLE orders
                ADD COLUMN cancelled_at TEXT DEFAULT NULL
            """)

    ensure_payment_table()
    ensure_public_requests_table()

    print("Base de datos inicializada correctamente.")
    print("BASE DE DATOS CORRECTA")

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


def get_product_by_id(product_id):
    with get_connection() as conn:
        return conn.execute("""
            SELECT *
            FROM products
            WHERE id = ? AND active = 1
        """, (product_id,)).fetchone()


def update_product(product_id, name, description, price, stock, image=""):
    with get_connection() as conn:
        cursor = conn.execute("""
            UPDATE products
            SET name = ?, description = ?, price = ?,
                stock = ?, image = ?
            WHERE id = ? AND active = 1
        """, (name, description, price, stock, image, product_id))

        return cursor.rowcount > 0


def delete_product(product_id):
    with get_connection() as conn:
        cursor = conn.execute("""
            UPDATE products
            SET active = 0
            WHERE id = ? AND active = 1
        """, (product_id,))

        return cursor.rowcount > 0


# =====================================
# CLIENTES
# =====================================

def add_customer(name, phone, email=""):
    with get_connection() as conn:
        cursor = conn.execute("""
            INSERT INTO customers (name, phone, email)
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


def get_customer_by_id(customer_id):
    with get_connection() as conn:
        return conn.execute("""
            SELECT *
            FROM customers
            WHERE id = ?
        """, (customer_id,)).fetchone()


# =====================================
# CREAR PEDIDOS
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

    total = 0

    for item in items:
        quantity = int(item["quantity"])
        price = float(item["price"])

        if quantity <= 0 or price <= 0:
            raise ValueError("Revisa las cantidades y precios.")

        total += quantity * price

    deposit = float(deposit)

    if deposit < 0 or deposit > total:
        raise ValueError("El abono inicial no es válido.")

    with get_connection() as conn:
        customer = conn.execute("""
            SELECT id FROM customers WHERE id = ?
        """, (customer_id,)).fetchone()

        if customer is None:
            raise ValueError("El cliente no existe.")

        cursor = conn.execute("""
            INSERT INTO orders (
                customer_id, delivery_date, total, deposit,
                notes, policy_accepted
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
                INSERT INTO order_items (
                    order_id, product_id, quantity, unit_price
                )
                VALUES (?, ?, ?, ?)
            """, (
                order_id,
                item["product_id"],
                int(item["quantity"]),
                float(item["price"])
            ))

        if deposit > 0:
            conn.execute("""
                INSERT INTO order_payments (
                    order_id, amount, payment_date, notes
                )
                VALUES (?, ?, DATE('now', 'localtime'), ?)
            """, (order_id, deposit, "Abono inicial"))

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
            JOIN customers ON orders.customer_id = customers.id
            ORDER BY orders.id DESC
        """).fetchall()


def get_order_by_id(order_id):
    with get_connection() as conn:
        return conn.execute("""
            SELECT
                orders.*,
                customers.name AS customer_name,
                customers.phone AS customer_phone,
                customers.email AS customer_email,
                (orders.total - orders.deposit) AS balance
            FROM orders
            JOIN customers ON orders.customer_id = customers.id
            WHERE orders.id = ?
        """, (order_id,)).fetchone()


def get_order_items(order_id):
    with get_connection() as conn:
        return conn.execute("""
            SELECT
                order_items.id,
                order_items.product_id,
                order_items.quantity,
                order_items.unit_price,
                COALESCE(products.name, 'Producto no disponible')
                    AS product_name,
                (order_items.quantity * order_items.unit_price)
                    AS subtotal
            FROM order_items
            LEFT JOIN products ON order_items.product_id = products.id
            WHERE order_items.order_id = ?
            ORDER BY order_items.id
        """, (order_id,)).fetchall()


# =====================================
# EDITAR PEDIDOS EXISTENTES
# =====================================

def update_order(
    order_id,
    customer_name,
    customer_phone,
    delivery_date,
    items,
    notes="",
    policy_accepted=False
):
    if not items:
        raise ValueError("El pedido debe tener al menos un producto.")

    total = 0

    for item in items:
        quantity = int(item["quantity"])
        price = float(item["price"])

        if quantity <= 0 or price <= 0:
            raise ValueError("Las cantidades y precios deben ser válidos.")

        total += quantity * price

    with get_connection() as conn:
        order = conn.execute("""
            SELECT deposit, status
            FROM orders
            WHERE id = ?
        """, (order_id,)).fetchone()

        if order is None:
            raise ValueError("El pedido no existe.")

        if order["status"] == "Cancelado":
            raise ValueError("No se puede editar un pedido cancelado.")

        if total < float(order["deposit"]):
            raise ValueError(
                "El nuevo total no puede ser menor que los abonos recibidos."
            )

        current = conn.execute("""
            SELECT customer_id
            FROM orders
            WHERE id = ?
        """, (order_id,)).fetchone()

        conn.execute("""
            UPDATE customers
            SET name = ?, phone = ?
            WHERE id = ?
        """, (customer_name, customer_phone, current["customer_id"]))

        conn.execute("""
            UPDATE orders
            SET delivery_date = ?,
                total = ?,
                notes = ?,
                policy_accepted = ?
            WHERE id = ?
        """, (
            delivery_date,
            total,
            notes,
            int(policy_accepted),
            order_id
        ))

        conn.execute("""
            DELETE FROM order_items
            WHERE order_id = ?
        """, (order_id,))

        for item in items:
            conn.execute("""
                INSERT INTO order_items (
                    order_id, product_id, quantity, unit_price
                )
                VALUES (?, ?, ?, ?)
            """, (
                order_id,
                item["product_id"],
                int(item["quantity"]),
                float(item["price"])
            ))

        return True


# =====================================
# CAMBIAR ESTADO Y REGISTRAR CANCELACIÓN
# =====================================

def update_order_status(order_id, status):
    valid_statuses = [
        "Pendiente",
        "En preparación",
        "Listo",
        "Entregado",
        "Cancelado"
    ]

    if status not in valid_statuses:
        raise ValueError("El estado seleccionado no es válido.")

    with get_connection() as conn:
        order = conn.execute("""
            SELECT status
            FROM orders
            WHERE id = ?
        """, (order_id,)).fetchone()

        if order is None:
            raise ValueError("El pedido no existe.")

        previous_status = order["status"]

        if previous_status == "Cancelado" and status != "Cancelado":
            raise ValueError(
                "Un pedido cancelado no puede reactivarse desde esta opción."
            )

        if status == "Cancelado":
            conn.execute("""
                UPDATE orders
                SET status = ?,
                    cancelled_at = COALESCE(
                        cancelled_at,
                        DATE('now', 'localtime')
                    )
                WHERE id = ?
            """, (status, order_id))
        else:
            conn.execute("""
                UPDATE orders
                SET status = ?
                WHERE id = ?
            """, (status, order_id))

        return True


# =====================================
# CALENDARIO DE CANCELACIONES
# =====================================

def get_cancelled_orders():
    with get_connection() as conn:
        return conn.execute("""
            SELECT
                orders.*,
                customers.name AS customer_name,
                customers.phone AS customer_phone,
                (orders.total - orders.deposit) AS balance
            FROM orders
            JOIN customers ON orders.customer_id = customers.id
            WHERE orders.status = 'Cancelado'
            ORDER BY orders.cancelled_at DESC, orders.delivery_date ASC
        """).fetchall()


def get_cancellations_by_date(cancel_date):
    with get_connection() as conn:
        return conn.execute("""
            SELECT
                orders.*,
                customers.name AS customer_name,
                customers.phone AS customer_phone,
                (orders.total - orders.deposit) AS balance
            FROM orders
            JOIN customers ON orders.customer_id = customers.id
            WHERE orders.status = 'Cancelado'
              AND orders.cancelled_at = ?
            ORDER BY orders.delivery_date ASC
        """, (cancel_date,)).fetchall()


# =====================================
# ABONOS Y PAGOS
# =====================================

def ensure_payment_table():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS order_payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                payment_date TEXT NOT NULL,
                notes TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (order_id) REFERENCES orders(id)
            )
        """)

        conn.execute("""
            INSERT INTO order_payments (
                order_id, amount, payment_date, notes
            )
            SELECT
                o.id,
                o.deposit,
                DATE('now', 'localtime'),
                'Abono inicial registrado anteriormente'
            FROM orders o
            WHERE o.deposit > 0
              AND NOT EXISTS (
                  SELECT 1
                  FROM order_payments p
                  WHERE p.order_id = o.id
              )
        """)


def register_payment(order_id, amount, payment_date, notes=""):
    amount = float(amount)

    if amount <= 0:
        raise ValueError("El abono debe ser mayor que cero.")

    with get_connection() as conn:
        order = conn.execute("""
            SELECT total, deposit, status
            FROM orders
            WHERE id = ?
        """, (order_id,)).fetchone()

        if order is None:
            raise ValueError("No se encontró el pedido.")

        if order["status"] == "Cancelado":
            raise ValueError("No se pueden registrar abonos a pedidos cancelados.")

        total = float(order["total"])
        current_deposit = float(order["deposit"])
        balance = total - current_deposit

        if amount > balance:
            raise ValueError("El abono supera el saldo pendiente.")

        conn.execute("""
            INSERT INTO order_payments (
                order_id, amount, payment_date, notes
            )
            VALUES (?, ?, ?, ?)
        """, (order_id, amount, payment_date, notes))

        new_deposit = current_deposit + amount

        conn.execute("""
            UPDATE orders
            SET deposit = ?
            WHERE id = ?
        """, (new_deposit, order_id))

        return new_deposit


def update_order_deposit(order_id, deposit):
    deposit = float(deposit)

    with get_connection() as conn:
        order = conn.execute("""
            SELECT total
            FROM orders
            WHERE id = ?
        """, (order_id,)).fetchone()

        if order is None:
            raise ValueError("El pedido no existe.")

        if deposit < 0 or deposit > float(order["total"]):
            raise ValueError("El abono indicado no es válido.")

        conn.execute("""
            UPDATE orders
            SET deposit = ?
            WHERE id = ?
        """, (deposit, order_id))


def get_order_payments(order_id):
    with get_connection() as conn:
        return conn.execute("""
            SELECT *
            FROM order_payments
            WHERE order_id = ?
            ORDER BY payment_date ASC, id ASC
        """, (order_id,)).fetchall()


def get_payment_summary(order_id):
    with get_connection() as conn:
        order = conn.execute("""
            SELECT total, deposit
            FROM orders
            WHERE id = ?
        """, (order_id,)).fetchone()

        if order is None:
            return None

        total = float(order["total"])
        paid = float(order["deposit"])

        return {
            "total": total,
            "paid": paid,
            "balance": max(0, total - paid)
        }


# =====================================
# ESTADÍSTICAS DEL NEGOCIO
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
            WHERE status != 'Cancelado'
        """).fetchone()[0]

        pending = conn.execute("""
            SELECT COUNT(*)
            FROM orders
            WHERE status = 'Pendiente'
        """).fetchone()[0]

        cancelled = conn.execute("""
            SELECT COUNT(*)
            FROM orders
            WHERE status = 'Cancelado'
        """).fetchone()[0]

        return {
            "products": products,
            "orders": orders,
            "revenue": revenue,
            "pending": pending,
            "cancelled": cancelled
        }


# =====================================
# PANEL FINANCIERO
# =====================================

def get_financial_summary():
    with get_connection() as conn:

        # Total de dinero registrado en pagos y abonos
        received = conn.execute("""
            SELECT COALESCE(SUM(p.amount), 0)
            FROM order_payments p
        """).fetchone()[0]

        # Dinero recibido de pedidos que no están cancelados
        active_received = conn.execute("""
            SELECT COALESCE(SUM(p.amount), 0)
            FROM order_payments p
            JOIN orders o ON o.id = p.order_id
            WHERE o.status != 'Cancelado'
        """).fetchone()[0]

        # Dinero recibido de pedidos cancelados
        cancelled_received = conn.execute("""
            SELECT COALESCE(SUM(p.amount), 0)
            FROM order_payments p
            JOIN orders o ON o.id = p.order_id
            WHERE o.status = 'Cancelado'
        """).fetchone()[0]

        # Total pendiente de cobrar en pedidos activos
        pending_balance = conn.execute("""
            SELECT COALESCE(SUM(total - deposit), 0)
            FROM orders
            WHERE status != 'Cancelado'
        """).fetchone()[0]

        # Total de ventas de pedidos activos
        sales = conn.execute("""
            SELECT COALESCE(SUM(total), 0)
            FROM orders
            WHERE status != 'Cancelado'
        """).fetchone()[0]

        # Cantidad de pedidos activos
        total_orders = conn.execute("""
            SELECT COUNT(*)
            FROM orders
            WHERE status != 'Cancelado'
        """).fetchone()[0]

        # Pedidos completamente pagados
        paid_orders = conn.execute("""
            SELECT COUNT(*)
            FROM orders
            WHERE status != 'Cancelado'
              AND deposit >= total
        """).fetchone()[0]

        # Pedidos con saldo pendiente
        unpaid_orders = conn.execute("""
            SELECT COUNT(*)
            FROM orders
            WHERE status != 'Cancelado'
              AND deposit < total
        """).fetchone()[0]

        cancelled_orders = conn.execute("""
            SELECT COUNT(*)
            FROM orders
            WHERE status = 'Cancelado'
        """).fetchone()[0]

        return {
            "received": float(received or 0),
            "active_received": float(active_received or 0),
            "cancelled_received": float(cancelled_received or 0),
            "pending_balance": float(pending_balance or 0),
            "sales": float(sales or 0),
            "total_orders": total_orders,
            "paid_orders": paid_orders,
            "unpaid_orders": unpaid_orders,
            "cancelled_orders": cancelled_orders
        }


# =====================================
# HISTORIAL GENERAL DE INGRESOS
# =====================================

def get_financial_history():
    with get_connection() as conn:
        return conn.execute("""
            SELECT
                p.id,
                p.order_id,
                p.amount,
                p.payment_date,
                p.notes,
                p.created_at,
                c.name AS customer_name,
                o.status AS order_status
            FROM order_payments p
            JOIN orders o ON o.id = p.order_id
            JOIN customers c ON c.id = o.customer_id
            ORDER BY p.payment_date DESC, p.id DESC
        """).fetchall()


# =====================================
# INGRESOS DE LOS ÚLTIMOS 6 MESES
# =====================================

def get_monthly_income():
    with get_connection() as conn:
        return conn.execute("""
            SELECT
                strftime('%Y-%m', payment_date) AS month,
                COALESCE(SUM(amount), 0) AS income
            FROM order_payments
            WHERE date(payment_date) >= date('now', 'localtime', '-5 months',
                'start of month')
            GROUP BY strftime('%Y-%m', payment_date)
            ORDER BY month ASC
        """).fetchall()


# =====================================
# SOLICITUDES DE PEDIDOS PUBLICOS
# =====================================

import json


def ensure_public_requests_table():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS public_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT NOT NULL,
                phone TEXT NOT NULL,
                email TEXT DEFAULT '',
                delivery_date TEXT,
                items TEXT NOT NULL,
                notes TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'Pendiente',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)


# =====================================
# CREAR SOLICITUD PUBLICA
# =====================================

def create_public_request(
    customer_name,
    phone,
    email="",
    delivery_date=None,
    items=None,
    notes=""
):
    customer_name = (customer_name or "").strip()
    phone = (phone or "").strip()
    email = (email or "").strip()
    notes = (notes or "").strip()

    if not customer_name:
        raise ValueError("El nombre del cliente es obligatorio.")

    if not phone:
        raise ValueError("El teléfono es obligatorio.")

    if not isinstance(items, list) or not items:
        raise ValueError(
            "Debes seleccionar al menos un producto."
        )

    items_json = json.dumps(
        items,
        ensure_ascii=False
    )

    with get_connection() as conn:
        cursor = conn.execute("""
            INSERT INTO public_requests (
                customer_name,
                phone,
                email,
                delivery_date,
                items,
                notes
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            customer_name,
            phone,
            email,
            delivery_date,
            items_json,
            notes
        ))

        return cursor.lastrowid


# =====================================
# CONSULTAR SOLICITUDES PUBLICAS
# =====================================

def get_public_requests():
    with get_connection() as conn:
        return conn.execute("""
            SELECT *
            FROM public_requests
            ORDER BY id DESC
        """).fetchall()


# =====================================
# CONSULTAR UNA SOLICITUD
# =====================================

def get_public_request_by_id(request_id):
    with get_connection() as conn:
        return conn.execute("""
            SELECT *
            FROM public_requests
            WHERE id = ?
        """, (request_id,)).fetchone()


# =====================================
# CAMBIAR ESTADO DE SOLICITUD
# =====================================

def update_public_request_status(request_id, status):

    valid_statuses = [
        "Pendiente",
        "Revisando",
        "Aceptada",
        "Rechazada"
    ]

    if status not in valid_statuses:
        raise ValueError(
            "El estado de la solicitud no es válido."
        )

    with get_connection() as conn:
        cursor = conn.execute("""
            UPDATE public_requests
            SET status = ?
            WHERE id = ?
        """, (status, request_id))

        return cursor.rowcount > 0
