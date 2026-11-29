
import flet as ft
import database as db
import formulario_pedidos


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


def main(page: ft.Page):

    db.initialize_database()

    page.title = "D'EVAN_LEGANCY"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = CREAM
    page.padding = 25
    page.scroll = ft.ScrollMode.AUTO

    content_area = ft.Column(spacing=22)

    selected_product_id = None

    # ======================================
    # CAMPOS DEL CATÁLOGO
    # ======================================

    name_field = ft.TextField(
        label="Nombre del producto",
        expand=True
    )

    price_field = ft.TextField(
        label="Precio ($)",
        width=180,
        keyboard_type=ft.KeyboardType.NUMBER
    )

    stock_field = ft.TextField(
        label="Cantidad disponible",
        width=200,
        keyboard_type=ft.KeyboardType.NUMBER
    )

    description_field = ft.TextField(
        label="Descripción",
        multiline=True,
        min_lines=2,
        max_lines=3
    )

    image_field = ft.TextField(
        label="Fotografía",
        hint_text="imagenes/rosas.jpg"
    )

    message = ft.Text(color=BURGUNDY)
    product_list = ft.Row(
    spacing=18,
    run_spacing=18,
    wrap=True,
    alignment=ft.MainAxisAlignment.START,
)
    # ======================================
    # LIMPIAR FORMULARIO
    # ======================================

    def clear_form():

        nonlocal selected_product_id

        selected_product_id = None

        name_field.value = ""
        price_field.value = ""
        stock_field.value = ""
        description_field.value = ""
        image_field.value = ""

    # ======================================
    # AGREGAR O EDITAR PRODUCTO
    # ======================================

    def save_product(e):

        nonlocal selected_product_id

        try:

            name = (name_field.value or "").strip()
            description = (description_field.value or "").strip()
            price_text = (price_field.value or "").strip()
            stock_text = (stock_field.value or "").strip()
            image = (image_field.value or "").strip()

            if not name or not price_text or not stock_text:

                message.value = "Completa los campos obligatorios."
                page.update()
                return

            price = float(price_text.replace(",", "."))
            stock = int(stock_text)

            if price <= 0 or stock < 0:
                raise ValueError

            if selected_product_id is None:

                db.add_product(
                    name,
                    description,
                    price,
                    stock,
                    image
                )

                message.value = "¡Producto agregado correctamente!"

            else:

                db.update_product(
                    selected_product_id,
                    name,
                    description,
                    price,
                    stock,
                    image
                )

                message.value = "¡Producto actualizado correctamente!"

            clear_form()
            refresh_products()
            page.update()

        except ValueError:

            message.value = "Revisa el precio y la cantidad."

        except Exception as error:

            message.value = f"Error: {error}"

        page.update()

    # ======================================
    # PREPARAR EDICIÓN
    # ======================================

    def edit_product(product):

        nonlocal selected_product_id

        selected_product_id = product["id"]

        name_field.value = product["name"]
        price_field.value = str(product["price"])
        stock_field.value = str(product["stock"])
        description_field.value = product["description"] or ""
        image_field.value = product["image"] or ""

        message.value = "Editando producto. Modifica los datos y guarda."

        page.update()

    # ======================================
    # ELIMINAR PRODUCTO
    # ======================================

    def delete_product(product_id):

        try:

            db.delete_product(product_id)

            message.value = "Producto eliminado del catálogo."

            clear_form()
            refresh_products()

        except Exception as error:

            message.value = f"No se pudo eliminar: {error}"

        page.update()

    
    # ======================================
    # ACTUALIZAR CATÁLOGO
    # ======================================

    def refresh_products():

        product_list.controls.clear()

        products = db.get_products()

        if not products:
            product_list.controls.append(
                ft.Text(
                    "Todavía no tienes productos registrados.",
                    color=GRAY
                )
            )

        for product in products:

            controls = []

            image_path = product["image"]

            if image_path:
                controls.append(
                    ft.Image(
                        src=image_path,
                        width=240,
                        height=180,
                        fit="cover",
                        border_radius=12
                    )
                )

            controls.extend([
                ft.Text(
                    product["name"],
                    size=19,
                    weight=ft.FontWeight.BOLD,
                    color=BURGUNDY
                ),

                ft.Text(
                    product["description"] or "",
                    color=GRAY
                ),

                ft.Text(
                    f'${product["price"]:.2f}',
                    size=19,
                    weight=ft.FontWeight.BOLD,
                    color=GOLD
                ),

                ft.Text(
                    f'Inventario: {product["stock"]}',
                    color=GRAY
                ),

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
                            style=ft.ButtonStyle(
                                color="#B33A45"
                            ),
                            on_click=lambda e, pid=product["id"]: confirm_delete(pid)
                        )
                    ],
                    wrap=True
                )
            ])

            # TARJETA INDIVIDUAL DEL PRODUCTO

            product_list.controls.append(
                ft.Container(
                    bgcolor=WHITE,
                    width=280,
                    padding=18,
                    border_radius=15,
                    content=ft.Column(
                        controls=controls,
                        spacing=10
                    )
                )
            )

    # ======================================
    # CONFIRMAR ELIMINACIÓN
    # ======================================

    def confirm_delete(product_id):

        def remove(e):
            page.pop_dialog()
            delete_product(product_id)

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Eliminar producto"),
            content=ft.Text(
                "¿Estás segura de que deseas quitar este producto del catálogo?"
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

        page.show_dialog(dialog)

    # ======================================
    # TARJETA DE ESTADÍSTICAS
    # ======================================

    def statistic_card(title, value, icon):

        return ft.Container(
            bgcolor=WHITE,
            padding=20,
            border_radius=15,
            expand=True,
            content=ft.Column(
                controls=[
                    ft.Icon(
                        icon,
                        color=GOLD,
                        size=28
                    ),
                    ft.Text(
                        title,
                        color=GRAY,
                        size=13
                    ),
                    ft.Text(
                        str(value),
                        color=BURGUNDY,
                        size=25,
                        weight=ft.FontWeight.BOLD
                    )
                ],
                spacing=8
            )
        )

   
    # ======================================
    # PÁGINA DE INICIO
    # ======================================

    def home_page():

        # Obtener estadísticas de la base de datos
        stats = db.get_statistics()

        def statistic_card(title, value, icon, color):

            return ft.Container(
                bgcolor=WHITE,
                padding=20,
                border_radius=15,
                border=ft.Border.all(1, "#E8DDE0"),
                expand=True,
                content=ft.Column(
                    controls=[
                        ft.Icon(
                            icon,
                            color=color,
                            size=30,
                        ),
                        ft.Text(
                            title,
                            size=13,
                            color=GRAY,
                        ),
                        ft.Text(
                            str(value),
                            size=25,
                            weight=ft.FontWeight.BOLD,
                            color=BURGUNDY,
                        ),
                    ],
                    spacing=8,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                ),
            )

        return [

            ft.Text(
                "Bienvenida a D'EVAN_LEGANCY",
                size=27,
                weight=ft.FontWeight.BOLD,
                color=BURGUNDY,
            ),

            ft.Text(
                "Flores que cuentan historias",
                size=16,
                color=GRAY,
            ),

            # RESUMEN DEL NEGOCIO

            ft.Text(
                "Resumen de mi negocio",
                size=22,
                weight=ft.FontWeight.BOLD,
                color=BURGUNDY,
            ),

            ft.ResponsiveRow(
                controls=[
                    ft.Container(
                        content=statistic_card(
                            "Productos registrados",
                            stats["products"],
                            ft.Icons.LOCAL_FLORIST,
                            BURGUNDY,
                        ),
                        col={"xs": 6, "md": 3},
                    ),

                    ft.Container(
                        content=statistic_card(
                            "Pedidos realizados",
                            stats["orders"],
                            ft.Icons.SHOPPING_BAG,
                            GOLD,
                        ),
                        col={"xs": 6, "md": 3},
                    ),

                    ft.Container(
                        content=statistic_card(
                            "Ingresos recibidos",
                            f'${stats["revenue"]:.2f}',
                            ft.Icons.ATTACH_MONEY,
                            "#68866B",
                        ),
                        col={"xs": 6, "md": 3},
                    ),

                    ft.Container(
                        content=statistic_card(
                            "Pedidos pendientes",
                            stats["pending"],
                            ft.Icons.PENDING,
                            ROSE,
                        ),
                        col={"xs": 6, "md": 3},
                    ),
                ],
                columns=12,
                spacing=12,
                run_spacing=12,
            ),

            # PRESENTACIÓN

            ft.Container(
                bgcolor=WHITE,
                padding=25,
                border_radius=18,
                content=ft.Column(
                    controls=[
                        ft.Text(
                            "Detalles que permanecen para siempre",
                            size=22,
                            weight=ft.FontWeight.BOLD,
                            color=DARK,
                        ),

                        ft.Text(
                            "Descubre nuestras creaciones florales "
                            "artesanales, conoce nuestros productos "
                            "y organiza tus pedidos.",
                            color=GRAY,
                            size=15,
                        ),

                        ft.FilledButton(
                            "Explorar catálogo",
                            icon=ft.Icons.LOCAL_FLORIST,
                            bgcolor=BURGUNDY,
                            color=WHITE,
                            on_click=lambda e: show_page("Catálogo"),
                        ),
                    ],
                    spacing=15,
                ),
            ),

            ft.Text(
                "Nuestros servicios",
                size=22,
                weight=ft.FontWeight.BOLD,
                color=BURGUNDY,
            ),

            ft.Container(
                bgcolor=WHITE,
                padding=18,
                border_radius=12,
                content=ft.Column(
                    controls=[
                        ft.Text(
                            "Rosas eternas",
                            size=18,
                            weight=ft.FontWeight.BOLD,
                            color=BURGUNDY,
                        ),
                        ft.Text(
                            "Arreglos florales para ocasiones especiales.",
                            color=GRAY,
                        ),
                    ],
                ),
            ),

            ft.Container(
                bgcolor=WHITE,
                padding=18,
                border_radius=12,
                content=ft.Column(
                    controls=[
                        ft.Text(
                            "Flores de limpiapipas",
                            size=18,
                            weight=ft.FontWeight.BOLD,
                            color=BURGUNDY,
                        ),
                        ft.Text(
                            "Creaciones artesanales y personalizadas.",
                            color=GRAY,
                        ),
                    ],
                ),
            ),
        ]

      
    # ======================================
    # PÁGINA DE CATÁLOGO
    # ======================================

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
                            "Ejemplo de fotografía: imagenes/rosas.jpg",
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
                            on_click=lambda e: clear_form()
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

    # ======================================
    # AGENDA DE PEDIDOS
    # ======================================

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
                color=GRAY,
                size=14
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


    # ======================================
    # DETALLES DE CADA PEDIDO
    # ======================================

    def show_order_details(order):

        items = db.get_order_items(order["id"])

        product_controls = []

        if not items:
            product_controls.append(
                ft.Text("Este pedido no tiene productos registrados.")
            )

        for item in items:
            product_controls.append(
                ft.Container(
                    bgcolor=LIGHT_PINK,
                    padding=12,
                    border_radius=10,
                    content=ft.Column(
                        controls=[
                            ft.Text(
                                item["product_name"],
                                weight=ft.FontWeight.BOLD,
                                color=BURGUNDY
                            ),
                            ft.Text(
                                f'Cantidad: {item["quantity"]}'
                            ),
                            ft.Text(
                                f'Precio unitario: ${item["unit_price"]:.2f}'
                            ),
                            ft.Text(
                                f'Subtotal: ${item["subtotal"]:.2f}',
                                weight=ft.FontWeight.BOLD,
                                color=GOLD
                            )
                        ],
                        spacing=5
                    )
                )
            )

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text(
                f'Pedido #{order["id"]}',
                color=BURGUNDY,
                weight=ft.FontWeight.BOLD
            ),
            content=ft.Column(
                controls=[
                    ft.Text(f'Cliente: {order["customer_name"]}'),
                    ft.Text(f'Teléfono: {order["customer_phone"]}'),
                    ft.Text(f'Fecha de entrega: {order["delivery_date"]}'),
                    ft.Divider(color=GOLD),
                    ft.Text(
                        "PRODUCTOS",
                        weight=ft.FontWeight.BOLD,
                        color=BURGUNDY
                    ),
                    *product_controls,
                    ft.Divider(color=GOLD),
                    ft.Text(f'Total: ${order["total"]:.2f}'),
                    ft.Text(f'Abono: ${order["deposit"]:.2f}'),
                    ft.Text(
                        f'Saldo pendiente: ${order["balance"]:.2f}',
                        weight=ft.FontWeight.BOLD,
                        color=BURGUNDY
                    ),
                    ft.Text(f'Estado: {order["status"]}'),
                    ft.Text(
                        f'Observaciones: {order["notes"] or "Ninguna"}'
                    ),
                    ft.Text(
                        "Condiciones aceptadas: "
                        + ("Sí" if order["policy_accepted"] else "No")
                    )
                ],
                tight=True,
                scroll=ft.ScrollMode.AUTO,
                width=420
            ),
            actions=[
                ft.TextButton(
                    "Cerrar",
                    on_click=lambda e: page.pop_dialog()
                )
            ]
        )

        page.show_dialog(dialog)


    # ======================================
    # HISTORIAL DE PEDIDOS
    # ======================================

    def order_history_page():

        orders = db.get_orders()

        cards = []

        if not orders:
            return [
                ft.Text(
                    "Historial de pedidos",
                    size=26,
                    color=BURGUNDY,
                    weight=ft.FontWeight.BOLD
                ),
                ft.Text(
                    "Consulta los pedidos registrados y sus detalles.",
                    color=GRAY
                ),
                ft.Text(
                    "Todavía no hay pedidos registrados.",
                    color=GRAY
                )
            ]

        for order in orders:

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
                                f'Entrega: {order["delivery_date"]}'
                            ),
                            ft.Text(
                                f'Total: ${order["total"]:.2f}',
                                color=GOLD,
                                weight=ft.FontWeight.BOLD
                            ),
                            ft.Text(
                                f'Abono: ${order["deposit"]:.2f}'
                            ),
                            ft.Text(
                                f'Saldo: ${order["balance"]:.2f}'
                            ),
                            ft.Text(
                                f'Estado: {order["status"]}'
                            ),
                            ft.OutlinedButton(
                                "Ver detalles",
                                icon=ft.Icons.VISIBILITY_OUTLINED,
                                on_click=lambda e, o=order:
                                    show_order_details(o)
                            )
                        ],
                        spacing=8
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
                "Consulta los pedidos registrados y sus detalles.",
                color=GRAY
            ),
            ft.ResponsiveRow(
                controls=cards,
                columns=12,
                spacing=15,
                run_spacing=15
            )
        ]


    # ======================================
    # SOBRE NOSOTROS
    # ======================================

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

    # ======================================
    # CONTACTOS
    # ======================================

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

                        ft.Text(
                            "Ubicación: Panamá",
                            color=GRAY
                        )

                    ],
                    spacing=13
                )
            )
        ]

    # ======================================
    # NAVEGACIÓN
    # ======================================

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

        elif section == "Sobre nosotros":
            content_area.controls.extend(about_page())

        elif section == "Contactos":
            content_area.controls.extend(contact_page())

        page.update()

    # ======================================
    # ENCABEZADO
    # ======================================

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

    # ======================================
    # MENÚ
    # ======================================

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

    # ======================================
    # INICIAR APLICACIÓN
    # ======================================

    page.add(
        header,
        navigation,
        ft.Divider(color=GOLD),
        content_area
    )

    show_page("Inicio")


ft.run(main)
