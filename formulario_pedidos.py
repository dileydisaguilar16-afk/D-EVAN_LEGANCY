
import flet as ft
import database as db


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
GREEN = "#287A48"


def build_order_form(page: ft.Page):
    """
    Construye el formulario de pedidos para integrarlo
    dentro de la aplicación principal.
    """

    db.initialize_database()
    products = db.get_products()

    # ==========================================
    # TÍTULOS
    # ==========================================

    title = ft.Text(
        "Registrar nuevo pedido",
        size=25,
        weight=ft.FontWeight.BOLD,
        color=BURGUNDY,
    )

    subtitle = ft.Text(
        "Agrega varios productos y registra el pedido de tu cliente.",
        size=13,
        color=GRAY,
    )

    # ==========================================
    # DATOS DEL CLIENTE
    # ==========================================

    customer_name = ft.TextField(
        label="Nombre del cliente",
        prefix_icon=ft.Icons.PERSON_OUTLINE,
        border_color=GOLD,
        expand=True,
    )

    customer_phone = ft.TextField(
        label="Teléfono",
        prefix_icon=ft.Icons.PHONE_OUTLINED,
        border_color=GOLD,
        keyboard_type=ft.KeyboardType.PHONE,
        expand=True,
    )

    customer_email = ft.TextField(
        label="Correo electrónico (opcional)",
        prefix_icon=ft.Icons.EMAIL_OUTLINED,
        border_color=GOLD,
    )

    delivery_date = ft.TextField(
        label="Fecha de entrega",
        hint_text="Ejemplo: 15/12/2026",
        prefix_icon=ft.Icons.CALENDAR_MONTH,
        border_color=GOLD,
    )

    # ==========================================
    # PRODUCTOS
    # ==========================================

    product_selector = ft.Dropdown(
        label="Seleccionar producto",
        border_color=GOLD,
        expand=True,
        options=[
            ft.DropdownOption(
                key=str(product["id"]),
                text=f'{product["name"]} — ${float(product["price"]):.2f}',
            )
            for product in products
        ],
    )

    quantity_field = ft.TextField(
        label="Cantidad",
        value="1",
        width=110,
        keyboard_type=ft.KeyboardType.NUMBER,
        border_color=GOLD,
    )

    cart_list = ft.Column(spacing=8)
    cart_items = []

    # ==========================================
    # PAGOS Y ESTADO
    # ==========================================

    total_text = ft.Text(
        "Total: $0.00",
        size=20,
        weight=ft.FontWeight.BOLD,
        color=BURGUNDY,
    )

    deposit = ft.TextField(
        label="Abono recibido ($)",
        value="0",
        keyboard_type=ft.KeyboardType.NUMBER,
        border_color=GOLD,
    )

    balance_text = ft.Text(
        "Saldo pendiente: $0.00",
        size=16,
        weight=ft.FontWeight.BOLD,
        color=DARK,
    )

    status = ft.Dropdown(
        label="Estado del pedido",
        value="Pendiente",
        border_color=GOLD,
        options=[
            ft.DropdownOption(key="Pendiente", text="Pendiente"),
            ft.DropdownOption(key="En preparación", text="En preparación"),
            ft.DropdownOption(key="Listo", text="Listo"),
            ft.DropdownOption(key="Entregado", text="Entregado"),
            ft.DropdownOption(key="Cancelado", text="Cancelado"),
        ],
    )

    notes = ft.TextField(
        label="Dedicatoria u observaciones",
        multiline=True,
        min_lines=2,
        max_lines=4,
        border_color=GOLD,
    )

    policy_accepted = ft.Checkbox(
        label="El cliente conoce y acepta las condiciones del pedido.",
        value=False,
        active_color=BURGUNDY,
    )

    message = ft.Text(
        "",
        size=13,
        color=BURGUNDY,
    )

    # ==========================================
    # CÁLCULOS
    # ==========================================

    def get_total():
        return sum(
            item["price"] * item["quantity"]
            for item in cart_items
        )

    def update_totals():
        total = get_total()

        try:
            amount_paid = float(deposit.value or 0)
        except (ValueError, TypeError):
            amount_paid = 0

        balance = total - amount_paid

        total_text.value = f"Total: ${total:.2f}"
        balance_text.value = f"Saldo pendiente: ${balance:.2f}"

        page.update()

    # ==========================================
    # ACTUALIZAR CARRITO
    # ==========================================

    def refresh_cart():
        cart_list.controls.clear()

        if not cart_items:
            cart_list.controls.append(
                ft.Text(
                    "Todavía no has agregado productos.",
                    color=GRAY,
                    italic=True,
                )
            )
        else:
            for index, item in enumerate(cart_items):

                def remove_item(e, item_index=index):
                    cart_items.pop(item_index)
                    refresh_cart()

                cart_list.controls.append(
                    ft.Container(
                        padding=12,
                        border_radius=10,
                        bgcolor=LIGHT_PINK,
                        content=ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Column(
                                    spacing=3,
                                    expand=True,
                                    controls=[
                                        ft.Text(
                                            item["name"],
                                            weight=ft.FontWeight.BOLD,
                                            color=DARK,
                                        ),
                                        ft.Text(
                                            f'{item["quantity"]} × '
                                            f'${item["price"]:.2f} = '
                                            f'${item["quantity"] * item["price"]:.2f}',
                                            color=GRAY,
                                        ),
                                    ],
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.DELETE_OUTLINE,
                                    icon_color=BURGUNDY,
                                    tooltip="Quitar producto",
                                    on_click=remove_item,
                                ),
                            ],
                        ),
                    )
                )

        update_totals()

    # ==========================================
    # AGREGAR PRODUCTOS
    # ==========================================

    def add_item(e):
        if not product_selector.value:
            message.value = "Selecciona un producto primero."
            message.color = BURGUNDY
            page.update()
            return

        try:
            quantity = int(quantity_field.value)

            if quantity <= 0:
                raise ValueError

        except (ValueError, TypeError):
            message.value = "La cantidad debe ser un número mayor que cero."
            message.color = BURGUNDY
            page.update()
            return

        selected_id = int(product_selector.value)

        selected_product = next(
            (
                product
                for product in products
                if int(product["id"]) == selected_id
            ),
            None,
        )

        if selected_product is None:
            message.value = "No se encontró ese producto."
            message.color = BURGUNDY
            page.update()
            return

        existing = next(
            (
                item
                for item in cart_items
                if item["product_id"] == selected_id
            ),
            None,
        )

        if existing:
            existing["quantity"] += quantity
        else:
            cart_items.append(
                {
                    "product_id": selected_id,
                    "name": selected_product["name"],
                    "price": float(selected_product["price"]),
                    "quantity": quantity,
                }
            )

        quantity_field.value = "1"
        message.value = ""
        refresh_cart()

    # ==========================================
    # LIMPIAR FORMULARIO
    # ==========================================

    def clear_form(e=None, clear_message=True):
        customer_name.value = ""
        customer_phone.value = ""
        customer_email.value = ""
        delivery_date.value = ""
        notes.value = ""
        deposit.value = "0"
        status.value = "Pendiente"
        policy_accepted.value = False
        product_selector.value = None
        quantity_field.value = "1"

        cart_items.clear()

        if clear_message:
            message.value = ""
            message.color = BURGUNDY

        refresh_cart()

    # ==========================================
    # GUARDAR PEDIDO
    # ==========================================

    def save_order(e):
        name = (customer_name.value or "").strip()
        phone = (customer_phone.value or "").strip()
        email = (customer_email.value or "").strip()
        date = (delivery_date.value or "").strip()

        if not name or not phone or not date:
            message.value = (
                "Completa el nombre, teléfono y fecha de entrega."
            )
            message.color = BURGUNDY
            page.update()
            return

        if not cart_items:
            message.value = "Agrega al menos un producto al pedido."
            message.color = BURGUNDY
            page.update()
            return

        total = get_total()

        try:
            amount_paid = float(deposit.value or 0)
        except (ValueError, TypeError):
            message.value = "Escribe un abono válido."
            message.color = BURGUNDY
            page.update()
            return

        if amount_paid < 0 or amount_paid > total:
            message.value = (
                "El abono no puede ser negativo ni superar el total."
            )
            message.color = BURGUNDY
            page.update()
            return

        if status.value == "Cancelado":
            message.value = (
                "Registra primero el pedido como pendiente y luego "
                "gestiona su cancelación."
            )
            message.color = BURGUNDY
            page.update()
            return

        try:
            customer_id = db.add_customer(name, phone, email)

            if not customer_id:
                raise Exception("No se pudo registrar el cliente.")

            items_for_database = [
                {
                    "product_id": item["product_id"],
                    "quantity": item["quantity"],
                    "price": item["price"],
                }
                for item in cart_items
            ]

            order_id = db.create_order(
                customer_id=customer_id,
                delivery_date=date,
                items=items_for_database,
                deposit=amount_paid,
                notes=(notes.value or "").strip(),
                policy_accepted=bool(policy_accepted.value),
            )

            if order_id is None:
                raise Exception(
                    "La base de datos no devolvió el ID del pedido."
                )

            if status.value != "Pendiente":
                db.update_order_status(order_id, status.value)

            # Limpiar sin borrar el mensaje de confirmación.
            clear_form(clear_message=False)

            message.value = (
                f"¡Pedido #{order_id} guardado correctamente!"
            )
            message.color = GREEN

        except Exception as error:
            message.value = (
                f"No se pudo guardar el pedido: {error}"
            )
            message.color = BURGUNDY

        page.update()

    # ==========================================
    # EVENTOS Y BOTONES
    # ==========================================

    deposit.on_change = lambda e: update_totals()

    add_button = ft.FilledButton(
        "Agregar producto",
        icon=ft.Icons.ADD_SHOPPING_CART,
        bgcolor=BURGUNDY,
        color=WHITE,
        on_click=add_item,
    )

    save_button = ft.FilledButton(
        "Guardar pedido",
        icon=ft.Icons.SAVE_OUTLINED,
        bgcolor=BURGUNDY,
        color=WHITE,
        on_click=save_order,
    )

    clear_button = ft.OutlinedButton(
        "Limpiar formulario",
        icon=ft.Icons.CLEAR,
        on_click=clear_form,
    )

    refresh_cart()

    # ==========================================
    # DISEÑO DEL FORMULARIO
    # ==========================================

    return ft.Container(
        padding=20,
        border_radius=18,
        bgcolor=WHITE,
        content=ft.Column(
            spacing=16,
            controls=[
                title,
                subtitle,
                ft.Divider(color=LIGHT_PINK),

                ft.Text(
                    "DATOS DEL CLIENTE",
                    weight=ft.FontWeight.BOLD,
                    color=BURGUNDY,
                ),

                ft.ResponsiveRow(
                    controls=[
                        ft.Container(
                            content=customer_name,
                            col={"xs": 12, "md": 6},
                        ),
                        ft.Container(
                            content=customer_phone,
                            col={"xs": 12, "md": 6},
                        ),
                    ]
                ),

                customer_email,
                delivery_date,

                ft.Divider(color=LIGHT_PINK),

                ft.Text(
                    "PRODUCTOS DEL PEDIDO",
                    weight=ft.FontWeight.BOLD,
                    color=BURGUNDY,
                ),

                ft.ResponsiveRow(
                    controls=[
                        ft.Container(
                            content=product_selector,
                            col={"xs": 12, "md": 8},
                        ),
                        ft.Container(
                            content=quantity_field,
                            col={"xs": 6, "md": 2},
                        ),
                        ft.Container(
                            content=add_button,
                            col={"xs": 6, "md": 2},
                        ),
                    ]
                ),

                cart_list,
                ft.Divider(color=LIGHT_PINK),
                total_text,
                deposit,
                balance_text,
                status,
                notes,
                policy_accepted,
                message,

                ft.Row(
                    wrap=True,
                    controls=[
                        save_button,
                        clear_button,
                    ],
                ),
            ],
        ),
    )
