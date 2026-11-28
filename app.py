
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
DUSTY_PINK = "#E8C9CE"
LIGHT_PINK = "#F5E5E7"
SOFT_BG = "#F8EFF0"

def main(page: ft.Page):

    db.initialize_database()

    page.title = "D'EVAN_LEGANCY"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = CREAM
    page.padding = 20
    page.scroll = ft.ScrollMode.AUTO

    # ======================================
    # CONTENEDOR PRINCIPAL
    # ======================================

    content_area = ft.Column(
        spacing=20,
        expand=True
    )

    # ======================================
    # CAMPOS DEL CATALOGO
    # ======================================

    name_field = ft.TextField(
        label="Nombre del producto",
        hint_text="Ej. Ramo de rosas eternas",
        expand=True,
    )

    price_field = ft.TextField(
        label="Precio ($)",
        hint_text="Ej. 15.00",
        width=150,
        keyboard_type=ft.KeyboardType.NUMBER,
    )

    stock_field = ft.TextField(
        label="Cantidad disponible",
        hint_text="Ej. 10",
        width=200,
        keyboard_type=ft.KeyboardType.NUMBER,
    )

    description_field = ft.TextField(
        label="Descripción",
        hint_text="Describe tu creación floral",
        multiline=True,
        min_lines=2,
        max_lines=3,
    )

    message = ft.Text(color=BURGUNDY)
    product_list = ft.Column(spacing=12)

    # ======================================
    # ACTUALIZAR CATALOGO
    # ======================================

    def refresh_products():

        product_list.controls.clear()

        products = db.get_products()

        if not products:
            product_list.controls.append(
                ft.Text(
                    "Todavía no hay productos registrados.",
                    color=GRAY,
                )
            )

        for product in products:

            product_list.controls.append(
                ft.Container(
                    bgcolor=WHITE,
                    padding=15,
                    border_radius=12,
                    content=ft.Column(
                        controls=[
                            ft.Text(
                                product["name"],
                                size=18,
                                weight=ft.FontWeight.BOLD,
                                color=BURGUNDY,
                            ),
                            ft.Text(product["description"]),
                            ft.Text(
                                f'${product["price"]:.2f}',
                                size=17,
                                weight=ft.FontWeight.BOLD,
                                color=GOLD,
                            ),
                            ft.Text("Disponible"),
                        ],
                        spacing=6,
                    ),
                )
            )

        page.update()

    # ======================================
    # AGREGAR PRODUCTOS
    # ======================================

    def add_product(e):

        name = name_field.value.strip()
        description = description_field.value.strip()
        price_text = price_field.value.strip()
        stock_text = stock_field.value.strip()

        if not name or not price_text or not stock_text:
            message.value = "Completa nombre, precio e inventario."
            page.update()
            return

        try:

            price = float(price_text.replace(",", "."))
            stock = int(stock_text)

            if price <= 0 or stock < 0:
                raise ValueError

            db.add_product(
                name,
                description or "Producto floral",
                price,
                stock
            )

            name_field.value = ""
            price_field.value = ""
            stock_field.value = ""
            description_field.value = ""

            message.value = "¡Producto guardado correctamente!"

            refresh_products()

        except ValueError:

            message.value = "Revisa el precio y la cantidad."
            page.update()

        except Exception as error:

            message.value = f"Error al guardar: {error}"
            page.update()

    # ======================================
    # PAGINA DE INICIO
    # ======================================

    def home_page():

        return [
            ft.Text(
                "Bienvenida a D'EVAN_LEGANCY",
                size=26,
                weight=ft.FontWeight.BOLD,
                color=BURGUNDY,
            ),

            ft.Text(
                "Flores que cuentan historias",
                size=17,
                color=GRAY,
            ),

            ft.Container(
                bgcolor=WHITE,
                padding=25,
                border_radius=15,
                content=ft.Column(
                    controls=[
                        ft.Text(
                            "Detalles que permanecen para siempre",
                            size=21,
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
                            "Arreglos florales hechos para "
                            "ocasiones especiales.",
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
    # PAGINA DEL CATALOGO
    # ======================================

    def catalog_page():

        refresh_products()

        return [
            ft.Text(
                "Administrar catálogo",
                size=25,
                weight=ft.FontWeight.BOLD,
                color=BURGUNDY,
            ),

            name_field,
            price_field,
            stock_field,
            description_field,

            ft.FilledButton(
                "Agregar producto",
                icon=ft.Icons.ADD,
                bgcolor=BURGUNDY,
                color=WHITE,
                on_click=add_product,
            ),

            message,

            ft.Divider(color=GOLD),

            ft.Text(
                "Nuestros productos",
                size=22,
                weight=ft.FontWeight.BOLD,
                color=BURGUNDY,
            ),

            product_list,
        ]

    # ======================================
    # PAGINA DE AGENDA
    # ======================================

    def agenda_page():

        return [
            ft.Text(
                "Agenda de pedidos",
                size=25,
                weight=ft.FontWeight.BOLD,
                color=BURGUNDY,
            ),

            ft.Container(
                bgcolor=WHITE,
                padding=20,
                border_radius=12,
                content=ft.Column(
                    controls=[
                        ft.Text(
                            "Organiza tus pedidos",
                            size=19,
                            weight=ft.FontWeight.BOLD,
                            color=DARK,
                        ),
                        ft.Text(
                            "Aquí podrás registrar clientes, "
                            "fechas de entrega, anticipos, "
                            "saldos pendientes y estados "
                            "de cada pedido.",
                            color=GRAY,
                        ),
                        ft.Text(
                            "",
                            color=BURGUNDY,
                            weight=ft.FontWeight.BOLD,
                        ),
                    ],
                    spacing=12,
                ),
            ),
        ]

    # ======================================
    # PAGINA SOBRE NOSOTROS
    # ======================================

    def about_page():

        return [
            ft.Text(
                "Sobre nosotros",
                size=25,
                weight=ft.FontWeight.BOLD,
                color=BURGUNDY,
            ),

            ft.Container(
                bgcolor=WHITE,
                padding=22,
                border_radius=12,
                content=ft.Column(
                    controls=[
                        ft.Text(
                            "Nuestra historia",
                            size=20,
                            weight=ft.FontWeight.BOLD,
                            color=DARK,
                        ),
                        ft.Text(
                            "D'EVAN_LEGANCY nace de la creatividad "
                            "y el amor por los detalles florales. "
                            "Creamos arreglos artesanales para "
                            "convertir momentos especiales "
                            "en recuerdos inolvidables.",
                            color=GRAY,
                        ),

                        ft.Divider(color=GOLD),

                        ft.Text(
                            "Nuestra misión",
                            size=19,
                            weight=ft.FontWeight.BOLD,
                            color=BURGUNDY,
                        ),
                        ft.Text(
                            "Ofrecer creaciones florales "
                            "personalizadas con dedicación, "
                            "creatividad y elegancia.",
                            color=GRAY,
                        ),

                        ft.Text(
                            "Nuestra visión",
                            size=19,
                            weight=ft.FontWeight.BOLD,
                            color=BURGUNDY,
                        ),
                        ft.Text(
                            "Ser una marca reconocida por "
                            "sus detalles artesanales y "
                            "la calidad de sus creaciones.",
                            color=GRAY,
                        ),
                    ],
                    spacing=12,
                ),
            ),
        ]

    # ======================================
    # PAGINA DE CONTACTOS
    # ======================================

    def contact_page():

        return [
            ft.Text(
                "Contáctanos",
                size=25,
                weight=ft.FontWeight.BOLD,
                color=BURGUNDY,
            ),

            ft.Container(
                bgcolor=WHITE,
                padding=22,
                border_radius=12,
                content=ft.Column(
                    controls=[
                        ft.Text(
                            "Estamos para atenderte",
                            size=20,
                            weight=ft.FontWeight.BOLD,
                            color=DARK,
                        ),

                        ft.Text(
                            "¿Deseas realizar un pedido "
                            "o consultar nuestros productos?",
                            color=GRAY,
                        ),

                        ft.Text(
                            "D'EVAN_LEGANCY",
                            size=18,
                            weight=ft.FontWeight.BOLD,
                            color=BURGUNDY,
                        ),

                        ft.Text(
                            "Instagram: D'EVAN_LEGANCY",
                            color=GRAY,
                        ),

                        ft.Text(
                            "WhatsApp: 6903-6215",
                            color=GRAY,
                        ),

                        ft.Text(
                            "Ubicación: Panamá",
                            color=GRAY,
                        ),
                    ],
                    spacing=12,
                ),
            ),
        ]

    # ======================================
    # CAMBIAR DE PAGINA
    # ======================================

    def show_page(section):

        content_area.controls.clear()

        if section == "Inicio":
            content_area.controls.extend(home_page())

        elif section == "Catálogo":
            content_area.controls.extend(catalog_page())

        elif section == "Agenda":
            content_area.controls.extend(agenda_page())

        elif section == "Sobre nosotros":
            content_area.controls.extend(about_page())

        elif section == "Contactos":
            content_area.controls.extend(contact_page())

        page.update()


    # ======================================
    # ENCABEZADO E IDENTIDAD VISUAL
    # ======================================

    header = ft.Container(
        bgcolor=WHITE,
        padding=20,
        border_radius=18,
        content=ft.Row(
            controls=[
                ft.Container(
                    bgcolor=BURGUNDY,
                    padding=12,
                    border_radius=12,
                    content=ft.Icon(
                        ft.Icons.LOCAL_FLORIST,
                        color=WHITE,
                        size=30,
                    ),
                ),
                ft.Column(
                    controls=[
                        ft.Text(
                            "D'EVAN_LEGANCY",
                            size=28,
                            weight=ft.FontWeight.BOLD,
                            color=BURGUNDY,
                        ),
                        ft.Text(
                            "Flores que cuentan historias",
                            size=14,
                            color=GRAY,
                        ),
                        ft.Text(
                            "DETALLES QUE FLORECEN PARA SIEMPRE",
                            size=10,
                            color=GOLD,
                            weight=ft.FontWeight.BOLD,
                        ),
                    ],
                    spacing=3,
                    expand=True,
                ),
            ],
            spacing=15,
        ),
    )

    # ======================================
    # MENU DE NAVEGACION
    # ======================================

    navigation = ft.Container(
        bgcolor=WHITE,
        padding=12,
        border_radius=15,
        content=ft.Row(
            controls=[
                ft.FilledButton(
                    "Inicio",
                    icon=ft.Icons.HOME,
                    bgcolor=BURGUNDY,
                    color=WHITE,
                    on_click=lambda e: show_page("Inicio"),
                ),

                ft.OutlinedButton(
                    "Catálogo",
                    icon=ft.Icons.LOCAL_FLORIST,
                    style=ft.ButtonStyle(
                        color=BURGUNDY,
                        side=ft.BorderSide(1, ROSE),
                    ),
                    on_click=lambda e: show_page("Catálogo"),
                ),

                ft.OutlinedButton(
                    "Agenda",
                    icon=ft.Icons.CALENDAR_MONTH,
                    style=ft.ButtonStyle(
                        color=BURGUNDY,
                        side=ft.BorderSide(1, ROSE),
                    ),
                    on_click=lambda e: show_page("Agenda"),
                ),

                ft.OutlinedButton(
                    "Sobre nosotros",
                    icon=ft.Icons.FAVORITE_BORDER,
                    style=ft.ButtonStyle(
                        color=BURGUNDY,
                        side=ft.BorderSide(1, ROSE),
                    ),
                    on_click=lambda e: show_page("Sobre nosotros"),
                ),

                ft.OutlinedButton(
                    "Contactos",
                    icon=ft.Icons.CONTACT_MAIL,
                    style=ft.ButtonStyle(
                        color=BURGUNDY,
                        side=ft.BorderSide(1, ROSE),
                    ),
                    on_click=lambda e: show_page("Contactos"),
                ),
            ],
            spacing=8,
            wrap=True,
        ),
    )

    # ======================================
    # MOSTRAR APLICACION
    # ======================================

    page.add(
        header,
        navigation,
        ft.Divider(color=GOLD),
        content_area,
    )

    show_page("Inicio")


ft.run(main)

