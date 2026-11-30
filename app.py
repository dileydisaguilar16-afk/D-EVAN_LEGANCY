
import flet as ft
import database as db
import formulario_pedidos
import sqlite3
from datetime import date, datetime


# ==========================================
# IDENTIDAD VISUAL D'EVAN_LEGANCY
# ==========================================

BURGUNDY = "#702C40"
CREAM = "#FBF6F2"
GOLD = "#C5A16B"
DARK = "#40232D"
GRAY = "#81717A"
WHITE = "#FFFFFF"
ROSE = "#C98798"
LIGHT_PINK = "#F5E5E7"
SOFT_BG = "#F8EFF0"
GREEN = "#287A48"
RED = "#B33A45"

STATUSES = [
    "Pendiente",
    "En preparación",
    "Listo",
    "Entregado",
    "Cancelado"
]


def image_asset(path):
    if not path:
        return None
    path = str(path).replace("\\", "/").strip()
    if path.startswith("imagenes/"):
        path = path[len("imagenes/"):]
    return path


def money(value):
    return f"${float(value or 0):.2f}"


def display_date(value):
    if not value:
        return "No registrada"

    value = str(value)

    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(value[:19], fmt).strftime("%d/%m/%Y")
        except ValueError:
            pass

    return value


def main(page: ft.Page):

    db.initialize_database()

    page.title = "D'EVAN_LEGANCY"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = CREAM
    page.padding = 25
    page.scroll = ft.ScrollMode.AUTO

    content_area = ft.Column(spacing=22)

    selected_product_id = None

    # ==========================================
    # ACTUALIZACIÓN SEGURA DE LA BASE DE DATOS
    # ==========================================

    def ensure_cancellation_column():
        with db.get_connection() as conn:
            columns = [
                row["name"]
                for row in conn.execute(
                    "PRAGMA table_info(orders)"
                ).fetchall()
            ]

            if "cancellation_date" not in columns:
                conn.execute("""
                    ALTER TABLE orders
                    ADD COLUMN cancellation_date TEXT
                """)

    ensure_cancellation_column()

    # ==========================================
    # FUNCIONES AUXILIARES DE PEDIDOS
    # ==========================================

    def get_order(order_id):
        return db.get_order_by_id(order_id)

    def update_status(order_id, new_status):

        if new_status not in STATUSES:
            raise ValueError("Estado no válido.")

        with db.get_connection() as conn:

            if new_status == "Cancelado":
                conn.execute("""
                    UPDATE orders
                    SET status = ?,
                        cancellation_date =
                            COALESCE(cancellation_date, DATE('now','localtime'))
                    WHERE id = ?
                """, (new_status, order_id))

            else:
                conn.execute("""
                    UPDATE orders
                    SET status = ?,
                        cancellation_date = NULL
                    WHERE id = ?
                """, (new_status, order_id))

        return True

    def save_order_changes(
        order_id,
        customer_name,
        customer_phone,
        customer_email,
        delivery_date,
        notes,
        items
    ):

        if not customer_name or not customer_phone or not delivery_date:
            raise ValueError("Completa los datos del cliente.")

        if not items:
            raise ValueError("El pedido debe tener productos.")

        total = sum(
            float(item["price"]) * int(item["quantity"])
            for item in items
        )

        if total <= 0:
            raise ValueError("El total debe ser mayor que cero.")

        with db.get_connection() as conn:

            order = conn.execute("""
                SELECT customer_id, deposit
                FROM orders
                WHERE id = ?
            """, (order_id,)).fetchone()

            if order is None:
                raise ValueError("El pedido no existe.")

            if float(order["deposit"]) > total:
                raise ValueError(
                    "El nuevo total no puede ser inferior a los abonos recibidos."
                )

            conn.execute("""
                UPDATE customers
                SET name = ?, phone = ?, email = ?
                WHERE id = ?
            """, (
                customer_name,
                customer_phone,
                customer_email,
                order["customer_id"]
            ))

            conn.execute("""
                UPDATE orders
                SET delivery_date = ?, total = ?, notes = ?
                WHERE id = ?
            """, (
                delivery_date,
                total,
                notes,
                order_id
            ))

            conn.execute("""
                DELETE FROM order_items
                WHERE order_id = ?
            """, (order_id,))

            for item in items:
                conn.execute("""
                    INSERT INTO order_items
                    (order_id, product_id, quantity, unit_price)
                    VALUES (?, ?, ?, ?)
                """, (
                    order_id,
                    item["product_id"],
                    item["quantity"],
                    item["price"]
                ))

        return True

    # ==========================================
    # CAMPOS DEL CATÁLOGO
    # ==========================================

    name_field = ft.TextField(
        label="Nombre del producto",
        expand=True,
        border_color=GOLD,
        focused_border_color=BURGUNDY
    )

    price_field = ft.TextField(
        label="Precio ($)",
        width=180,
        keyboard_type=ft.KeyboardType.NUMBER,
        border_color=GOLD
    )

    stock_field = ft.TextField(
        label="Cantidad disponible",
        width=200,
        keyboard_type=ft.KeyboardType.NUMBER,
        border_color=GOLD
    )

    description_field = ft.TextField(
        label="Descripción",
        multiline=True,
        min_lines=2,
        max_lines=3,
        border_color=GOLD
    )

    image_field = ft.TextField(
        label="Fotografía",
        hint_text="rosas.jpg",
        border_color=GOLD
    )

    message = ft.Text(color=BURGUNDY)

    product_list = ft.Row(
        spacing=18,
        run_spacing=18,
        wrap=True
    )

    # ==========================================
    # CATÁLOGO: LIMPIAR Y GUARDAR
    # ==========================================

    def clear_form():
        nonlocal selected_product_id

        selected_product_id = None
        name_field.value = ""
        price_field.value = ""
        stock_field.value = ""
        description_field.value = ""
        image_field.value = ""
        message.value = ""

    def save_product(e):
        nonlocal selected_product_id

        try:
            name = (name_field.value or "").strip()
            description = (description_field.value or "").strip()
            price_text = (price_field.value or "").strip()
            stock_text = (stock_field.value or "").strip()
            image = image_asset(image_field.value)

            if not name or not price_text or not stock_text:
                raise ValueError

            price = float(price_text.replace(",", "."))
            stock = int(stock_text)

            if price <= 0 or stock < 0:
                raise ValueError

            if selected_product_id is None:
                db.add_product(
                    name, description, price, stock, image or ""
                )
                message.value = "¡Producto agregado correctamente!"

            else:
                db.update_product(
                    selected_product_id,
                    name,
                    description,
                    price,
                    stock,
                    image or ""
                )
                message.value = "¡Producto actualizado correctamente!"

            clear_form()
            refresh_products()

        except ValueError:
            message.value = "Revisa los campos y utiliza números válidos."

        except Exception as error:
            message.value = f"Error al guardar: {error}"

        page.update()

    def edit_product(product):
        nonlocal selected_product_id

        selected_product_id = product["id"]
        name_field.value = product["name"]
        price_field.value = str(product["price"])
        stock_field.value = str(product["stock"])
        description_field.value = product["description"] or ""
        image_field.value = image_asset(product["image"]) or ""

        message.value = f'Editando: {product["name"]}'
        page.update()

    def delete_product(product_id):
        try:
            db.delete_product(product_id)

            if selected_product_id == product_id:
                clear_form()

            message.value = "Producto eliminado del catálogo."
            refresh_products()

        except Exception as error:
            message.value = f"No se pudo eliminar: {error}"

        page.update()

    def confirm_delete(product_id):

        def remove(e):
            page.pop_dialog()
            delete_product(product_id)

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text("Eliminar producto", color=BURGUNDY),
                content=ft.Text(
                    "¿Deseas quitar este producto del catálogo?"
                ),
                actions=[
                    ft.TextButton(
                        "Cancelar",
                        on_click=lambda e: page.pop_dialog()
                    ),
                    ft.TextButton(
                        "Eliminar",
                        on_click=remove
                    )
                ]
            )
        )

    def refresh_products():

        product_list.controls.clear()
        products = db.get_products()

        if not products:
            product_list.controls.append(
                ft.Text("Todavía no tienes productos registrados.", color=GRAY)
            )

        for product in products:

            controls = []
            image_path = image_asset(product["image"])

            if image_path:
                controls.append(
                    ft.Image(
                        src=image_path,
                        width=240,
                        height=180,
                        fit=ft.BoxFit.CONTAIN,
                        border_radius=12
                    )
                )
            else:
                controls.append(
                    ft.Container(
                        width=240,
                        height=100,
                        bgcolor=LIGHT_PINK,
                        border_radius=12,
                        alignment=ft.Alignment.CENTER,
                        content=ft.Icon(
                            ft.Icons.LOCAL_FLORIST,
                            color=BURGUNDY,
                            size=40
                        )
                    )
                )

            controls.extend([
                ft.Text(
                    product["name"],
                    size=19,
                    weight=ft.FontWeight.BOLD,
                    color=BURGUNDY
                ),
                ft.Text(product["description"] or "", color=GRAY),
                ft.Text(
                    money(product["price"]),
                    size=19,
                    weight=ft.FontWeight.BOLD,
                    color=GOLD
                ),
                ft.Text(f'Inventario: {product["stock"]}', color=GRAY),
                ft.Row(
                    controls=[
                        ft.OutlinedButton(
                            "Editar",
                            icon=ft.Icons.EDIT,
                            on_click=lambda e, p=product: edit_product(p)
                        ),
                        ft.OutlinedButton(
                            "Eliminar",
                            icon=ft.Icons.DELETE_OUTLINE,
                            on_click=lambda e, pid=product["id"]:
                                confirm_delete(pid)
                        )
                    ],
                    wrap=True
                )
            ])

            product_list.controls.append(
                ft.Container(
                    bgcolor=WHITE,
                    width=280,
                    padding=18,
                    border_radius=15,
                    content=ft.Column(controls=controls, spacing=10)
                )
            )

    # ==========================================
    # ESTADÍSTICAS
    # ==========================================

    def statistic_card(title, value, icon, color=BURGUNDY):

        return ft.Container(
            bgcolor=WHITE,
            padding=20,
            border_radius=15,
            border=ft.Border.all(1, "#E8DDE0"),
            expand=True,
            content=ft.Column(
                controls=[
                    ft.Icon(icon, color=color, size=30),
                    ft.Text(
                        title,
                        color=GRAY,
                        size=13,
                        text_align=ft.TextAlign.CENTER
                    ),
                    ft.Text(
                        str(value),
                        color=BURGUNDY,
                        size=25,
                        weight=ft.FontWeight.BOLD
                    )
                ],
                spacing=8,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER
            )
        )

    # ==========================================
    # INICIO
    # ==========================================

    def home_page():

        stats = db.get_statistics()

        return [
            ft.Text(
                "Bienvenida a D'EVAN_LEGANCY",
                size=27,
                weight=ft.FontWeight.BOLD,
                color=BURGUNDY
            ),

            ft.Text("Flores que cuentan historias", size=16, color=GRAY),

            ft.Container(
                bgcolor=WHITE,
                border_radius=20,
                padding=15,
                content=ft.Column(
                    controls=[
                        ft.Image(
                            src="portada.jpg",
                            width=float("inf"),
                            height=280,
                            fit=ft.BoxFit.COVER,
                            border_radius=12
                        ),
                        ft.Text(
                            "D'EVAN_LEGANCY",
                            size=27,
                            weight=ft.FontWeight.BOLD,
                            color=BURGUNDY,
                            text_align=ft.TextAlign.CENTER
                        ),
                        ft.Text(
                            "Detalles que florecen para siempre.",
                            size=16,
                            color=GOLD,
                            text_align=ft.TextAlign.CENTER,
                            italic=True
                        ),
                        ft.Text(
                            "Creamos detalles florales con dedicación, "
                            "creatividad y amor por cada pequeño detalle.",
                            color=GRAY,
                            text_align=ft.TextAlign.CENTER
                        ),
                        ft.FilledButton(
                            "Explorar catálogo",
                            icon=ft.Icons.LOCAL_FLORIST,
                            bgcolor=BURGUNDY,
                            color=WHITE,
                            on_click=lambda e: show_page("Catálogo")
                        )
                    ],
                    spacing=12,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER
                )
            ),

            ft.Text(
                "Resumen de mi negocio",
                size=22,
                weight=ft.FontWeight.BOLD,
                color=BURGUNDY
            ),

            ft.ResponsiveRow(
                controls=[
                    ft.Container(
                        content=statistic_card(
                            "Productos registrados",
                            stats["products"],
                            ft.Icons.LOCAL_FLORIST
                        ),
                        col={"xs": 6, "md": 3}
                    ),
                    ft.Container(
                        content=statistic_card(
                            "Pedidos realizados",
                            stats["orders"],
                            ft.Icons.SHOPPING_BAG,
                            GOLD
                        ),
                        col={"xs": 6, "md": 3}
                    ),
                    ft.Container(
                        content=statistic_card(
                            "Ingresos recibidos",
                            money(stats["revenue"]),
                            ft.Icons.ATTACH_MONEY,
                            GREEN
                        ),
                        col={"xs": 6, "md": 3}
                    ),
                    ft.Container(
                        content=statistic_card(
                            "Pedidos pendientes",
                            stats["pending"],
                            ft.Icons.PENDING,
                            ROSE
                        ),
                        col={"xs": 6, "md": 3}
                    )
                ],
                columns=12,
                spacing=12,
                run_spacing=12
            ),

            ft.Text(
                "Nuestras creaciones",
                size=22,
                weight=ft.FontWeight.BOLD,
                color=BURGUNDY
            ),

            ft.ResponsiveRow(
                controls=[
                    ft.Container(
                        col={"xs": 12, "md": 6},
                        bgcolor=WHITE,
                        padding=15,
                        border_radius=15,
                        content=ft.Column(
                            controls=[
                                ft.Image(
                                    src="rosas.jpg",
                                    width=float("inf"),
                                    height=210,
                                    fit=ft.BoxFit.COVER,
                                    border_radius=12
                                ),
                                ft.Text(
                                    "Rosas eternas",
                                    size=19,
                                    weight=ft.FontWeight.BOLD,
                                    color=BURGUNDY
                                ),
                                ft.Text(
                                    "Arreglos florales para ocasiones "
                                    "especiales y recuerdos que deseas conservar.",
                                    color=GRAY
                                )
                            ],
                            spacing=10
                        )
                    ),
                    ft.Container(
                        col={"xs": 12, "md": 6},
                        bgcolor=WHITE,
                        padding=15,
                        border_radius=15,
                        content=ft.Column(
                            controls=[
                                ft.Image(
                                    src="flores.jpg",
                                    width=float("inf"),
                                    height=210,
                                    fit=ft.BoxFit.COVER,
                                    border_radius=12
                                ),
                                ft.Text(
                                    "Flores de limpiapipas",
                                    size=19,
                                    weight=ft.FontWeight.BOLD,
                                    color=BURGUNDY
                                ),
                                ft.Text(
                                    "Creaciones artesanales, coloridas "
                                    "y personalizadas para regalar.",
                                    color=GRAY
                                )
                            ],
                            spacing=10
                        )
                    )
                ],
                columns=12,
                spacing=15,
                run_spacing=15
            )
        ]

    # ==========================================
    # CATÁLOGO
    # ==========================================

    def catalog_page():

        refresh_products()

        return [
            ft.Text(
                "Administración del catálogo",
                size=26,
                color=BURGUNDY,
                weight=ft.FontWeight.BOLD
            ),
            ft.Text(
                "Registra, organiza y actualiza tus creaciones.",
                color=GRAY
            ),
            ft.Container(
                bgcolor=WHITE,
                padding=22,
                border_radius=18,
                content=ft.Column(
                    controls=[
                        ft.Text(
                            "Información del producto",
                            size=20,
                            color=BURGUNDY,
                            weight=ft.FontWeight.BOLD
                        ),
                        name_field,
                        price_field,
                        stock_field,
                        description_field,
                        image_field,
                        ft.Text(
                            "Escribe el nombre del archivo, por ejemplo: rosas.jpg",
                            size=12,
                            color=GRAY
                        ),
                        ft.FilledButton(
                            "Guardar producto",
                            icon=ft.Icons.SAVE,
                            bgcolor=BURGUNDY,
                            color=WHITE,
                            on_click=save_product
                        ),
                        ft.OutlinedButton(
                            "Cancelar edición / Limpiar",
                            on_click=lambda e: (
                                clear_form(),
                                page.update()
                            )
                        ),
                        message
                    ],
                    spacing=13
                )
            ),
            ft.Divider(color=GOLD),
            ft.Text(
                "Productos registrados",
                size=23,
                color=BURGUNDY,
                weight=ft.FontWeight.BOLD
            ),
            product_list
        ]

    # ==========================================
    # AGENDA
    # ==========================================

    def agenda_page():

        return [
            ft.Text(
                "Agenda de pedidos",
                size=26,
                color=BURGUNDY,
                weight=ft.FontWeight.BOLD
            ),
            ft.Text(
                "Organiza tus pedidos, registra varios productos "
                "por cliente y controla tus pagos.",
                color=GRAY
            ),
            ft.Container(
                bgcolor=WHITE,
                padding=20,
                border_radius=15,
                content=ft.Column(
                    controls=[
                        ft.Text(
                            "Gestión de pedidos",
                            size=20,
                            color=BURGUNDY,
                            weight=ft.FontWeight.BOLD
                        ),
                        formulario_pedidos.build_order_form(page)
                    ],
                    spacing=15
                )
            )
        ]

    # ==========================================
    # CAMBIAR ESTADO DESDE EL HISTORIAL
    # ==========================================

    def change_order_status(order):

        status_field = ft.Dropdown(
            label="Nuevo estado",
            value=order["status"],
            border_color=GOLD,
            options=[
                ft.DropdownOption(key=s, text=s)
                for s in STATUSES
            ]
        )

        def save(e):

            try:
                update_status(order["id"], status_field.value)
                page.pop_dialog()
                show_page("Historial")

            except Exception as error:
                status_message.value = str(error)
                page.update()

        status_message = ft.Text(color=RED)

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text("Actualizar estado", color=BURGUNDY),
                content=ft.Column(
                    controls=[
                        ft.Text(f'Pedido #{order["id"]}'),
                        status_field,
                        status_message
                    ],
                    tight=True
                ),
                actions=[
                    ft.TextButton(
                        "Cancelar",
                        on_click=lambda e: page.pop_dialog()
                    ),
                    ft.FilledButton(
                        "Guardar estado",
                        bgcolor=BURGUNDY,
                        color=WHITE,
                        on_click=save
                    )
                ]
            )
        )

    # ==========================================
    # REGISTRAR NUEVOS ABONOS
    # ==========================================

    def add_payment(order):

        amount_field = ft.TextField(
            label="Cantidad del abono ($)",
            keyboard_type=ft.KeyboardType.NUMBER,
            border_color=GOLD
        )

        payment_date = ft.TextField(
            label="Fecha del pago",
            value=date.today().isoformat(),
            hint_text="AAAA-MM-DD",
            border_color=GOLD
        )

        payment_notes = ft.TextField(
            label="Observaciones del pago",
            multiline=True,
            border_color=GOLD
        )

        payment_message = ft.Text(color=RED)

        summary = db.get_payment_summary(order["id"])

        def save(e):

            try:
                amount = float(
                    (amount_field.value or "").replace(",", ".")
                )

                if amount <= 0:
                    raise ValueError("El abono debe ser mayor que cero.")

                if not payment_date.value:
                    raise ValueError("Escribe la fecha del pago.")

                db.register_payment(
                    order["id"],
                    amount,
                    payment_date.value.strip(),
                    (payment_notes.value or "").strip()
                )

                page.pop_dialog()
                show_page("Historial")

            except Exception as error:
                payment_message.value = str(error)
                page.update()

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text(
                    f'Nuevo abono - Pedido #{order["id"]}',
                    color=BURGUNDY
                ),
                content=ft.Column(
                    controls=[
                        ft.Text(f'Total: {money(summary["total"])}'),
                        ft.Text(f'Pagado: {money(summary["paid"])}'),
                        ft.Text(
                            f'Saldo: {money(summary["balance"])}',
                            color=BURGUNDY,
                            weight=ft.FontWeight.BOLD
                        ),
                        amount_field,
                        payment_date,
                        payment_notes,
                        payment_message
                    ],
                    tight=True,
                    scroll=ft.ScrollMode.AUTO,
                    width=400
                ),
                actions=[
                    ft.TextButton(
                        "Cancelar",
                        on_click=lambda e: page.pop_dialog()
                    ),
                    ft.FilledButton(
                        "Registrar abono",
                        bgcolor=BURGUNDY,
                        color=WHITE,
                        on_click=save
                    )
                ]
            )
        )

    # ==========================================
    # EDITAR PEDIDO EXISTENTE
    # ==========================================

    def edit_order(order):

        order_id = order["id"]
        current = get_order(order_id)
        original_items = db.get_order_items(order_id)

        customer_name = ft.TextField(
            label="Nombre del cliente",
            value=current["customer_name"],
            border_color=GOLD
        )

        customer_phone = ft.TextField(
            label="Teléfono",
            value=current["customer_phone"],
            border_color=GOLD
        )

        customer_email = ft.TextField(
            label="Correo electrónico",
            value=current["customer_email"] or "",
            border_color=GOLD
        )

        delivery = ft.TextField(
            label="Fecha de entrega",
            value=current["delivery_date"] or "",
            hint_text="15/12/2026",
            border_color=GOLD
        )

        notes = ft.TextField(
            label="Observaciones",
            value=current["notes"] or "",
            multiline=True,
            min_lines=2,
            border_color=GOLD
        )

        products = db.get_products()

        # Incluir productos anteriores aunque estén inactivos.
        with db.get_connection() as conn:
            all_products = conn.execute("""
                SELECT id, name, price
                FROM products
            """).fetchall()

        product_map = {
            int(p["id"]): p for p in all_products
        }

        cart = []

        for item in original_items:
            cart.append({
                "product_id": int(item["product_id"]),
                "name": item["product_name"],
                "price": float(item["unit_price"]),
                "quantity": int(item["quantity"])
            })

        selector = ft.Dropdown(
            label="Agregar producto",
            expand=True,
            border_color=GOLD,
            options=[
                ft.DropdownOption(
                    key=str(p["id"]),
                    text=f'{p["name"]} - {money(p["price"])}'
                )
                for p in products
            ]
        )

        quantity = ft.TextField(
            label="Cantidad",
            value="1",
            width=100,
            keyboard_type=ft.KeyboardType.NUMBER,
            border_color=GOLD
        )

        cart_view = ft.Column(spacing=8)
        total_view = ft.Text(
            color=BURGUNDY,
            size=19,
            weight=ft.FontWeight.BOLD
        )

        edit_message = ft.Text(color=RED)

        def refresh_edit_cart():

            cart_view.controls.clear()

            for index, item in enumerate(cart):

                cart_view.controls.append(
                    ft.Container(
                        bgcolor=LIGHT_PINK,
                        padding=10,
                        border_radius=10,
                        content=ft.Row(
                            controls=[
                                ft.Column(
                                    controls=[
                                        ft.Text(
                                            item["name"],
                                            weight=ft.FontWeight.BOLD,
                                            color=BURGUNDY
                                        ),
                                        ft.Text(
                                            f'{item["quantity"]} x '
                                            f'{money(item["price"])}'
                                        )
                                    ],
                                    expand=True,
                                    spacing=3
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.DELETE_OUTLINE,
                                    icon_color=RED,
                                    on_click=lambda e, i=index:
                                        remove_edit_item(i)
                                )
                            ]
                        )
                    )
                )

            total = sum(
                i["price"] * i["quantity"] for i in cart
            )

            total_view.value = f"Nuevo total: {money(total)}"
            page.update()

        def remove_edit_item(index):
            cart.pop(index)
            refresh_edit_cart()

        def add_edit_item(e):

            try:
                if not selector.value:
                    raise ValueError("Selecciona un producto.")

                amount = int(quantity.value)

                if amount <= 0:
                    raise ValueError("La cantidad debe ser mayor que cero.")

                product_id = int(selector.value)
                product = product_map.get(product_id)

                if product is None:
                    raise ValueError("Producto no encontrado.")

                existing = next(
                    (
                        i for i in cart
                        if i["product_id"] == product_id
                    ),
                    None
                )

                if existing:
                    existing["quantity"] += amount
                else:
                    cart.append({
                        "product_id": product_id,
                        "name": product["name"],
                        "price": float(product["price"]),
                        "quantity": amount
                    })

                quantity.value = "1"
                edit_message.value = ""
                refresh_edit_cart()

            except Exception as error:
                edit_message.value = str(error)
                page.update()

        def save_edit(e):

            try:
                items = [
                    {
                        "product_id": item["product_id"],
                        "price": item["price"],
                        "quantity": item["quantity"]
                    }
                    for item in cart
                ]

                save_order_changes(
                    order_id,
                    customer_name.value.strip(),
                    customer_phone.value.strip(),
                    customer_email.value.strip(),
                    delivery.value.strip(),
                    notes.value or "",
                    items
                )

                page.pop_dialog()
                show_page("Historial")

            except Exception as error:
                edit_message.value = str(error)
                page.update()

        refresh_edit_cart()

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text(
                    f"Editar pedido #{order_id}",
                    color=BURGUNDY,
                    weight=ft.FontWeight.BOLD
                ),
                content=ft.Column(
                    controls=[
                        ft.Text("DATOS DEL CLIENTE", color=BURGUNDY,
                                weight=ft.FontWeight.BOLD),
                        customer_name,
                        customer_phone,
                        customer_email,
                        delivery,
                        notes,
                        ft.Divider(color=GOLD),
                        ft.Text("PRODUCTOS", color=BURGUNDY,
                                weight=ft.FontWeight.BOLD),
                        ft.Row(
                            controls=[
                                selector,
                                quantity
                            ]
                        ),
                        ft.FilledButton(
                            "Agregar producto",
                            icon=ft.Icons.ADD,
                            bgcolor=BURGUNDY,
                            color=WHITE,
                            on_click=add_edit_item
                        ),
                        cart_view,
                        total_view,
                        ft.Text(
                            f'Abonos recibidos: {money(current["deposit"])}',
                            color=GREEN
                        ),
                        edit_message
                    ],
                    width=480,
                    tight=True,
                    scroll=ft.ScrollMode.AUTO
                ),
                actions=[
                    ft.TextButton(
                        "Cancelar",
                        on_click=lambda e: page.pop_dialog()
                    ),
                    ft.FilledButton(
                        "Guardar cambios",
                        bgcolor=BURGUNDY,
                        color=WHITE,
                        on_click=save_edit
                    )
                ]
            )
        )

    # ==========================================
    # DETALLES Y MOVIMIENTOS DE PAGO
    # ==========================================

    def show_order_details(order):

        order = get_order(order["id"])
        items = db.get_order_items(order["id"])
        payments = db.get_order_payments(order["id"])

        controls = [
            ft.Text(f'Cliente: {order["customer_name"]}'),
            ft.Text(f'Teléfono: {order["customer_phone"]}'),
            ft.Text(f'Entrega: {display_date(order["delivery_date"])}'),
            ft.Divider(color=GOLD),
            ft.Text(
                "PRODUCTOS",
                color=BURGUNDY,
                weight=ft.FontWeight.BOLD
            )
        ]

        for item in items:
            controls.append(
                ft.Container(
                    bgcolor=LIGHT_PINK,
                    padding=10,
                    border_radius=10,
                    content=ft.Column(
                        controls=[
                            ft.Text(
                                item["product_name"],
                                color=BURGUNDY,
                                weight=ft.FontWeight.BOLD
                            ),
                            ft.Text(f'Cantidad: {item["quantity"]}'),
                            ft.Text(
                                f'Precio unitario: {money(item["unit_price"])}'
                            ),
                            ft.Text(
                                f'Subtotal: {money(item["subtotal"])}'
                            )
                        ],
                        spacing=4
                    )
                )
            )

        controls.extend([
            ft.Divider(color=GOLD),
            ft.Text(f'Total: {money(order["total"])}'),
            ft.Text(f'Abonado: {money(order["deposit"])}'),
            ft.Text(
                f'Saldo pendiente: {money(order["balance"])}',
                color=BURGUNDY,
                weight=ft.FontWeight.BOLD
            ),
            ft.Text(f'Estado: {order["status"]}'),
            ft.Text(
                f'Observaciones: {order["notes"] or "Ninguna"}'
            ),
            ft.Divider(color=GOLD),
            ft.Text(
                "HISTORIAL DE ABONOS",
                color=BURGUNDY,
                weight=ft.FontWeight.BOLD
            )
        ])

        if payments:
            for payment in payments:
                controls.append(
                    ft.Container(
                        bgcolor=SOFT_BG,
                        padding=10,
                        border_radius=8,
                        content=ft.Column(
                            controls=[
                                ft.Text(
                                    money(payment["amount"]),
                                    color=GREEN,
                                    weight=ft.FontWeight.BOLD
                                ),
                                ft.Text(
                                    f'Fecha: {display_date(payment["payment_date"])}'
                                ),
                                ft.Text(
                                    payment["notes"] or "Sin observaciones",
                                    color=GRAY
                                )
                            ],
                            spacing=3
                        )
                    )
                )
        else:
            controls.append(
                ft.Text("No hay abonos registrados.", color=GRAY)
            )

        controls.append(
            ft.Text(
                "Condiciones aceptadas: "
                + ("Sí" if order["policy_accepted"] else "No")
            )
        )

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text(
                    f'Pedido #{order["id"]}',
                    color=BURGUNDY,
                    weight=ft.FontWeight.BOLD
                ),
                content=ft.Column(
                    controls=controls,
                    tight=True,
                    scroll=ft.ScrollMode.AUTO,
                    width=430
                ),
                actions=[
                    ft.TextButton(
                        "Cerrar",
                        on_click=lambda e: page.pop_dialog()
                    )
                ]
            )
        )

    # ==========================================
    # HISTORIAL DE PEDIDOS
    # ==========================================

    def order_history_page():

        orders = db.get_orders()
        cards = []

        for order in orders:

            status_color = (
                RED if order["status"] == "Cancelado"
                else GREEN if order["status"] == "Entregado"
                else BURGUNDY
            )

            cards.append(
                ft.Container(
                    col={"xs": 12, "md": 6},
                    bgcolor=WHITE,
                    padding=18,
                    border_radius=15,
                    content=ft.Column(
                        controls=[
                            ft.Text(
                                f'Pedido #{order["id"]}',
                                size=19,
                                color=BURGUNDY,
                                weight=ft.FontWeight.BOLD
                            ),
                            ft.Text(
                                f'Cliente: {order["customer_name"]}'
                            ),
                            ft.Text(
                                f'Entrega: {display_date(order["delivery_date"])}'
                            ),
                            ft.Text(
                                f'Total: {money(order["total"])}',
                                color=GOLD,
                                weight=ft.FontWeight.BOLD
                            ),
                            ft.Text(
                                f'Abono: {money(order["deposit"])}'
                            ),
                            ft.Text(
                                f'Saldo: {money(order["balance"])}'
                            ),
                            ft.Text(
                                f'Estado: {order["status"]}',
                                color=status_color,
                                weight=ft.FontWeight.BOLD
                            ),
                            ft.Divider(color=LIGHT_PINK),
                            ft.Row(
                                controls=[
                                    ft.OutlinedButton(
                                        "Detalles",
                                        icon=ft.Icons.VISIBILITY_OUTLINED,
                                        on_click=lambda e, o=order:
                                            show_order_details(o)
                                    ),
                                    ft.OutlinedButton(
                                        "Editar",
                                        icon=ft.Icons.EDIT,
                                        on_click=lambda e, o=order:
                                            edit_order(o)
                                    )
                                ],
                                wrap=True
                            ),
                            ft.Row(
                                controls=[
                                    ft.OutlinedButton(
                                        "Cambiar estado",
                                        icon=ft.Icons.SYNC,
                                        on_click=lambda e, o=order:
                                            change_order_status(o)
                                    ),
                                    ft.OutlinedButton(
                                        "Nuevo abono",
                                        icon=ft.Icons.PAYMENTS_OUTLINED,
                                        on_click=lambda e, o=order:
                                            add_payment(o)
                                    )
                                ],
                                wrap=True
                            )
                        ],
                        spacing=9
                    )
                )
            )

        if not orders:
            cards.append(
                ft.Container(
                    padding=20,
                    content=ft.Text(
                        "Todavía no hay pedidos registrados.",
                        color=GRAY
                    )
                )
            )

        return [
            ft.Text(
                "Historial de pedidos",
                size=26,
                color=BURGUNDY,
                weight=ft.FontWeight.BOLD
            ),
            ft.Text(
                "Administra pedidos, modifica información y controla los pagos.",
                color=GRAY
            ),
            ft.ResponsiveRow(
                controls=cards,
                columns=12,
                spacing=15,
                run_spacing=15
            )
        ]

   
    # ==========================================
    # CALENDARIO Y GESTIÓN DE CANCELACIONES
    # ==========================================

    def cancellation_page():

        with db.get_connection() as conn:
            canceled_orders = conn.execute("""
                SELECT
                    orders.*,
                    customers.name AS customer_name,
                    customers.phone AS customer_phone,
                    (orders.total - orders.deposit) AS balance
                FROM orders
                JOIN customers
                    ON orders.customer_id = customers.id
                WHERE orders.status = 'Cancelado'
                ORDER BY orders.cancellation_date DESC, orders.id DESC
            """).fetchall()

        cards = []

        for order in canceled_orders:

            cancellation = order["cancellation_date"]
            delivery = order["delivery_date"]

            cancellation_display = display_date(cancellation)
            delivery_display = display_date(delivery)

            # ==================================
            # COMPARACIÓN DE FECHAS
            # ==================================

            canceled_before_delivery = None

            try:
                c_date = datetime.strptime(
                    str(cancellation)[:10], "%Y-%m-%d"
                ).date()

                d_date = None

                for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
                    try:
                        d_date = datetime.strptime(
                            str(delivery)[:10], fmt
                        ).date()
                        break
                    except ValueError:
                        pass

                if d_date:
                    canceled_before_delivery = c_date < d_date

            except (ValueError, TypeError):
                pass

            if canceled_before_delivery is True:
                comparison = "Cancelado antes de la entrega"
                comparison_color = GREEN

            elif canceled_before_delivery is False:
                comparison = "Cancelado el día de entrega o después"
                comparison_color = RED

            else:
                comparison = "No se pudo comparar las fechas"
                comparison_color = GRAY

            # ==================================
            # OBTENER PRODUCTOS E IMÁGENES
            # ==================================

            with db.get_connection() as conn:
                order_products = conn.execute("""
                    SELECT
                        order_items.quantity,
                        order_items.unit_price,
                        products.name AS product_name,
                        products.image AS product_image
                    FROM order_items
                    LEFT JOIN products
                        ON order_items.product_id = products.id
                    WHERE order_items.order_id = ?
                """, (order["id"],)).fetchall()

            product_controls = []

            for item in order_products:

                image_path = image_asset(item["product_image"])

                if image_path:
                    product_image = ft.Image(
                        src=image_path,
                        width=110,
                        height=110,
                        fit=ft.BoxFit.CONTAIN,
                        border_radius=10
                    )
                else:
                    product_image = ft.Container(
                        width=110,
                        height=110,
                        bgcolor=LIGHT_PINK,
                        border_radius=10,
                        alignment=ft.Alignment.CENTER,
                        content=ft.Icon(
                            ft.Icons.LOCAL_FLORIST,
                            color=BURGUNDY,
                            size=35
                        )
                    )

                product_controls.append(
                    ft.Container(
                        bgcolor=SOFT_BG,
                        padding=10,
                        border_radius=12,
                        content=ft.Row(
                            controls=[
                                product_image,

                                ft.Column(
                                    controls=[
                                        ft.Text(
                                            item["product_name"] or
                                            "Producto no disponible",
                                            color=BURGUNDY,
                                            weight=ft.FontWeight.BOLD,
                                            size=15
                                        ),

                                        ft.Text(
                                            f'Cantidad: {item["quantity"]}',
                                            color=GRAY
                                        ),

                                        ft.Text(
                                            f'Precio unitario: '
                                            f'{money(item["unit_price"])}',
                                            color=GRAY
                                        ),

                                        ft.Text(
                                            f'Subtotal: '
                                            f'{money(float(item["unit_price"]) * int(item["quantity"]))}',
                                            color=GOLD,
                                            weight=ft.FontWeight.BOLD
                                        )
                                    ],
                                    spacing=4,
                                    expand=True
                                )
                            ],
                            vertical_alignment=ft.CrossAxisAlignment.CENTER
                        )
                    )
                )

            if not product_controls:
                product_controls.append(
                    ft.Text(
                        "No hay fotografías de productos disponibles.",
                        color=GRAY
                    )
                )

            # ==================================
            # TARJETA DEL PEDIDO CANCELADO
            # ==================================

            cards.append(
                ft.Container(
                    col={"xs": 12, "md": 6},
                    bgcolor=WHITE,
                    padding=18,
                    border_radius=15,
                    content=ft.Column(
                        controls=[

                            ft.Text(
                                f'Pedido cancelado #{order["id"]}',
                                size=19,
                                color=BURGUNDY,
                                weight=ft.FontWeight.BOLD
                            ),

                            ft.Text(
                                f'Cliente: {order["customer_name"]}',
                                color=DARK
                            ),

                            ft.Text(
                                f'Teléfono: {order["customer_phone"]}',
                                color=GRAY
                            ),

                            ft.Divider(color=LIGHT_PINK),

                            # DOS FECHAS IMPORTANTES

                            ft.Text(
                                "CONTROL DE FECHAS",
                                color=BURGUNDY,
                                weight=ft.FontWeight.BOLD,
                                size=16
                            ),

                            ft.Container(
                                bgcolor=LIGHT_PINK,
                                padding=12,
                                border_radius=10,
                                content=ft.Column(
                                    controls=[
                                        ft.Row(
                                            controls=[
                                                ft.Icon(
                                                    ft.Icons.EVENT_BUSY,
                                                    color=RED,
                                                    size=22
                                                ),
                                                ft.Text(
                                                    "Inicio de cancelación",
                                                    color=BURGUNDY,
                                                    weight=ft.FontWeight.BOLD
                                                )
                                            ],
                                            spacing=8
                                        ),

                                        ft.Text(
                                            cancellation_display,
                                            color=RED,
                                            size=18,
                                            weight=ft.FontWeight.BOLD
                                        )
                                    ],
                                    spacing=5
                                )
                            ),

                            ft.Container(
                                bgcolor="#F8F1E6",
                                padding=12,
                                border_radius=10,
                                content=ft.Column(
                                    controls=[
                                        ft.Row(
                                            controls=[
                                                ft.Icon(
                                                    ft.Icons.CALENDAR_MONTH,
                                                    color=GOLD,
                                                    size=22
                                                ),
                                                ft.Text(
                                                    "Fecha de entrega programada",
                                                    color=BURGUNDY,
                                                    weight=ft.FontWeight.BOLD
                                                )
                                            ],
                                            spacing=8
                                        ),

                                        ft.Text(
                                            delivery_display,
                                            color=GOLD,
                                            size=18,
                                            weight=ft.FontWeight.BOLD
                                        )
                                    ],
                                    spacing=5
                                )
                            ),

                            ft.Text(
                                comparison,
                                color=comparison_color,
                                weight=ft.FontWeight.BOLD,
                                size=14
                            ),

                            ft.Divider(color=LIGHT_PINK),

                            # FOTOGRAFÍAS DE LOS PRODUCTOS

                            ft.Text(
                                "PRODUCTOS DEL PEDIDO",
                                color=BURGUNDY,
                                weight=ft.FontWeight.BOLD,
                                size=16
                            ),

                            ft.Column(
                                controls=product_controls,
                                spacing=10
                            ),

                            ft.Divider(color=GOLD),

                            # INFORMACIÓN ECONÓMICA

                            ft.Text(
                                "RESUMEN ECONÓMICO",
                                color=BURGUNDY,
                                weight=ft.FontWeight.BOLD,
                                size=16
                            ),

                            ft.Text(
                                f'Total del pedido: {money(order["total"])}'
                            ),

                            ft.Text(
                                f'Abonado: {money(order["deposit"])}',
                                color=GREEN
                            ),

                            ft.Text(
                                f'Saldo pendiente: {money(order["balance"])}',
                                color=RED,
                                weight=ft.FontWeight.BOLD
                            ),

                            ft.Divider(color=LIGHT_PINK),

                            ft.OutlinedButton(
                                "Ver detalles completos",
                                icon=ft.Icons.VISIBILITY_OUTLINED,
                                on_click=lambda e, o=order:
                                    show_order_details(o)
                            )

                        ],
                        spacing=10
                    )
                )
            )

        if not cards:
            cards.append(
                ft.Container(
                    bgcolor=WHITE,
                    padding=20,
                    border_radius=12,
                    content=ft.Text(
                        "No hay pedidos cancelados registrados.",
                        color=GRAY
                    )
                )
            )

        return [
            ft.Text(
                "Calendario de cancelaciones",
                size=26,
                color=BURGUNDY,
                weight=ft.FontWeight.BOLD
            ),

            ft.Text(
                "Consulta las fechas de cancelación, las entregas "
                "programadas y los productos correspondientes a "
                "cada pedido cancelado.",
                color=GRAY
            ),

            ft.Container(
                bgcolor=WHITE,
                padding=15,
                border_radius=12,
                content=ft.Column(
                    controls=[
                        ft.Text(
                            "Control de fechas",
                            size=19,
                            color=BURGUNDY,
                            weight=ft.FontWeight.BOLD
                        ),

                        ft.Text(
                            "1. Inicio de cancelación: día en que "
                            "el pedido cambió al estado Cancelado.",
                            color=GRAY
                        ),

                        ft.Text(
                            "2. Fecha de entrega programada: día "
                            "acordado originalmente con el cliente.",
                            color=GRAY
                        ),

                        ft.Text(
                            "También puedes consultar las fotografías "
                            "de los productos y el resumen económico "
                            "de cada pedido.",
                            color=GRAY
                        )
                    ],
                    spacing=8
                )
            ),

            ft.ResponsiveRow(
                controls=cards,
                columns=12,
                spacing=15,
                run_spacing=15
            )
        ]


    # ==========================================
    # FINANZAS
    # ==========================================

    def finance_page():

        summary = db.get_financial_summary()
        payments = db.get_financial_history()
        monthly = db.get_monthly_income()

        def finance_card(title, value, icon, color=BURGUNDY):
            return ft.Container(
                bgcolor=WHITE,
                padding=18,
                border_radius=15,
                border=ft.Border.all(1, "#E8DDE0"),
                content=ft.Column(
                    controls=[
                        ft.Icon(icon, color=color, size=29),
                        ft.Text(
                            title,
                            color=GRAY,
                            size=13,
                            text_align=ft.TextAlign.CENTER
                        ),
                        ft.Text(
                            str(value),
                            color=BURGUNDY,
                            size=23,
                            weight=ft.FontWeight.BOLD,
                            text_align=ft.TextAlign.CENTER
                        )
                    ],
                    spacing=8,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER
                )
            )

        cards = [
            ft.Container(
                content=finance_card(
                    "Ingresos de pedidos activos",
                    money(summary["active_received"]),
                    ft.Icons.ACCOUNT_BALANCE_WALLET,
                    GREEN
                ),
                col={"xs": 12, "md": 4}
            ),
            ft.Container(
                content=finance_card(
                    "Saldo pendiente por cobrar",
                    money(summary["pending_balance"]),
                    ft.Icons.PENDING,
                    RED
                ),
                col={"xs": 12, "md": 4}
            ),
            ft.Container(
                content=finance_card(
                    "Ventas registradas",
                    money(summary["sales"]),
                    ft.Icons.SHOPPING_BAG,
                    GOLD
                ),
                col={"xs": 12, "md": 4}
            ),
            ft.Container(
                content=finance_card(
                    "Pedidos pagados",
                    summary["paid_orders"],
                    ft.Icons.CHECK_CIRCLE_OUTLINE,
                    GREEN
                ),
                col={"xs": 6, "md": 3}
            ),
            ft.Container(
                content=finance_card(
                    "Pedidos sin pagar",
                    summary["unpaid_orders"],
                    ft.Icons.PENDING,
                    ROSE
                ),
                col={"xs": 6, "md": 3}
            ),
            ft.Container(
                content=finance_card(
                    "Pedidos cancelados",
                    summary["cancelled_orders"],
                    ft.Icons.EVENT_BUSY,
                    RED
                ),
                col={"xs": 6, "md": 3}
            ),
            ft.Container(
                content=finance_card(
                    "Abonos de pedidos cancelados",
                    money(summary["cancelled_received"]),
                    ft.Icons.MONEY_OFF,
                    GRAY
                ),
                col={"xs": 6, "md": 3}
            )
        ]

        # ======================================
        # HISTORIAL DE PAGOS
        # ======================================

        payment_cards = []

        for payment in payments:

            payment = dict(payment)

            payment_cards.append(
                ft.Container(
                    bgcolor=SOFT_BG,
                    padding=14,
                    border_radius=12,
                    content=ft.Column(
                        controls=[
                            ft.Row(
                                controls=[
                                    ft.Text(
                                        f'Pedido #{payment["order_id"]}',
                                        color=BURGUNDY,
                                        weight=ft.FontWeight.BOLD,
                                        size=16
                                    ),
                                    ft.Container(
                                        expand=True
                                    ),
                                    ft.Text(
                                        money(payment["amount"]),
                                        color=GREEN,
                                        weight=ft.FontWeight.BOLD,
                                        size=17
                                    )
                                ]
                            ),
                            ft.Text(
                                f'Cliente: {payment["customer_name"]}',
                                color=DARK
                            ),
                            ft.Text(
                                f'Fecha: {display_date(payment["payment_date"])}',
                                color=GRAY
                            ),
                            ft.Text(
                                f'Estado del pedido: {payment["order_status"]}',
                                color=GRAY
                            ),
                            ft.Text(
                                payment.get("notes") or "Sin observaciones",
                                color=GRAY,
                                size=12
                            )
                        ],
                        spacing=5
                    )
                )
            )

        if not payment_cards:
            payment_cards.append(
                ft.Text(
                    "Todavía no hay pagos registrados.",
                    color=GRAY
                )
            )

        # ======================================
        # INGRESOS DE LOS ÚLTIMOS SEIS MESES
        # ======================================

        monthly_controls = []

        monthly_data = [dict(item) for item in monthly]

        def get_month_value(item):
            for key in ("income", "total", "monthly_income", "amount"):
                if key in item:
                    return float(item[key] or 0)
            return 0.0

        def get_month_label(item):
            for key in ("month", "period", "payment_month", "month_name"):
                if key in item:
                    return str(item[key])
            return "Mes"

        maximum_income = max(
            [get_month_value(item) for item in monthly_data],
            default=0
        )

        if monthly_data:

            for item in monthly_data:

                amount = get_month_value(item)
                label = get_month_label(item)

                bar_width = (
                    (amount / maximum_income) * 260
                    if maximum_income > 0 else 0
                )

                monthly_controls.append(
                    ft.Container(
                        bgcolor=SOFT_BG,
                        padding=12,
                        border_radius=10,
                        content=ft.Column(
                            controls=[
                                ft.Row(
                                    controls=[
                                        ft.Text(
                                            label,
                                            color=BURGUNDY,
                                            weight=ft.FontWeight.BOLD
                                        ),
                                        ft.Container(expand=True),
                                        ft.Text(
                                            money(amount),
                                            color=GOLD,
                                            weight=ft.FontWeight.BOLD
                                        )
                                    ]
                                ),
                                ft.Container(
                                    width=260,
                                    height=12,
                                    bgcolor=LIGHT_PINK,
                                    border_radius=10,
                                    content=ft.Container(
                                        width=bar_width,
                                        height=12,
                                        bgcolor=BURGUNDY,
                                        border_radius=10
                                    )
                                )
                            ],
                            spacing=8
                        )
                    )
                )

        else:
            monthly_controls.append(
                ft.Text(
                    "Todavía no hay ingresos mensuales para mostrar.",
                    color=GRAY
                )
            )

        return [
            ft.Text(
                "Control financiero",
                size=27,
                color=BURGUNDY,
                weight=ft.FontWeight.BOLD
            ),

            ft.Text(
                "Consulta los ingresos, las ventas, los saldos pendientes "
                "y los movimientos de dinero de D'EVAN_LEGANCY.",
                color=GRAY
            ),

            ft.Text(
                "RESUMEN FINANCIERO",
                size=20,
                color=BURGUNDY,
                weight=ft.FontWeight.BOLD
            ),

            ft.ResponsiveRow(
                controls=cards,
                columns=12,
                spacing=12,
                run_spacing=12
            ),

            ft.Divider(color=GOLD),

            ft.Text(
                "Ingresos de los últimos seis meses",
                size=21,
                color=BURGUNDY,
                weight=ft.FontWeight.BOLD
            ),

            ft.Text(
                "Estos valores representan los pagos registrados "
                "en cada mes, incluidos los de pedidos cancelados.",
                color=GRAY,
                size=12
            ),

            ft.Container(
                bgcolor=WHITE,
                padding=18,
                border_radius=15,
                content=ft.Column(
                    controls=monthly_controls,
                    spacing=12
                )
            ),

            ft.Divider(color=GOLD),

            ft.Text(
                "Historial de movimientos",
                size=21,
                color=BURGUNDY,
                weight=ft.FontWeight.BOLD
            ),

            ft.Text(
                "Aquí puedes consultar cada abono registrado, "
                "su fecha, cliente y pedido correspondiente.",
                color=GRAY
            ),

            ft.Container(
                bgcolor=WHITE,
                padding=15,
                border_radius=15,
                content=ft.Column(
                    controls=payment_cards,
                    spacing=10
                )
            )
        ]


    # ==========================================
    # SOBRE NOSOTROS
    # ==========================================

    def about_page():

        return [
            ft.Text(
                "Sobre nosotros",
                size=26,
                color=BURGUNDY,
                weight=ft.FontWeight.BOLD
            ),
            ft.Container(
                bgcolor=WHITE,
                padding=25,
                border_radius=18,
                content=ft.Column(
                    controls=[
                        ft.Text(
                            "Nuestra historia",
                            size=21,
                            color=BURGUNDY,
                            weight=ft.FontWeight.BOLD
                        ),
                        ft.Text(
                            "D'EVAN_LEGANCY nace de la creatividad, "
                            "la dedicación y el amor por los detalles "
                            "florales. Creamos arreglos artesanales "
                            "para acompañar momentos especiales.",
                            color=GRAY
                        ),
                        ft.Divider(color=GOLD),
                        ft.Text(
                            "Nuestra misión",
                            size=19,
                            color=BURGUNDY,
                            weight=ft.FontWeight.BOLD
                        ),
                        ft.Text(
                            "Ofrecer creaciones florales personalizadas "
                            "con dedicación, creatividad y elegancia.",
                            color=GRAY
                        ),
                        ft.Text(
                            "Nuestra visión",
                            size=19,
                            color=BURGUNDY,
                            weight=ft.FontWeight.BOLD
                        ),
                        ft.Text(
                            "Convertirnos en una marca reconocida por "
                            "la calidad y originalidad de nuestros "
                            "detalles artesanales.",
                            color=GRAY
                        )
                    ],
                    spacing=15
                )
            )
        ]

    # ==========================================
    # CONTACTOS
    # ==========================================

    def contact_page():

        return [
            ft.Text(
                "Contáctanos",
                size=26,
                color=BURGUNDY,
                weight=ft.FontWeight.BOLD
            ),
            ft.Container(
                bgcolor=WHITE,
                padding=25,
                border_radius=18,
                content=ft.Column(
                    controls=[
                        ft.Icon(
                            ft.Icons.MAIL_OUTLINE,
                            size=40,
                            color=GOLD
                        ),
                        ft.Text(
                            "Estamos para atenderte",
                            size=21,
                            color=BURGUNDY,
                            weight=ft.FontWeight.BOLD
                        ),
                        ft.Text(
                            "¿Deseas realizar un pedido o conocer "
                            "nuestras creaciones?",
                            color=GRAY
                        ),
                        ft.Divider(color=GOLD),
                        ft.Text(
                            "D'EVAN_LEGANCY",
                            color=BURGUNDY,
                            size=18,
                            weight=ft.FontWeight.BOLD
                        ),
                        ft.Text(
                            "Instagram: D'EVAN_LEGANCY",
                            color=GRAY
                        ),
                        ft.Text(
                            "WhatsApp: 6903-6215",
                            color=GRAY
                        ),
                        ft.Text("Ubicación: Panamá", color=GRAY)
                    ],
                    spacing=13
                )
            )
        ]

    # ==========================================
    # NAVEGACIÓN
    # ==========================================

    def show_page(section):

        content_area.controls.clear()

        if section == "Inicio":
            content_area.controls.extend(home_page())

        elif section == "Catálogo":
            content_area.controls.extend(catalog_page())

        elif section == "Agenda":
            content_area.controls.extend(agenda_page())

        elif section == "Historial":
            content_area.controls.extend(order_history_page())

        elif section == "Cancelaciones":
            content_area.controls.extend(cancellation_page())

        elif section == "Finanzas":
            content_area.controls.extend(finance_page())

        elif section == "Sobre nosotros":
            content_area.controls.extend(about_page())

        elif section == "Contactos":
            content_area.controls.extend(contact_page())

        page.update()

    # ==========================================
    # ENCABEZADO
    # ==========================================

    header = ft.Container(
        bgcolor=WHITE,
        padding=20,
        border_radius=18,
        content=ft.Row(
            controls=[
                ft.Container(
                    bgcolor=BURGUNDY,
                    padding=13,
                    border_radius=13,
                    content=ft.Icon(
                        ft.Icons.LOCAL_FLORIST,
                        color=WHITE,
                        size=30
                    )
                ),
                ft.Column(
                    controls=[
                        ft.Text(
                            "D'EVAN_LEGANCY",
                            size=26,
                            color=BURGUNDY,
                            weight=ft.FontWeight.BOLD
                        ),
                        ft.Text(
                            "Flores que cuentan historias",
                            color=GRAY
                        ),
                        ft.Text(
                            "DETALLES QUE FLORECEN PARA SIEMPRE",
                            size=10,
                            color=GOLD,
                            weight=ft.FontWeight.BOLD
                        )
                    ],
                    spacing=3,
                    expand=True
                )
            ],
            spacing=15
        )
    )

    # ==========================================
    # MENÚ DE NAVEGACIÓN
    # ==========================================

    navigation = ft.Container(
        bgcolor=WHITE,
        padding=12,
        border_radius=15,
        content=ft.Row(
            controls=[
                ft.TextButton(
                    "Inicio",
                    icon=ft.Icons.HOME,
                    on_click=lambda e: show_page("Inicio")
                ),
                ft.TextButton(
                    "Historial",
                    icon=ft.Icons.HISTORY,
                    on_click=lambda e: show_page("Historial")
                ),
                ft.TextButton(
                    "Catálogo",
                    icon=ft.Icons.LOCAL_FLORIST,
                    on_click=lambda e: show_page("Catálogo")
                ),
                ft.TextButton(
                    "Agenda",
                    icon=ft.Icons.CALENDAR_MONTH,
                    on_click=lambda e: show_page("Agenda")
                ),
                ft.TextButton(
                    "Cancelaciones",
                    icon=ft.Icons.EVENT_BUSY,
                    on_click=lambda e: show_page("Cancelaciones")
                ),
                                ft.TextButton(
                    "Finanzas",
                    icon=ft.Icons.ATTACH_MONEY,
                    on_click=lambda e: show_page("Finanzas")
                ),
                ft.TextButton(
                    "Nosotros",
                    icon=ft.Icons.FAVORITE_BORDER,
                    on_click=lambda e: show_page("Sobre nosotros")
                ),
                ft.TextButton(
                    "Contactos",
                    icon=ft.Icons.CONTACT_MAIL,
                    on_click=lambda e: show_page("Contactos")
                )
            ],
            wrap=True,
            spacing=8
        )
    )

    # ==========================================
    # INICIAR APLICACIÓN
    # ==========================================

    page.add(
        header,
        navigation,
        ft.Divider(color=GOLD),
        content_area
    )

    show_page("Inicio")


# ==========================================
# EJECUTAR APLICACIÓN
# ==========================================

ft.run(main, assets_dir="imagenes")
